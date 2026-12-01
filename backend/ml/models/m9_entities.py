"""M9 — entry tagger: the header lines of an experience or education entry -> role / organisation / location
(experience) or institution / degree / field / location (education).

A token-level tagger (the same feature-based logistic design as the skill tagger, M3) with segment-aware features:
the header is cut into segments at separators, and each token sees evidence from its whole segment (an organisation
word, a role word, a degree word) plus the separator before and after it and its line. That is what lets it handle
"Company — Role", "Role at Company, City" and two-line layouts that a fixed split on the first separator cannot.

Used by the import parser (documents.parsing) to fill role/organisation/institution/degree and, new, location and
field of study. Anything the model is unsure about falls back to the parser's existing split."""

from __future__ import annotations

import re
from collections import Counter

from ml.models.linear_text import LinearTextPredictor, fit_linear_text
from ml.synth.entries import TOKEN_RE

VERSION = "1.0.0"
TAGS = [
    "O",
    "B-ROLE",
    "I-ROLE",
    "B-ORG",
    "I-ORG",
    "B-LOC",
    "I-LOC",
    "B-INST",
    "I-INST",
    "B-DEG",
    "I-DEG",
    "B-FIELD",
    "I-FIELD",
]
FIELDS = {"exp": ["role", "org", "loc"], "edu": ["inst", "deg", "field", "loc"]}
SEPARATORS = {"|", ",", "—", "–", "-", "@", "(", ")", "¶", ";"}
ORG_WORDS = set(
    "ltd inc llc plc llp gmbh limited co group bank hospital school academy trust council partners analytics retail media systems labs "
    "logistics foods digital energy health studio solutions services consulting engineering insurance software construction motors telecom "
    "pharma hotels capital centre center practice clinic company agency foundation association society consultancy laboratories solicitors "
    "accountants".split()
)
INST_WORDS = set("university college institute school academy polytechnic faculty".split())
ROLE_WORDS = set(
    "engineer manager analyst developer designer assistant intern director teacher nurse executive coordinator officer specialist consultant "
    "technician administrator supervisor lead associate scientist researcher writer editor advisor adviser representative accountant "
    "paralegal pharmacist receptionist bookkeeper copywriter recruiter waiter barista chef electrician mechanic librarian lecturer "
    "operative handler tester planner buyer journalist fundraiser partner clerk cashier driver bartender physiotherapist surveyor trainee "
    "head senior junior principal ii iii".split()
)
DEG_WORDS = set(
    "bsc ba msc ma mba phd beng meng llb btech mtech bcom bachelor master masters diploma certificate hnd foundation a-levels gcses degree "
    "doctor mphil mres pgce associate hons be higher national bs".split()
)
CUE = {"at", "in", "of", "and", "for"}


def tokenize(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(text or "")]


def _shape(t: str) -> str:
    s = re.sub(r"[A-Z]", "X", t)
    s = re.sub(r"[a-z]", "x", s)
    s = re.sub(r"\d", "d", s)
    return re.sub(r"(.)\1+", r"\1", s)


def _segments(tokens: list[tuple[str, int, int]]) -> list[int]:
    """Segment index per token (a new segment starts after each separator token or the word 'at')."""
    seg, out = 0, []
    for t, _s, _e in tokens:
        if t in SEPARATORS or t.lower() == "at":
            seg += 1
            out.append(seg)
        else:
            out.append(seg)
    return out


def _prepare(text: str, kind: str) -> dict:
    tokens = tokenize(text)
    seg = _segments(tokens)
    lines, line = [], 0
    for t, _s, _e in tokens:
        lines.append(line)
        if t == "¶":
            line += 1
    seg_words: dict[int, set[str]] = {}
    seg_len: Counter = Counter()
    for (t, _s, _e), sg in zip(tokens, seg, strict=True):
        if t in SEPARATORS or t.lower() == "at":
            continue
        low = t.lower().strip(".,)(")
        seg_len[sg] += 1
        seg_words.setdefault(sg, set()).add(low)
    return {
        "tokens": tokens,
        "seg": seg,
        "line": lines,
        "seg_words": seg_words,
        "seg_len": seg_len,
        "kind": kind,
        "n_lines": line + 1,
    }


def token_features(_text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    d, i = ctx["prep"], ctx["i"]
    tokens, seg, line = d["tokens"], d["seg"], d["line"]
    t = tokens[i][0]
    low = t.lower().strip(".,)(")
    sg = seg[i]
    words = d["seg_words"].get(sg, set())
    f: Counter = Counter()
    kind = d["kind"]
    f[f"k:{kind}"] += 1
    f[f"w:{low}"] += 1
    f[f"shape:{_shape(t)}"] += 1
    f[f"p3:{low[:3]}"] += 1
    f[f"s3:{low[-3:]}"] += 1
    f[f"kw:{kind}:{low}"] += 1
    for name, vocab in (("org", ORG_WORDS), ("inst", INST_WORDS), ("role", ROLE_WORDS), ("deg", DEG_WORDS)):
        if low in vocab:
            f[f"is_{name}"] += 1
            f[f"is_{name}:{kind}"] += 1
        if words & vocab:
            f[f"seg_{name}"] += 1
            f[f"seg_{name}:{kind}"] += 1
    if t[:1].isupper():
        f["title"] += 1
    if t.isupper() and len(t) > 1:
        f["upper"] += 1
        if len(t) == 2:
            f["state_code"] += 1
    if t in SEPARATORS:
        f[f"sep:{t}"] += 1
    f[f"line:{min(line[i], 2)}/{min(d['n_lines'], 2)}"] += 1
    f[f"seg:{min(sg, 6)}"] += 1
    f[f"seglen:{min(d['seg_len'][sg], 6)}"] += 1
    f[f"seg_line:{min(sg, 4)}:{min(line[i], 1)}"] += 1
    if i == 0 or tokens[i - 1][0] in SEPARATORS or tokens[i - 1][0].lower() == "at":
        f["seg_first"] += 1
    if i == len(tokens) - 1 or tokens[i + 1][0] in SEPARATORS or tokens[i + 1][0].lower() == "at":
        f["seg_last"] += 1
    # the separator that opens and closes this segment, and what kind of segment came before
    j = i - 1
    while j >= 0 and tokens[j][0] not in SEPARATORS and tokens[j][0].lower() != "at":
        j -= 1
    f[f"open:{tokens[j][0].lower() if j >= 0 else '^'}"] += 1
    k = i + 1
    while k < len(tokens) and tokens[k][0] not in SEPARATORS and tokens[k][0].lower() != "at":
        k += 1
    f[f"close:{tokens[k][0].lower() if k < len(tokens) else '$'}"] += 1
    for off in (-2, -1, 1, 2):
        jj = i + off
        if 0 <= jj < len(tokens):
            w = tokens[jj][0].lower().strip(".,)(")
            f[f"w{off:+d}:{w}"] += 1
            if abs(off) == 1:
                f[f"shape{off:+d}:{_shape(tokens[jj][0])}"] += 1
                if w in CUE:
                    f[f"cue{off:+d}:{w}"] += 1
        else:
            f[f"pad{off:+d}"] += 1
    return f, {}


def bio(spans: list[list], tokens: list[tuple[str, int, int]]) -> list[str]:
    out = []
    for _t, s, e in tokens:
        tag = "O"
        for a, b, name in spans:
            if s == a:
                tag = f"B-{name}"
            elif a < s and e <= b:
                tag = f"I-{name}"
        out.append(tag)
    return out


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=token_features)

    def fields(self, kind: str, lines: list[str]) -> dict[str, tuple[str, float]]:
        """{field: (value, confidence)} for an entry header given as one or two lines (no dates)."""
        text = " ¶ ".join(ln.strip() for ln in lines if ln and ln.strip())
        prep = _prepare(text, kind)
        tokens = prep["tokens"]
        if not tokens:
            return {}
        labels, probs = [], []
        for i in range(len(tokens)):
            lab, p = self.predict("", {"prep": prep, "i": i})
            labels.append(lab)
            probs.append(p)
        allowed = {t.upper() for t in FIELDS[kind]}
        spans: list[list] = []  # [name, start_char, end_char, min_prob]
        cur = None
        for (_t, s, e), lab, p in zip(tokens, labels, probs, strict=True):
            name = lab[2:] if lab != "O" else None
            if name not in allowed:
                name = None
            if name and (lab.startswith("B-") or cur is None or cur[0] != name):
                if cur:
                    spans.append(cur)
                cur = [name, s, e, p]
            elif name:
                cur[2], cur[3] = e, min(cur[3], p)
            else:
                if cur:
                    spans.append(cur)
                cur = None
        if cur:
            spans.append(cur)
        best: dict[str, tuple[str, float]] = {}
        for name, s, e, p in spans:
            key = name.lower()
            if key not in best or p > best[key][1]:
                best[key] = (text[s:e].strip(" ,|—–-@()"), float(p))
        return best


def training_rows(scale: float = 1.0) -> list[dict]:
    from ml.data_io import train_rows
    from ml.synth import generate

    return train_rows("m9", generate("m9", scale))


def train(rows: list[dict], seed: int):
    texts, labels, ctxs = [], [], []
    for r in rows:
        prep = _prepare(r["text"], r["kind"])
        tags = bio(r["spans"], prep["tokens"])
        for i, tag in enumerate(tags):
            texts.append("")
            labels.append(tag)
            ctxs.append({"prep": prep, "i": i})
    arrays, meta = fit_linear_text(
        texts, {"label": labels}, ctxs=ctxs, feature_fn=token_features, min_df=3, C=1.0, seed=seed
    )
    return arrays, {**meta, "version": VERSION, "labels": TAGS, "train_tokens": len(texts)}


# --- Rules baseline: the parser's existing split --------------------------------------------------
def rule_fields(kind: str, lines: list[str]) -> dict[str, str]:
    from apps.documents import parsing

    stype = "experience" if kind == "exp" else "education"
    items = parsing._build_items(stype, [ln for ln in lines if ln.strip()])
    if not items:
        return {}
    it = items[0]
    if kind == "exp":
        return {"role": it.get("role", ""), "org": it.get("organization", ""), "loc": it.get("location", "")}
    return {
        "inst": it.get("institution", ""),
        "deg": it.get("degree", ""),
        "field": it.get("field", ""),
        "loc": it.get("location", ""),
    }


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


CORE = {"exp": ["role", "org"], "edu": ["inst", "deg"]}


def deployed_fields(pred: Predictor, kind: str, lines: list[str], threshold: float) -> dict[str, str]:
    rules = rule_fields(kind, lines)
    model = pred.fields(kind, lines)
    out = dict(rules)
    for field in FIELDS[kind]:
        val, conf = model.get(field, ("", 0.0))
        if val and conf >= threshold:
            out[field] = val
    return out


def _lines(row: dict) -> list[str]:
    return [p.strip() for p in row["text"].split("¶")]


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    systems = {
        "rules": [rule_fields(r["kind"], _lines(r)) for r in rows],
        "model": [{k: v for k, (v, _c) in pred.fields(r["kind"], _lines(r)).items()} for r in rows],
        "deployed": [deployed_fields(pred, r["kind"], _lines(r), threshold) for r in rows],
    }
    result, extra = {}, []
    for name, preds in systems.items():
        core_hit = core_n = all_hit = all_n = 0
        per: Counter = Counter()
        per_n: Counter = Counter()
        for r, p in zip(rows, preds, strict=True):
            for field, gold in r["gold"].items():
                ok = _norm(p.get(field, "")) == _norm(gold)
                all_n += 1
                all_hit += ok
                per_n[field] += 1
                per[field] += ok
                if field in CORE[r["kind"]]:
                    core_n += 1
                    core_hit += ok
        core = core_hit / max(1, core_n)
        result[name] = {"accuracy": core, "macro_f1": core, "all_fields": all_hit / max(1, all_n)}
        extra.append(
            f"{name:9} core fields {core * 100:5.1f}% · all fields {all_hit / max(1, all_n) * 100:5.1f}% · "
            + " ".join(f"{f} {per[f] / per_n[f] * 100:.0f}%" for f in sorted(per_n))
        )
    result["model_share"] = sum(
        any(c >= threshold for _v, c in pred.fields(r["kind"], _lines(r)).values()) for r in rows
    ) / len(rows)
    result["extra_lines"] = extra
    return result


def predict_row(pred: Predictor, row: dict):
    got = pred.fields(row["kind"], _lines(row))
    return tuple(sorted((k, v) for k, (v, _c) in got.items())), 1.0


def baseline(row: dict) -> str:
    return "|".join(f"{k}={v}" for k, v in sorted(rule_fields(row["kind"], _lines(row)).items()))
