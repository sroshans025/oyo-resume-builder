"""M4 — skill embeddings trained from scratch: document-level skill co-occurrence →
PPMI (context-distribution smoothing α=0.75) → truncated SVD → L2-normalised vectors
(LSA). No downloaded vectors.

Used in intelligence.jobmatch.match_resume to suggest *related* skills when a required
skill has no direct evidence. Semantic hits only ever produce the "verify" status."""

from __future__ import annotations

import numpy as np

VERSION = "1.0.0"
DIM = 48
ALPHA = 0.75


class Predictor:
    def __init__(self, vocab: list[str], vectors: np.ndarray, meta: dict):
        self.vocab = vocab
        self.index = {s.lower(): i for i, s in enumerate(vocab)}
        self.vectors = np.asarray(vectors, dtype=np.float32)
        self.version = str(meta.get("version", "?"))

    @classmethod
    def from_artefact(cls, arrays, meta):
        vectors = arrays["vectors"]
        if vectors.shape[0] != len(meta["vocab"]):
            raise ValueError("vocabulary/vector size mismatch")
        return cls(meta["vocab"], vectors, meta)

    def neighbours(self, skill: str, k: int = 5, min_sim: float = -1.0) -> list[tuple[str, float]]:
        i = self.index.get((skill or "").lower())
        if i is None:
            return []
        sims = self.vectors @ self.vectors[i]
        sims[i] = -np.inf
        order = np.argsort(-sims, kind="stable")[:k]
        return [(self.vocab[j], float(sims[j])) for j in order if sims[j] >= min_sim]


def training_rows(scale: float = 1.0) -> list[dict]:
    from ml.data_io import read_jsonl
    from ml.synth import stacks

    rows = stacks.generate(max(500, int(30000 * scale)))
    # Opted-in real data (ML_DATA_DIR/contributed) adds real co-occurrence when users have contributed.
    from apps.intelligence.lexicon import find_skills
    from ml.config import data_dir

    for f in sorted((data_dir() / "contributed").glob("*.jsonl")) if (data_dir() / "contributed").exists() else []:
        for r in read_jsonl(f):
            text = r.get("text") or " ".join(str(v) for v in (r.get("data") or {}).values())
            found = find_skills(text)
            if len(found) >= 2:
                rows.append({"text": ", ".join(found), "skills": found, "source": "opted_in", "split": "train"})
    return rows


def train(rows: list[dict], seed: int):
    from scipy.sparse import csr_matrix
    from sklearn.decomposition import TruncatedSVD

    from apps.intelligence.lexicon import entries

    vocab = sorted({c for c, _cat, _p in entries()})
    idx = {s: i for i, s in enumerate(vocab)}
    n = len(vocab)
    co = np.zeros((n, n), dtype=np.float64)
    for r in rows:
        ids = sorted({idx[s] for s in r["skills"] if s in idx})
        for a in ids:
            for b in ids:
                if a != b:
                    co[a, b] += 1.0
    total = co.sum()
    row_sum = co.sum(axis=1, keepdims=True)
    col = co.sum(axis=0) ** ALPHA
    col_p = col / col.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log((co / total) / ((row_sum / total) * col_p[None, :]))
    ppmi = np.nan_to_num(np.maximum(pmi, 0.0), posinf=0.0)
    svd = TruncatedSVD(n_components=min(DIM, n - 1), random_state=seed, algorithm="arpack")
    vectors = svd.fit_transform(csr_matrix(ppmi))  # U·Σ, L2-normalised below
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    vectors = np.where(norms > 0, vectors / np.maximum(norms, 1e-9), 0.0).astype(np.float32)
    seen = int((co.sum(axis=1) > 0).sum())
    return {"vectors": vectors}, {
        "vocab": vocab,
        "version": VERSION,
        "dim": int(vectors.shape[1]),
        "skills_with_data": seen,
    }


# --- Evaluation -------------------------------------------------------------------------------
def deployed_related(pred: Predictor | None, skill: str, threshold: float, k: int = 5) -> list[str]:
    """What match_resume uses: the lexicon's related skills first, then confident embedding neighbours."""
    from apps.intelligence.lexicon import related

    out = list(related(skill))
    if pred is not None:
        for s, _sim in pred.neighbours(skill, k=k * 2, min_sim=threshold):
            if s not in out and s != skill:
                out.append(s)
    return out[:k]


def _scores(lists: list[list[str]], truth: list[set[str]]) -> dict:
    prec, strict = [], []
    for got, gold in zip(lists, truth, strict=True):
        got = got[:5]
        hits = sum(1 for s in got if s in gold)
        prec.append(hits / len(got) if got else 0.0)
        strict.append(hits / 5)
    return {
        "precision_at_5": sum(prec) / len(prec),
        "strict_p_at_5": sum(strict) / len(strict),
        "coverage": sum(1 for g in lists if g) / len(lists),
        "accuracy": sum(prec) / len(prec),
        "macro_f1": sum(prec) / len(prec),
    }


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    from apps.intelligence.lexicon import related

    truth = [set(r["related"]) for r in rows]
    systems = {
        "rules": [related(r["skill"])[:5] for r in rows],
        "model": [[s for s, _ in pred.neighbours(r["skill"], 5)] for r in rows],
        "deployed": [deployed_related(pred, r["skill"], threshold) for r in rows],
    }
    result = {name: _scores(lists, truth) for name, lists in systems.items()}
    result["extra_lines"] = [
        f"{name:9} precision of returned {s['precision_at_5'] * 100:5.1f}% · strict P@5 {s['strict_p_at_5'] * 100:5.1f}% · "
        f"coverage {s['coverage'] * 100:5.1f}% of {len(rows)} query skills"
        for name, s in result.items()
    ]
    examples = ["PostgreSQL", "React", "Kafka", "Tableau", "Figma", "Accounting"]
    for ex in examples:
        result["extra_lines"].append(f"  {ex}: " + ", ".join(f"{s} {sim:.2f}" for s, sim in pred.neighbours(ex, 5)))
    return result


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    top = pred.neighbours(row["skill"], 1)
    return top[0] if top else ("", 0.0)


def baseline(row: dict) -> str:
    from apps.intelligence.lexicon import related

    return ", ".join(related(row["skill"])[:5])
