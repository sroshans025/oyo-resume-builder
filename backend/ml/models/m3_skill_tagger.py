"""M3 — skill tagger: token-level BIO tagging with a feature-based logistic model
(a CRF-style feature set without the transition layer; BIO consistency is repaired at
decoding). The skill lexicon is a *feature* (does this token start/continue a lexicon
match?) and remains the fallback. Output: character spans with a confidence (the lowest
token probability in the span).

Used only to find skills the lexicon misses in job descriptions; the fact checker
(enforce_facts) keeps using the deterministic lexicon."""

from __future__ import annotations

import re
from collections import Counter

from ml.models.linear_text import LinearTextPredictor, fit_linear_text

VERSION = "1.0.0"
TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9+#./&'-]*[A-Za-z0-9+#]|[A-Za-z0-9]")
CUE_WORDS = {"in", "with", "using", "of", "on", "to", "from", "and", "or", "via", "through"}


def tokenize(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(text or "")]


def lexicon_marks(text: str, tokens: list[tuple[str, int, int]]) -> list[str]:
    """'B'/'I'/'O' per token according to the skill lexicon (longest match wins)."""
    spans = lexicon_spans(text)
    marks = []
    for _t, s, e in tokens:
        mark = "O"
        for a, b in spans:
            if s == a:
                mark = "B"
            elif a < s < b and e <= b:
                mark = "I"
        marks.append(mark)
    return marks


def lexicon_spans(text: str) -> list[tuple[int, int]]:
    from apps.intelligence.lexicon import entries

    found = []
    for _canonical, _cat, pattern in entries():
        for m in pattern.finditer(text or ""):
            found.append((m.start(), m.end()))
    found.sort(key=lambda x: (x[0], -(x[1] - x[0])))
    out = []
    for a, b in found:
        if not out or a >= out[-1][1]:
            out.append((a, b))
    return out


def _shape(t: str) -> str:
    s = re.sub(r"[A-Z]", "X", t)
    s = re.sub(r"[a-z]", "x", s)
    s = re.sub(r"\d", "d", s)
    return re.sub(r"(.)\1+", r"\1", s)


def token_features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    tokens, marks, i = ctx["tokens"], ctx["marks"], ctx["i"]
    t = tokens[i][0]
    low = t.lower()
    f: Counter = Counter()
    f[f"w:{low}"] += 1
    f[f"shape:{_shape(t)}"] += 1
    f[f"p3:{low[:3]}"] += 1
    f[f"s3:{low[-3:]}"] += 1
    f[f"lex:{marks[i]}"] += 1
    if t[0].isupper():
        f["title"] += 1
    if t.isupper() and len(t) > 1:
        f["upper"] += 1
    if re.search(r"[+#./]", t):
        f["special"] += 1
    if i == 0:
        f["first"] += 1
    for off in (-2, -1, 1, 2):
        j = i + off
        if 0 <= j < len(tokens):
            w = tokens[j][0].lower()
            f[f"w{off:+d}:{w}"] += 1
            f[f"lex{off:+d}:{marks[j]}"] += 1
            if off in (-1, 1):
                f[f"shape{off:+d}:{_shape(tokens[j][0])}"] += 1
                if w in CUE_WORDS:
                    f[f"cue{off:+d}"] += 1
        else:
            f[f"pad{off:+d}"] += 1
    return f, {}


def bio(text: str, spans: list[list[int]], tokens: list[tuple[str, int, int]]) -> list[str]:
    out = []
    for _t, s, e in tokens:
        tag = "O"
        for a, b in spans:
            if s == a:
                tag = "B"
            elif a < s and e <= b:
                tag = "I"
        out.append(tag)
    return out


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=token_features)

    def tag(self, text: str) -> list[tuple[int, int, str, float]]:
        tokens = tokenize(text)
        if not tokens:
            return []
        marks = lexicon_marks(text, tokens)
        labels, probs = [], []
        for i in range(len(tokens)):
            label, p = self.predict("", {"tokens": tokens, "marks": marks, "i": i})
            labels.append(label)
            probs.append(p)
        spans, cur = [], None
        for (_t, s, e), lab, p in zip(tokens, labels, probs, strict=True):
            if lab == "B" or (lab == "I" and cur is None):  # repair I-after-O to B
                if cur:
                    spans.append(cur)
                cur = [s, e, p]
            elif lab == "I":
                cur[1], cur[2] = e, min(cur[2], p)
            else:
                if cur:
                    spans.append(cur)
                cur = None
        if cur:
            spans.append(cur)
        return [(s, e, text[s:e], float(p)) for s, e, p in spans]


def training_rows(scale: float = 1.0) -> list[dict]:
    from ml.data_io import test_rows
    from ml.synth.skill_spans import generate

    test_tools = {r["text"][s:e] for r in test_rows("m3") for s, e in r["spans"]}
    rows = generate(max(200, int(9000 * scale)), exclude=test_tools)
    used = {r["text"][s:e].lower() for r in rows for s, e in r["spans"]}
    leaked = {t for t in test_tools if t.lower() in used} - {t for t in test_tools if lexicon_spans(t)}
    assert not leaked, f"non-lexicon test tools leaked into training: {sorted(leaked)}"
    return rows


def train(rows: list[dict], seed: int):
    texts, labels, ctxs = [], [], []
    for r in rows:
        tokens = tokenize(r["text"])
        if not tokens:
            continue
        marks = lexicon_marks(r["text"], tokens)
        tags = bio(r["text"], r["spans"], tokens)
        for i, tag in enumerate(tags):
            texts.append("")
            labels.append(tag)
            ctxs.append({"tokens": tokens, "marks": marks, "i": i})
    arrays, meta = fit_linear_text(
        texts, {"label": labels}, ctxs=ctxs, feature_fn=token_features, min_df=2, C=1.0, seed=seed
    )
    return arrays, {**meta, "version": VERSION, "labels": ["B", "I", "O"], "train_tokens": len(texts)}


# --- Evaluation -------------------------------------------------------------------------------
def deployed_spans(pred: Predictor, text: str, threshold: float) -> list[tuple[int, int]]:
    """Lexicon spans, plus confident model spans that don't overlap any lexicon span."""
    lex = lexicon_spans(text)
    out = list(lex)
    for s, e, _t, p in pred.tag(text):
        if p >= threshold and not any(s < b and a < e for a, b in lex):
            out.append((s, e))
    return sorted(out)


def _prf(pred_sets: list[set], gold_sets: list[set]) -> dict:
    tp = sum(len(p & g) for p, g in zip(pred_sets, gold_sets, strict=True))
    npred = sum(len(p) for p in pred_sets)
    ngold = sum(len(g) for g in gold_sets)
    prec = tp / npred if npred else 0.0
    rec = tp / ngold if ngold else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"span_f1": f1, "precision": prec, "recall": rec, "accuracy": f1, "macro_f1": f1}


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    gold = [{(s, e) for s, e in r["spans"]} for r in rows]
    systems = {
        "rules": [set(lexicon_spans(r["text"])) for r in rows],
        "model": [{(s, e) for s, e, _t, _p in pred.tag(r["text"])} for r in rows],
        "deployed": [set(deployed_spans(pred, r["text"], threshold)) for r in rows],
    }
    result = {name: _prf(p, gold) for name, p in systems.items()}
    oov_gold = [
        {sp for sp in g if not lexicon_spans(r["text"][sp[0] : sp[1]])} for g, r in zip(gold, rows, strict=True)
    ]
    n_oov = sum(len(g) for g in oov_gold)
    extra = [f"gold spans: {sum(len(g) for g in gold)} total, {n_oov} not in the lexicon"]
    for name, p in systems.items():
        r = result[name]
        oov_hit = sum(len(ps & og) for ps, og in zip(p, oov_gold, strict=True))
        extra.append(
            f"{name:9} span P {r['precision'] * 100:5.1f}% · R {r['recall'] * 100:5.1f}% · F1 {r['span_f1'] * 100:5.1f}% · "
            f"non-lexicon recall {oov_hit / max(1, n_oov) * 100:5.1f}%"
        )
    result["extra_lines"] = extra
    return result


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    spans = pred.tag(row["text"])
    return (spans[0][2], spans[0][3]) if spans else ("", 1.0)


def baseline(row: dict) -> str:
    return ", ".join(row["text"][a:b] for a, b in lexicon_spans(row["text"]))
