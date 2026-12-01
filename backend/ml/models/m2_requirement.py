"""M2 — requirement classifier: job-description line (+ current heading) ->
kind ∈ {required, preferred, responsibility, other} (+ internal "heading") and
category ∈ {skill, experience, education, soft, other}.

Decoding is sequential: a line the model labels "heading" becomes the context
for the following lines, so unusual headings ("You'll thrive here if you")
still steer the lines under them. Replaces the heading lists and cue regexes in
intelligence.jobmatch.parse_job_description when confident."""

from __future__ import annotations

import re
from collections import Counter

from ml.features import ngram_features
from ml.models.linear_text import LinearTextPredictor, fit_linear_text

#: Training settings (chosen on the dev set with python -m ml.improve).
HYPER = {"C": 2.0, "min_df": 3}
VERSION = "1.1.0"  # 1.1: training rows carry the same heading context decode() uses (train/serve skew fix)
KINDS = ["required", "preferred", "responsibility", "other"]
CATEGORIES = ["skill", "experience", "education", "soft", "other"]
DENSE = [
    "has_heading",
    "bullet",
    "years",
    "degree",
    "pref_cue",
    "req_cue",
    "n_words",
    "period",
    "colon",
    "upper",
    "you",
    "short",
]
BULLET_RE = re.compile(r"^\s*(?:[•●▪◦‣∙·*\-–]|\d{1,2}[.)])\s+")
YEARS_RE = re.compile(r"\d+\s*\+?\s*(?:-|–|to)?\s*\d*\s*\+?\s*(?:years?|yrs?)", re.I)
DEGREE_RE = re.compile(
    r"\b(bachelor|master|degree|b\.?sc|m\.?sc|bs|ms|phd|diploma|qualified|certif|licen[cs]e|registration)", re.I
)
PREF_RE = re.compile(
    r"\b(preferred|preferably|nice to have|a plus|bonus|desirable|ideally|advantage|beneficial|welcome)\b", re.I
)
REQ_RE = re.compile(r"\b(must|required|requires|minimum|mandatory|essential)\b", re.I)


def features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    ctx = ctx or {}
    line = BULLET_RE.sub("", text or "").strip()
    feats = ngram_features(line)
    heading = (ctx.get("heading") or "").strip()
    if heading:
        feats.update(ngram_features(heading, word_n=(1, 2), char_n=(3, 3), prefix="h:"))
    words = line.split()
    letters = [c for c in line if c.isalpha()]
    dense = {
        "has_heading": float(bool(heading)),
        "bullet": float(bool(BULLET_RE.match(text or ""))),
        "years": float(bool(YEARS_RE.search(line))),
        "degree": float(bool(DEGREE_RE.search(line))),
        "pref_cue": float(bool(PREF_RE.search(line))),
        "req_cue": float(bool(REQ_RE.search(line))),
        "n_words": min(len(words), 20) / 20,
        "period": float(line.endswith(".")),
        "colon": float(line.endswith(":")),
        "upper": float(bool(letters) and all(c.isupper() for c in letters)),
        "you": float(bool(re.match(r"(you|you'll|you will|you have|you are)\b", line, re.I))),
        "short": float(len(words) <= 6),
    }
    return feats, dense


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def classify(self, line: str, heading: str) -> dict[str, tuple[str, float]]:
        return self.predict_all(line, {"heading": heading})


def train(rows: list[dict], seed: int):
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        {"kind": [r["kind"] for r in rows], "category": [r["category"] for r in rows]},
        ctxs=[{"heading": r.get("heading", "")} for r in rows],
        feature_fn=features,
        dense=DENSE,
        min_df=HYPER["min_df"],
        C=HYPER["C"],
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": KINDS, "categories": CATEGORIES}


# --- Rules (baseline) and decoding ----------------------------------------------------------
def rule_lines(lines: list[str]) -> list[tuple[str, str]]:
    """What the current rules decide for each line: (kind, category). "unspecified" requirements count
    as "required" (an unqualified requirement is read as required — docs/ML_LABELLING.md)."""
    from apps.intelligence import jobmatch, lexicon

    jd = jobmatch.rule_parse_job_description("\n".join(lines))  # never the model path (would recurse)
    resp = set(jd["responsibilities"])
    reqs = [r for r in jd["requirements"] if not r["text"].startswith("Mentions ")]
    out = []
    for line in lines:
        if jobmatch._heading_kind(line):
            out.append(("heading", "other"))
            continue
        clean = jobmatch.BULLET_RE.sub("", line).strip().rstrip(";")
        match = next((r for r in reqs if r["text"] == clean[:400] or (r["text"] and r["text"] in clean)), None)
        if clean[:400] in resp:
            out.append(("responsibility", jobmatch._category(clean, lexicon.find_skills(clean))))
        elif match:
            out.append(("preferred" if match["kind"] == "preferred" else "required", match["category"]))
        else:
            out.append(("other", "other"))
    return out


def decode(
    pred: Predictor | None, lines: list[str], threshold: float, rules: list[tuple[str, str]] | None = None
) -> list[dict]:
    """Per line: kind, category and which engine decided each. Model answers are used when their
    confidence ≥ threshold (threshold 0 = model only); otherwise the rules' answer for that line."""
    rules = rules if rules is not None else rule_lines(lines)
    heading, out = "", []
    for line, (rk, rc) in zip(lines, rules, strict=True):
        if pred is None:
            kind, cat, ke, ce, kc = rk, rc, "rules", "rules", None
        else:
            res = pred.classify(line, heading)
            (mk, kc), (mc, cc) = res["kind"], res["category"]
            kind, ke = (mk, "model") if kc >= threshold else (rk, "rules")
            cat, ce = (mc, "model") if cc >= threshold else (rc, "rules")
        if kind == "heading":
            heading = line.strip().rstrip(":")
            cat = "other"
        out.append({"kind": kind, "category": cat, "kind_engine": ke, "category_engine": ce, "confidence": kc})
    return out


def _docs(rows: list[dict]) -> list[tuple[list[str], list[int | None]]]:
    """Rebuilds each test JD (authored heading lines re-inserted) and maps lines to labelled rows."""
    by_doc: dict[str, list[tuple[int, dict]]] = {}
    for i, r in enumerate(rows):
        by_doc.setdefault(r["doc"], []).append((i, r))
    docs = []
    for items in by_doc.values():
        items.sort(key=lambda x: x[1]["idx"])
        lines, idx, last = [], [], ""
        for i, r in items:
            if r["heading"] and r["heading"] != last:
                lines.append(r["heading"])
                idx.append(None)
                last = r["heading"]
            lines.append(r["text"])
            idx.append(i)
        docs.append((lines, idx))
    return docs


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    from ml.evaluate import classification

    preds = {name: [None] * len(rows) for name in ("rules", "model", "deployed")}
    model_decided = 0
    for lines, idx in _docs(rows):
        rules = rule_lines(lines)
        systems = {
            "rules": [{"kind": k, "category": c} for k, c in rules],
            "model": decode(pred, lines, 0.0, rules),
            "deployed": decode(pred, lines, threshold, rules),
        }
        for name, decided in systems.items():
            for j, d in zip(idx, decided, strict=True):
                if j is not None:
                    kind = "other" if d["kind"] == "heading" else d["kind"]
                    preds[name][j] = (kind, d["category"])
        model_decided += sum(
            1 for j, d in zip(idx, systems["deployed"], strict=True) if j is not None and d["kind_engine"] == "model"
        )
    truth_k = [r["kind"] for r in rows]
    truth_c = [r["category"] for r in rows]
    result, extra = {}, []
    for name, p in preds.items():
        k = classification(truth_k, [x[0] for x in p], KINDS)
        c = classification(truth_c, [x[1] for x in p], CATEGORIES)
        result[name] = {
            **k,
            "macro_f1": (k["macro_f1"] + c["macro_f1"]) / 2,
            "kind_macro_f1": k["macro_f1"],
            "category_macro_f1": c["macro_f1"],
            "category": c,
        }
        extra.append(
            f"{name:9} kind macro-F1 {k['macro_f1'] * 100:5.1f}% · category macro-F1 {c['macro_f1'] * 100:5.1f}%"
        )
    extra.append(
        "category per class (rules → deployed F1): "
        + ", ".join(
            f"{lab} {result['rules']['category']['per_class'].get(lab, {'f1': 0})['f1'] * 100:.0f}→{result['deployed']['category']['per_class'][lab]['f1'] * 100:.0f}"
            for lab in result["deployed"]["category"]["labels"]
        )
    )
    result["model_share"] = model_decided / len(rows)
    result["extra_lines"] = [
        "macro_f1 below = mean of the kind and category heads; per-class table = kind head",
        *extra,
    ]
    return result


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    res = pred.classify(row["text"], row.get("heading", ""))
    return res["kind"]


def baseline(row: dict) -> str:  # single-line suggestion for ml.label (no document context)
    return rule_lines([row["text"]])[0][0]
