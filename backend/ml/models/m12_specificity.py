"""M12 — answer specificity: an interview-answer sentence -> specific | vague | filler.

Feeds the interview rubric's Clarity and Evidence notes: it replaces the single filler-word regex count with a
per-sentence reading, and names vague sentences so practice feedback can point at them. Scoring keeps the
five-criterion shape; the rubric's own regexes decide whenever the model is not confident."""

from __future__ import annotations

import re
from collections import Counter

from ml.features import ngram_features
from ml.models.linear_text import LinearTextPredictor, fit_linear_text

#: Training settings (chosen on the dev set with python -m ml.improve).
HYPER = {"C": 2.0, "min_df": 3}
VERSION = "1.0.0"
LABELS = ["specific", "vague", "filler"]
DENSE = [
    "n_words",
    "filler_ratio",
    "filler_count",
    "digit",
    "mid_capital",
    "first_person_past",
    "commas_per_word",
    "has_detail_word",
]
FILLER_RE = re.compile(
    r"\b(um+|uh+|er+|hmm+|like|you know|kind of|sort of|i mean|basically|actually|honestly|i guess|anyway|yeah|stuff|things)\b",
    re.I,
)
FP_PAST = re.compile(
    r"\bI\s+(?:then\s+|also\s+|personally\s+)?\w+(?:ed|ought|ote|ent|ade|uilt|an|ook|et|ound|ave|old|ept|egan)\b"
)
DETAIL_WORD = re.compile(r"\b(so that|which|after|because|until|before|then|from|to|using|with|by)\b", re.I)


def features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    s = (text or "").strip()
    words = s.split()
    n = max(1, len(words))
    fillers = len(FILLER_RE.findall(s))
    mid_cap = sum(1 for w in words[1:] if w[:1].isupper() and w.lower() not in {"i", "i'm", "i'd", "i've"})
    dense = {
        "n_words": min(len(words), 40) / 40,
        "filler_ratio": min(1.0, fillers / n),
        "filler_count": min(fillers, 8) / 8,
        "digit": float(any(c.isdigit() for c in s)),
        "mid_capital": float(mid_cap > 0),
        "first_person_past": float(bool(FP_PAST.search(s))),
        "commas_per_word": min(1.0, s.count(",") / n),
        "has_detail_word": float(bool(DETAIL_WORD.search(s))),
    }
    return ngram_features(s), dense


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def label(self, sentence: str) -> tuple[str, float]:
        return self.predict(sentence)


def training_rows(scale: float = 1.0) -> list[dict]:
    from ml.data_io import train_rows
    from ml.synth import generate

    return train_rows("m12", generate("m12", scale))


def train(rows: list[dict], seed: int):
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        {"label": [r["label"] for r in rows]},
        feature_fn=features,
        dense=DENSE,
        min_df=HYPER["min_df"],
        C=HYPER["C"],
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": LABELS}


# --- Rules baseline (declared before evaluation) ---------------------------------------------
def rule_label(sentence: str) -> str:
    """The rubric's FILLER regex (two or more hits, or more than 15% of the words) -> filler; a figure, a capitalised
    name or a first-person past-tense action of 9+ words -> specific; anything else -> vague."""
    s = (sentence or "").strip()
    words = s.split()
    fillers = len(FILLER_RE.findall(s))
    if fillers >= 2 or fillers / max(1, len(words)) > 0.15:
        return "filler"
    mid_cap = any(w[:1].isupper() and w.lower() not in {"i", "i'm", "i'd", "i've"} for w in words[1:])
    if any(c.isdigit() for c in s) or mid_cap or (FP_PAST.search(s) and len(words) >= 9):
        return "specific"
    return "vague"


def baseline(row: dict) -> str:
    return rule_label(row["text"])


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    return pred.label(row["text"])
