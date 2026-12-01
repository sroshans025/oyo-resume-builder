"""Shared building block: TF-IDF n-gram features (+ optional dense features)
-> multinomial logistic regression. Used by the classifier models (M1, M2, M5, M6).

Artefact arrays: idf, coef, intercept (one set per head; heads are prefixed,
e.g. "kind.coef"). Meta: vocab, dense, classes per head, feature settings."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable

import numpy as np

from ml.features import LinearModel, TextVectorizer, ngram_features

FeatureFn = Callable[[str, dict | None], tuple[Counter, dict[str, float]]]


def default_features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    return ngram_features(text), {}


class LinearTextPredictor:
    def __init__(self, vectorizer: TextVectorizer, heads: dict[str, LinearModel], feature_fn: FeatureFn, meta: dict):
        self.vectorizer = vectorizer
        self.heads = heads
        self.feature_fn = feature_fn
        self.meta = meta
        self.version = str(meta.get("version", "?"))

    def predict(self, text: str, ctx: dict | None = None, head: str = "label") -> tuple[str, float]:
        feats, dense = self.feature_fn(text, ctx)
        idx, val = self.vectorizer.transform_one(feats, dense)
        return self.heads[head].predict(idx, val)

    def predict_all(self, text: str, ctx: dict | None = None) -> dict[str, tuple[str, float]]:
        feats, dense = self.feature_fn(text, ctx)
        idx, val = self.vectorizer.transform_one(feats, dense)
        return {name: m.predict(idx, val) for name, m in self.heads.items()}

    @classmethod
    def from_saved(cls, arrays: dict, meta: dict, feature_fn: FeatureFn = default_features) -> LinearTextPredictor:
        vec = TextVectorizer.from_saved(meta, arrays)
        heads = {}
        for name, classes in meta["heads"].items():
            coef = arrays[f"{name}.coef"]
            if coef.shape[1] != vec.size:
                raise ValueError(f"head {name}: coef width {coef.shape[1]} != features {vec.size}")
            heads[name] = LinearModel(classes, coef, arrays[f"{name}.intercept"])
        return cls(vec, heads, feature_fn, meta)


def fit_linear_text(
    texts: list[str],
    labels: dict[str, list[str]],
    *,
    ctxs: list[dict | None] | None = None,
    feature_fn: FeatureFn = default_features,
    dense: list[str] | None = None,
    min_df: int = 2,
    C: float = 4.0,
    seed: int = 1729,
) -> tuple[dict[str, np.ndarray], dict]:
    """Trains one logistic-regression head per label set. scikit-learn is imported here only."""
    from scipy.sparse import csr_matrix
    from sklearn.linear_model import LogisticRegression

    ctxs = ctxs or [None] * len(texts)
    featured = [feature_fn(t, c) for t, c in zip(texts, ctxs, strict=True)]
    vec = TextVectorizer().fit([f for f, _d in featured], min_df=min_df, dense=dense)
    rows, cols, vals = [], [], []
    for r, (f, d) in enumerate(featured):
        idx, val = vec.transform_one(f, d)
        rows.extend([r] * len(idx))
        cols.extend(idx.tolist())
        vals.extend(val.tolist())
    X = csr_matrix((vals, (rows, cols)), shape=(len(texts), vec.size), dtype=np.float32)
    arrays = vec.to_arrays()
    heads = {}
    for name, y in labels.items():
        clf = LogisticRegression(C=C, max_iter=3000, random_state=seed, class_weight="balanced")
        clf.fit(X, y)
        arrays[f"{name}.coef"] = clf.coef_.astype(np.float32)
        arrays[f"{name}.intercept"] = clf.intercept_.astype(np.float32)
        heads[name] = [str(c) for c in clf.classes_]
    meta = {**vec.to_meta(), "heads": heads, "n_train": len(texts)}
    return arrays, meta
