"""M6 — STAR detector: interview-answer sentence (+ position in the answer) ->
situation | task | action | result | none.

Replaces the whole-answer regexes in career.rubric for the Structure and Evidence
criteria when enabled and confident; the rubric keeps its five-criterion shape."""

from __future__ import annotations

import re
from collections import Counter

from ml.features import ngram_features
from ml.models.linear_text import LinearTextPredictor, fit_linear_text

#: Training settings (chosen on the dev set with python -m ml.improve).
HYPER = {"C": 2.0, "min_df": 3}
VERSION = "1.0.0"
LABELS = ["situation", "task", "action", "result", "none"]
DENSE = [
    "pos",
    "first",
    "last",
    "starts_i",
    "has_i",
    "has_we",
    "first_person_past",
    "number",
    "modal",
    "n_words",
    "starts_connector",
]
FP_PAST = re.compile(
    r"\b(I|we)\s+(?:then\s+|also\s+|personally\s+)?\w+(?:ed|ought|ote|ent|ade|uilt|an|ook|et|ound|ave|old|ept)\b", re.I
)
MODAL = re.compile(r"\b(would|should|could|will|'d)\b", re.I)
CONNECTOR = re.compile(
    r"^(then|next|first|so|after|afterwards|finally|as a result|in the end|within|this meant)\b", re.I
)


def features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    ctx = ctx or {}
    s = (text or "").strip()
    pos = float(ctx.get("pos", 0.5))
    words = s.split()
    dense = {
        "pos": pos,
        "first": float(pos == 0.0),
        "last": float(pos == 1.0),
        "starts_i": float(s[:2] in ("I ", "I'")),
        "has_i": float(bool(re.search(r"\bI\b", s))),
        "has_we": float(bool(re.search(r"\bwe\b", s, re.I))),
        "first_person_past": float(bool(FP_PAST.search(s))),
        "number": float(any(c.isdigit() for c in s)),
        "modal": float(bool(MODAL.search(s))),
        "n_words": min(len(words), 30) / 30,
        "starts_connector": float(bool(CONNECTOR.match(s))),
    }
    return ngram_features(s), dense


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def label(self, sentence: str, pos: float) -> tuple[str, float]:
        return self.predict(sentence, {"pos": pos})


def train(rows: list[dict], seed: int):
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        {"label": [r["label"] for r in rows]},
        ctxs=[{"pos": r.get("pos", 0.5)} for r in rows],
        feature_fn=features,
        dense=DENSE,
        min_df=HYPER["min_df"],
        C=HYPER["C"],
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": LABELS}


def rule_label(sentence: str) -> str:
    """The rubric's regexes applied to one sentence. Order (declared before evaluation): an explicit task
    phrase first, then an outcome phrase, then a first-person action, then a situation cue."""
    from apps.career import rubric

    if rubric.TASK.search(sentence):
        return "task"
    if rubric.RESULT.search(sentence):
        return "result"
    if rubric.ACTION.search(sentence):
        return "action"
    if rubric.SITUATION.search(sentence):
        return "situation"
    return "none"


def baseline(row: dict) -> str:
    return rule_label(row["text"])


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    return pred.label(row["text"], row.get("pos", 0.5))
