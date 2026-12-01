"""M10 — evidence matcher: (job requirement, resume bullet) -> P(the bullet supports the requirement).

Used where the job-match report has a requirement that names no skill ("experience mentoring junior staff",
"excellent stakeholder communication"): it ranks the resume's bullets and shows the best one as *possible* evidence.
The match is informational — the status stays "verify" — and when no bullet clears the threshold the report says so
rather than pointing at a weak match.

Features (all computed identically at training and inference): stem overlap, idf-weighted overlap, tf-idf cosine,
character-trigram overlap, and two similarities in a small embedding space learned from the project's own
(requirement, bullet) pairs (PPMI + SVD), which lets "supervised a group" match "leading a team" without a synonym list.

Rules baseline: the share of the requirement's content words that appear in a unit's text, accepted at 0.4 or more."""

from __future__ import annotations

import math
import re

import numpy as np

VERSION = "1.0.0"
LABELS = ["none", "supports"]
FEATURES = [
    "overlap",
    "rule_overlap",
    "idf_overlap",
    "tfidf_cos",
    "char_jaccard",
    "emb_cos",
    "emb_align",
    "emb_cover",
    "bullet_len",
    "bullet_digit",
    "req_len",
    "first_match",
]
STOP = set(
    "a an and or the of to in for with on at by from as is are was were be been i my me we our you your it this that "
    "what how why when where which who have has had will would can could should may might must able ability "
    "experience experienced skills skill strong good excellent proven track record knowledge understanding "
    "demonstrable demonstrated working work comfortable familiar familiarity within across also etc via using use used "
    "required requirements preferred plus bonus desirable essential candidate role position team".split()
)
IRREGULAR = {
    "led": "lead",
    "built": "build",
    "ran": "run",
    "wrote": "write",
    "taught": "teach",
    "made": "make",
    "took": "take",
    "gave": "give",
    "held": "hold",
    "kept": "keep",
    "met": "meet",
    "sold": "sell",
    "found": "find",
    "spoke": "speak",
    "won": "win",
    "grew": "grow",
    "chose": "choose",
}
WORD_RE = re.compile(r"[a-z][a-z+#.]{2,}")


def stem(w: str) -> str:
    w = w.strip(".").lower()
    w = IRREGULAR.get(w, w)
    if len(w) > 5:
        for suf in ("ations", "ation", "ings", "ing", "ers", "er", "ed", "es", "ly", "s"):
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                w = w[: -len(suf)]
                break
    return w


def content_stems(text: str) -> list[str]:
    return [stem(w) for w in WORD_RE.findall((text or "").lower()) if w not in STOP]


def _char_grams(stems: list[str]) -> set[str]:
    s = " ".join(stems)
    return {s[i : i + 3] for i in range(len(s) - 2)}


class Predictor:
    def __init__(
        self, idf: dict[str, float], vocab: list[str], emb: np.ndarray, coef: np.ndarray, intercept: float, meta: dict
    ):
        self.idf = idf
        self.index = {w: i for i, w in enumerate(vocab)}
        self.emb = emb
        self.coef = coef.astype(np.float64)
        self.intercept = float(intercept)
        self.meta = meta
        self.version = str(meta.get("version", VERSION))
        self.default_idf = max(idf.values()) if idf else 3.0
        self._cache: dict[str, dict] = {}

    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls(meta["idf"], meta["emb_vocab"], arrays["emb"], arrays["coef"], float(arrays["intercept"][0]), meta)

    # -- per-text representation (cached: a resume's bullets are reused across requirements) ----------
    def rep(self, text: str) -> dict:
        got = self._cache.get(text)
        if got is not None:
            return got
        stems = content_stems(text)
        uniq = sorted(set(stems))
        weights = {s: self.idf.get(s, self.default_idf) for s in uniq}
        tf = {s: weights[s] for s in uniq}
        norm = math.sqrt(sum(v * v for v in tf.values())) or 1.0
        vecs = [(s, self.emb[self.index[s]]) for s in uniq if s in self.index]
        mean = None
        if vecs:
            m = sum(weights[s] * v for s, v in vecs)
            n = float(np.linalg.norm(m))
            mean = m / n if n else None
        got = {
            "stems": stems,
            "uniq": set(uniq),
            "w": weights,
            "tf": tf,
            "norm": norm,
            "vecs": dict(vecs),
            "mean": mean,
            "chars": _char_grams(stems),
            "lower": (text or "").lower(),
            "digit": any(c.isdigit() for c in text or ""),
        }
        if len(self._cache) > 4000:
            self._cache.clear()
        self._cache[text] = got
        return got

    def features(self, req: str, bullet: str) -> np.ndarray:
        q, b = self.rep(req), self.rep(bullet)
        qs = q["uniq"]
        common = qs & b["uniq"]
        n_q = max(1, len(qs))
        idf_q = sum(q["w"].values()) or 1.0
        rule = sum(1 for w in qs if w in b["lower"]) / n_q
        cos = sum(q["tf"][s] * b["tf"][s] for s in common) / (q["norm"] * b["norm"])
        cj = len(q["chars"] & b["chars"]) / max(1, len(q["chars"] | b["chars"]))
        emb_cos = float(q["mean"] @ b["mean"]) if q["mean"] is not None and b["mean"] is not None else 0.0
        align, covered = 0.0, 0
        if q["vecs"] and b["vecs"]:
            bv = np.stack(list(b["vecs"].values()))
            for v in q["vecs"].values():
                align += float(max(0.0, (bv @ v).max()))
                covered += 1
        f = {
            "overlap": len(common) / n_q,
            "rule_overlap": rule,
            "idf_overlap": sum(q["w"][s] for s in common) / idf_q,
            "tfidf_cos": cos,
            "char_jaccard": cj,
            "emb_cos": max(0.0, emb_cos),
            "emb_align": align / covered if covered else 0.0,
            "emb_cover": covered / n_q,
            "bullet_len": min(len(b["stems"]), 40) / 40,
            "bullet_digit": float(b["digit"]),
            "req_len": min(len(q["stems"]), 10) / 10,
            "first_match": float(bool(q["stems"]) and bool(b["stems"]) and q["stems"][0] == b["stems"][0]),
        }
        return np.array([f[k] for k in FEATURES], dtype=np.float64)

    def score(self, req: str, bullet: str) -> float:
        z = float(self.features(req, bullet) @ self.coef) + self.intercept
        return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))

    def rank(self, req: str, bullets: list[str]) -> list[tuple[int, float]]:
        """[(index, probability)] best first."""
        return sorted(((i, self.score(req, b)) for i, b in enumerate(bullets)), key=lambda x: -x[1])


def training_rows(scale: float = 1.0) -> list[dict]:
    from ml.data_io import train_rows
    from ml.synth import generate

    return train_rows("m10", generate("m10", scale))


def _fit_embeddings(rows: list[dict], vocab: list[str], dim: int = 32) -> np.ndarray:
    from sklearn.decomposition import TruncatedSVD

    index = {w: i for i, w in enumerate(vocab)}
    co = np.zeros((len(vocab), len(vocab)), dtype=np.float64)
    for r in rows:
        if r["label"] != "supports":
            continue
        for a in set(content_stems(r["text"])):
            for b in set(content_stems(r["bullet"])):
                if a in index and b in index:
                    co[index[a], index[b]] += 1
    co = co + co.T
    total = co.sum() or 1.0
    row = co.sum(axis=1, keepdims=True)
    col = co.sum(axis=0, keepdims=True)
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log((co * total) / (row @ col))
    ppmi = np.where(np.isfinite(pmi) & (pmi > 0), pmi, 0.0)
    svd = TruncatedSVD(n_components=min(dim, len(vocab) - 1), random_state=1729)
    vecs = svd.fit_transform(ppmi)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    return (vecs / np.where(norms == 0, 1, norms)).astype(np.float32)


def train(rows: list[dict], seed: int):
    from collections import Counter

    from sklearn.linear_model import LogisticRegression

    docs = [set(content_stems(r["text"])) for r in rows] + [set(content_stems(r["bullet"])) for r in rows]
    df: Counter = Counter()
    for d in docs:
        df.update(d)
    n = len(docs)
    idf = {w: math.log((1 + n) / (1 + c)) + 1.0 for w, c in df.items()}
    vocab = sorted(w for w, c in df.items() if c >= 2)
    emb = _fit_embeddings(rows, vocab)
    probe = Predictor(idf, vocab, emb, np.zeros(len(FEATURES)), 0.0, {"version": VERSION})
    X = np.array([probe.features(r["text"], r["bullet"]) for r in rows])
    y = np.array([1 if r["label"] == "supports" else 0 for r in rows])
    clf = LogisticRegression(C=2.0, max_iter=2000, random_state=seed, class_weight="balanced").fit(X, y)
    arrays = {"emb": emb, "coef": clf.coef_[0].astype(np.float32), "intercept": clf.intercept_.astype(np.float32)}
    meta = {
        "version": VERSION,
        "labels": LABELS,
        "features": FEATURES,
        "idf": idf,
        "emb_vocab": vocab,
        "train_pairs": len(rows),
    }
    return arrays, meta


# --- Rules baseline (the existing job-match fallback) -------------------------------------------
def rule_overlap(req: str, unit: str) -> float:
    from apps.intelligence.jobmatch import STOP as JM_STOP

    words = [w for w in re.findall(r"[a-z][a-z+#.]{2,}", req.lower()) if w not in JM_STOP]
    uniq = set(words)
    ut = unit.lower()
    return sum(1 for w in uniq if w in ut) / max(1, len(uniq))


def _correct(choice: int | None, row: dict) -> bool:
    supports = {i for i, c in enumerate(row["candidates"]) if c["supports"]}
    return (choice is None) if not supports else (choice in supports)


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    result, extra = {}, []

    def rules_pick(row):
        scores = [rule_overlap(row["text"], c["text"]) for c in row["candidates"]]
        best = max(range(len(scores)), key=lambda i: scores[i])
        return best if scores[best] >= 0.4 else None

    def model_pick(row, thr):
        ranked = pred.rank(row["text"], [c["text"] for c in row["candidates"]])
        return (ranked[0][0], ranked[0][1]) if ranked else (None, 0.0)

    picks = {"rules": [rules_pick(r) for r in rows]}
    picks["model"] = [(model_pick(r, 0.5)[0] if model_pick(r, 0.5)[1] >= 0.5 else None) for r in rows]
    deployed = []
    for r in rows:
        i, p = model_pick(r, threshold)
        deployed.append(i if p >= threshold else rules_pick(r))
    picks["deployed"] = deployed
    supported = [i for i, r in enumerate(rows) if any(c["supports"] for c in r["candidates"])]
    unsupported = [i for i in range(len(rows)) if i not in set(supported)]
    for name, choice in picks.items():
        ok = [_correct(choice[i], rows[i]) for i in range(len(rows))]
        acc = sum(ok) / len(rows)
        top1 = sum(ok[i] for i in supported) / max(1, len(supported))
        abstain = sum(ok[i] for i in unsupported) / max(1, len(unsupported))
        result[name] = {"accuracy": acc, "macro_f1": acc, "top1_supported": top1, "abstain_correct": abstain}
        extra.append(
            f"{name:9} correct {acc * 100:5.1f}% · right bullet when one exists {top1 * 100:5.1f}% · says 'no evidence' when none {abstain * 100:5.1f}%"
        )
    result["model_share"] = sum(model_pick(r, threshold)[1] >= threshold for r in rows) / len(rows)
    result["extra_lines"] = extra
    return result


def predict_row(pred: Predictor, row: dict):
    ranked = pred.rank(row["text"], [c["text"] for c in row["candidates"]])
    return ranked[0][0], round(ranked[0][1], 6)


def baseline(row: dict) -> str:
    scores = [rule_overlap(row["text"], c["text"]) for c in row["candidates"]]
    return str(max(range(len(scores)), key=lambda i: scores[i]))
