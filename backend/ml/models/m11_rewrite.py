"""M11 — rewrite pattern picker: a duty-style bullet ("Responsible for the monthly sales report") -> the action-verb
family that best describes the work: build | improve | analyze | lead | communicate | support | research | operate.

The offline writing assistant (ai.offline.bullet) turns a weak bullet into stronger drafts by choosing an action verb
and keeping the user's own words. Today it chooses the verb family with keyword hints; this model reads the whole
phrase instead. The assistant still produces the wording from templates and the user's own text — the model only
changes which verb family is tried first, so no new claims can enter a draft."""

from __future__ import annotations

import re
from collections import Counter

from ml.features import ngram_features
from ml.models.linear_text import LinearTextPredictor, fit_linear_text

#: Training settings (chosen on the dev set with python -m ml.improve).
HYPER = {"C": 3.0, "min_df": 2}
VERSION = "1.0.0"
LABELS = ["build", "improve", "analyze", "lead", "communicate", "support", "research", "operate"]
OPENER_RE = re.compile(
    r"^\s*(?:i\s+)?(?:was responsible for|responsible for|duties included|tasked with|worked on|worked with|helped (?:to |with )?|assisted (?:with|in)|involved in|participated in|in charge of|handled|did)\s*",
    re.I,
)


def core(text: str) -> str:
    return OPENER_RE.sub("", (text or "").strip()).strip(" .")


def features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    s = core(text)
    feats = ngram_features(s, word_n=(1, 2), char_n=(3, 5))
    words = s.lower().split()
    if words:
        feats[f"first:{words[0]}"] += 1
        feats[f"last:{words[-1]}"] += 1
    return feats, {}


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def verb_family(self, text: str) -> tuple[str, float]:
        return self.predict(text)


def training_rows(scale: float = 1.0) -> list[dict]:
    from ml.data_io import train_rows
    from ml.synth import generate

    return train_rows("m11", generate("m11", scale))


def train(rows: list[dict], seed: int):
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        {"label": [r["label"] for r in rows]},
        feature_fn=features,
        min_df=HYPER["min_df"],
        C=HYPER["C"],
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": LABELS}


def rule_label(text: str) -> str:
    """The assistant's own keyword hints (ai.offline._topics): the best-scoring family, 'operate' when nothing matches."""
    from apps.intelligence.ai import offline

    return offline._topics(text)[0]


def baseline(row: dict) -> str:
    return rule_label(row["text"])


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    return pred.verb_family(row["text"])
