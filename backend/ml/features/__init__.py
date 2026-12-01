"""Feature extraction shared by training and inference.

The SAME Python functions produce features at training time (fed to
scikit-learn as a sparse matrix) and at inference time (dotted with exported
NumPy weights), so train/serve skew is impossible by construction.
"""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

WORD_RE = re.compile(r"[a-z0-9][a-z0-9+#.']*|[^\sa-z0-9]", re.I)


def words(text: str) -> list[str]:
    return [w.lower().strip(".'") or w for w in WORD_RE.findall(text or "")]


def ngram_features(text: str, *, word_n=(1, 2), char_n=(2, 4), prefix: str = "") -> Counter:
    """Word and character n-gram counts (characters within word boundaries, like sklearn's char_wb)."""
    feats: Counter = Counter()
    toks = words(text)
    for n in range(word_n[0], word_n[1] + 1):
        for i in range(len(toks) - n + 1):
            feats[f"{prefix}w{n}:{' '.join(toks[i : i + n])}"] += 1
    for tok in toks:
        padded = f" {tok} "
        for n in range(char_n[0], char_n[1] + 1):
            for i in range(len(padded) - n + 1):
                feats[f"{prefix}c{n}:{padded[i : i + n]}"] += 1
    return feats


class TextVectorizer:
    """Minimal TF-IDF over arbitrary string features with sublinear TF and L2 norm.

    `fit` builds the vocabulary (min_df) and smoothed IDF; `transform_one`
    returns (indices, values) for one example. Serialisable to plain lists.
    """

    def __init__(
        self, vocab: dict[str, int] | None = None, idf: np.ndarray | None = None, dense: list[str] | None = None
    ):
        self.vocab = vocab or {}
        self.idf = idf if idf is not None else np.zeros(0)
        self.dense = dense or []  # names of dense (non-text) features, appended after the vocabulary, not IDF-weighted

    @property
    def size(self) -> int:
        return len(self.vocab) + len(self.dense)

    def fit(self, docs: list[Counter], min_df: int = 2, dense: list[str] | None = None) -> TextVectorizer:
        df: Counter = Counter()
        for d in docs:
            df.update(d.keys())
        kept = sorted(f for f, c in df.items() if c >= min_df)
        self.vocab = {f: i for i, f in enumerate(kept)}
        n = len(docs)
        self.idf = np.array([math.log((1 + n) / (1 + df[f])) + 1.0 for f in kept], dtype=np.float32)
        self.dense = list(dense or [])
        return self

    def transform_one(self, feats: Counter, dense: dict[str, float] | None = None) -> tuple[np.ndarray, np.ndarray]:
        idx, val = [], []
        for f, c in feats.items():
            j = self.vocab.get(f)
            if j is not None:
                idx.append(j)
                val.append((1.0 + math.log(c)) * float(self.idf[j]))
        vals = np.asarray(val, dtype=np.float32)
        norm = float(np.linalg.norm(vals)) if len(vals) else 0.0
        if norm:
            vals /= norm
        if self.dense:
            base = len(self.vocab)
            dense = dense or {}
            idx.extend(base + k for k in range(len(self.dense)))
            vals = np.concatenate([vals, np.asarray([float(dense.get(n, 0.0)) for n in self.dense], dtype=np.float32)])
        return np.asarray(idx, dtype=np.int64), vals

    def to_arrays(self) -> dict:
        return {"idf": self.idf.astype(np.float32)}

    def to_meta(self) -> dict:
        return {"vocab": sorted(self.vocab, key=self.vocab.get), "dense": self.dense}

    @classmethod
    def from_saved(cls, meta: dict, arrays: dict) -> TextVectorizer:
        return cls(
            {f: i for i, f in enumerate(meta["vocab"])}, np.asarray(arrays["idf"], dtype=np.float32), meta["dense"]
        )


class LinearModel:
    """Multinomial logistic regression inference: softmax(W·x + b)."""

    def __init__(self, classes: list[str], coef: np.ndarray, intercept: np.ndarray):
        self.classes = list(classes)
        self.coef = np.asarray(coef, dtype=np.float32)  # (n_classes, n_features) or (1, n_features) for binary
        self.intercept = np.asarray(intercept, dtype=np.float32)

    def proba(self, idx: np.ndarray, val: np.ndarray) -> np.ndarray:
        logits = (
            self.coef[:, idx] @ val if len(idx) else np.zeros(self.coef.shape[0], dtype=np.float32)
        ) + self.intercept
        if self.coef.shape[0] == 1:  # binary sklearn layout: positive class score only
            p = 1.0 / (1.0 + math.exp(-float(logits[0])))
            return np.array([1.0 - p, p], dtype=np.float32)
        logits = logits - logits.max()
        e = np.exp(logits)
        return e / e.sum()

    def predict(self, idx: np.ndarray, val: np.ndarray) -> tuple[str, float]:
        p = self.proba(idx, val)
        k = int(np.argmax(p))
        return self.classes[k], float(p[k])
