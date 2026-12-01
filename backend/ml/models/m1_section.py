"""M1 — section classifier: resume line (+ document context) -> section type or "none".

Replaces the exact synonym lookup in documents.parsing.heading_type when confident.
Features: word 1–2-grams and char 2–4-grams of the line (letter-spaced headings such
as "S K I L L S" are also collapsed), plus layout features: relative position, word
count, casing, trailing colon, bullet/digit/contact markers, and whether the
neighbouring lines look like body text."""

from __future__ import annotations

import re
from collections import Counter

from ml.features import ngram_features
from ml.models.linear_text import LinearTextPredictor, fit_linear_text

LABELS = [
    "none",
    "summary",
    "experience",
    "education",
    "skills",
    "projects",
    "certifications",
    "awards",
    "volunteering",
    "publications",
    "languages",
    "references",
]
#: Training settings (chosen on the dev set with python -m ml.improve).
HYPER = {"C": 2.0, "min_df": 3}
VERSION = "1.0.0"
DENSE = [
    "pos",
    "n_words",
    "upper",
    "title",
    "colon",
    "digit",
    "bullet",
    "contact",
    "short",
    "wide_gap",
    "next_bullet",
    "next_digit",
    "prev_short",
    "spaced",
]
BULLET_RE = re.compile(r"^\s*(?:[•●▪◦‣∙·*\-–]|\d{1,2}[.)])\s+")
SPACED_RE = re.compile(r"^(?:[A-Za-z&] ){3,}[A-Za-z]$")


def collapse(text: str) -> str:
    t = text.strip().strip(":—- ")
    return t.replace(" ", "") if SPACED_RE.match(t) else t


def features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    ctx = ctx or {}
    raw = (text or "").strip()
    clean = collapse(raw)
    head = re.split(r"\s{4,}", clean)[0]  # drop a glued-on second column
    feats = ngram_features(head)
    words = head.split()
    prev, nxt = (ctx.get("prev") or "").strip(), (ctx.get("next") or "").strip()
    letters = [c for c in head if c.isalpha()]
    dense = {
        "pos": float(ctx.get("pos", 0.5)),
        "n_words": min(len(words), 12) / 12,
        "upper": float(bool(letters) and all(c.isupper() for c in letters)),
        "title": float(bool(words) and all(w[:1].isupper() for w in words if w[:1].isalpha())),
        "colon": float(raw.endswith(":")),
        "digit": float(any(c.isdigit() for c in head)),
        "bullet": float(bool(BULLET_RE.match(raw))),
        "contact": float("@" in raw or "http" in raw.lower() or ".com" in raw.lower()),
        "short": float(len(words) <= 4),
        "wide_gap": float(bool(re.search(r"\S\s{4,}\S", raw))),
        "next_bullet": float(bool(BULLET_RE.match(nxt))),
        "next_digit": float(any(c.isdigit() for c in nxt)),
        "prev_short": float(0 < len(prev.split()) <= 4),
        "spaced": float(clean != raw.strip().strip(":—- ")),
    }
    return feats, dense


def ctx_of(row: dict) -> dict:
    return {"pos": row.get("pos", 0.5), "prev": row.get("prev", ""), "next": row.get("next", "")}


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def classify(self, line: str, ctx: dict | None = None) -> tuple[str, float]:
        return self.predict(line, ctx)


def train(rows: list[dict], seed: int):
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        {"label": [r["label"] for r in rows]},
        ctxs=[ctx_of(r) for r in rows],
        feature_fn=features,
        dense=DENSE,
        min_df=HYPER["min_df"],
        C=HYPER["C"],
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": LABELS}


def decide_label(
    rule: str, label: str, conf: float, threshold: float, line: str = "", prev_is_heading: bool = False
) -> str:
    """Deployed policy for one line ("none" = not a heading). An exact match on a known heading ("SKILLS", "Summary")
    is final: the model may not remove it or relabel it. Where the rules see nothing, a confident model may add a
    heading (unusual wording, letter-spaced or noisy PDF text) — but never out of body text: not on the line right after
    a heading (that line is the section's content, and a heading with no content would be discarded), and not on a
    comma-separated list or a full sentence. Used at runtime and in the evaluation, so both measure the same thing."""
    if rule != "none":
        return rule
    if conf < threshold or label == "none":
        return "none"
    if prev_is_heading or line.count(",") >= 2 or line.rstrip().endswith((".", "!", "?")):
        return "none"
    return label


def decide_row(row: dict, rule: str, label: str, conf: float, threshold: float) -> str:
    from apps.documents.parsing import rule_heading_type

    return decide_label(rule, label, conf, threshold, row["text"], bool(rule_heading_type(row.get("prev") or "")))


def baseline(row: dict) -> str:
    from apps.documents.parsing import heading_type

    return heading_type(row["text"]) or "none"


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    return pred.classify(row["text"], ctx_of(row))
