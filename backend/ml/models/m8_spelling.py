"""M8 — spelling checker: a word that is not in the in-house vocabulary -> P(it is a typo) and a suggested correction.

Not a dictionary lookup: for an unknown word the model combines how close the nearest known word is (edit distance,
shared letters, transposition), how common that neighbour is, how plausible the unknown word's letter sequence is
(character trigram model), and whether it is a regular inflection or compound of known words or a capitalised name.
It is trained on typos injected into the vocabulary's own words versus real-but-unseen words that were held out, so
"unknown but valid" (tools, names, British spellings) is a learned class rather than an afterthought.

Rules baseline: the fixed COMMON_MISSPELLINGS list used by the health check and the offline proofreader.
Output only ever *suggests*: the UI shows "possible typo", the user decides."""

from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

VERSION = "1.0.0"
LABELS = ["valid", "typo"]
MIN_LEN = 4
ALPHA = re.compile(r"[A-Za-z]+")
SYMBOLS = "^abcdefghijklmnopqrstuvwxyz$"
SYM = {c: i for i, c in enumerate(SYMBOLS)}
NEIGHBOURS = {
    "q": "wa",
    "w": "qeas",
    "e": "wrsd",
    "r": "etdf",
    "t": "ryfg",
    "y": "tugh",
    "u": "yihj",
    "i": "uokj",
    "o": "ipkl",
    "p": "ol",
    "a": "qwsz",
    "s": "awedxz",
    "d": "serfcx",
    "f": "drtgvc",
    "g": "ftyhbv",
    "h": "gyujnb",
    "j": "huikmn",
    "k": "jiolm",
    "l": "kop",
    "z": "asx",
    "x": "zsdc",
    "c": "xdfv",
    "v": "cfgb",
    "b": "vghn",
    "n": "bhjm",
    "m": "njk",
}
FEATURES = [
    "has_cand",
    "dist1",
    "dist2",
    "cand_freq",
    "length",
    "same_first",
    "same_last",
    "transposition",
    "lm_word",
    "lm_min",
    "lm_gain",
    "inflect_ok",
    "compound_ok",
    "capital",
    "n_close",
    "doubled_letter_diff",
]
SUFFIXES = (
    "ing",
    "ed",
    "es",
    "s",
    "ly",
    "er",
    "ers",
    "ation",
    "ations",
    "ment",
    "ments",
    "ness",
    "ity",
    "ies",
    "est",
    "al",
)


def _deletes(w: str, k: int) -> set[str]:
    out = {w}
    frontier = {w}
    for _ in range(k):
        nxt = set()
        for s in frontier:
            for i in range(len(s)):
                nxt.add(s[:i] + s[i + 1 :])
        out |= nxt
        frontier = nxt
    return out


def damerau(a: str, b: str, cap: int = 3) -> int:
    """Restricted Damerau-Levenshtein distance, early-exit above `cap`."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev2, prev = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
        if min(cur) > cap:
            return cap + 1
    return prev[-1]


class Speller:
    """Vocabulary + candidate index + character LM + (optionally) classifier weights."""

    def __init__(
        self,
        vocab: dict[str, int],
        lm: np.ndarray | None = None,
        coef: np.ndarray | None = None,
        intercept: float = 0.0,
        meta: dict | None = None,
    ):
        self.freq = vocab
        self.lm = lm
        self.coef = coef
        self.intercept = float(intercept)
        self.meta = meta or {}
        self.version = str(self.meta.get("version", VERSION))
        self.index: dict[str, list[str]] = {}
        for w in vocab:
            if len(w) < MIN_LEN:
                continue
            for d in _deletes(w, 2 if len(w) >= 7 else 1):
                self.index.setdefault(d, []).append(w)

    # --- character LM -------------------------------------------------------------------------
    @staticmethod
    def build_lm(vocab: dict[str, int]) -> np.ndarray:
        counts = np.zeros((len(SYMBOLS),) * 3, dtype=np.float64)
        for w, f in vocab.items():
            if not w.isalpha() or not w.isascii():
                continue
            seq = ["^", "^", *w, "$"]
            weight = math.sqrt(f)
            for a, b, c in zip(seq, seq[1:], seq[2:], strict=False):
                counts[SYM[a], SYM[b], SYM[c]] += weight
        prob = (counts + 0.05) / (counts.sum(axis=2, keepdims=True) + 0.05 * len(SYMBOLS))
        return np.log(prob).astype(np.float32)

    def lm_score(self, w: str) -> tuple[float, float]:
        seq = ["^", "^", *w, "$"]
        vals = [
            float(self.lm[SYM[a], SYM[b], SYM[c]])
            for a, b, c in zip(seq, seq[1:], seq[2:], strict=False)
            if a in SYM and b in SYM and c in SYM
        ]
        if not vals:
            return -6.0, -6.0
        return sum(vals) / len(vals), min(vals)

    # --- candidates -----------------------------------------------------------------------------
    def candidates(self, w: str, exclude: set[str] | None = None) -> list[tuple[int, int, str]]:
        """(distance, -freq, word) for known words within edit distance 2, best first."""
        found: dict[str, int] = {}
        for d in _deletes(w, 2 if len(w) >= 7 else 1):
            for cand in self.index.get(d, ()):
                if cand == w or (exclude and cand in exclude) or cand in found:
                    continue
                dist = damerau(w, cand, 2)
                if dist <= 2:
                    found[cand] = dist
        return sorted((dist, -self.freq[c], c) for c, dist in found.items())

    def _stem_ok(self, w: str, exclude: set[str] | None) -> bool:
        def known(x: str) -> bool:
            return len(x) >= 3 and x in self.freq and not (exclude and x in exclude)

        for suf in SUFFIXES:
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                stem = w[: -len(suf)]
                if (
                    known(stem)
                    or known(stem + "e")
                    or known(stem + "y")
                    or (len(stem) > 3 and stem[-1] == stem[-2] and known(stem[:-1]))
                ):
                    return True
        return False

    def _compound_ok(self, w: str, exclude: set[str] | None) -> bool:
        for i in range(3, len(w) - 2):
            a, b = w[:i], w[i:]
            if a in self.freq and b in self.freq and not (exclude and (a in exclude or b in exclude)):
                return True
        return False

    # --- features -------------------------------------------------------------------------------
    def features(self, w: str, capital: bool = False, exclude: set[str] | None = None) -> tuple[np.ndarray, str | None]:
        cands = self.candidates(w, exclude)
        best = cands[0] if cands else None
        lm_w, lm_min = self.lm_score(w)
        f = {k: 0.0 for k in FEATURES}
        suggestion = None
        if best:
            dist, negf, cand = best
            suggestion = cand
            lm_c, _ = self.lm_score(cand)
            f.update(
                has_cand=1.0,
                dist1=float(dist == 1),
                dist2=float(dist == 2),
                cand_freq=min(1.0, math.log10(-negf + 1) / 3),
                same_first=float(w[0] == cand[0]),
                same_last=float(w[-1] == cand[-1]),
                transposition=float(dist == 1 and len(w) == len(cand) and sorted(w) == sorted(cand)),
                lm_gain=max(-2.0, min(2.0, lm_c - lm_w)),
                n_close=min(5, sum(1 for c in cands if c[0] == 1)) / 5,
                doubled_letter_diff=float(re.sub(r"(.)\1", r"\1", w) == re.sub(r"(.)\1", r"\1", cand)),
            )
        f.update(
            length=min(len(w), 14) / 14,
            lm_word=max(-6.0, lm_w) / 6 + 1,
            lm_min=max(-8.0, lm_min) / 8 + 1,
            inflect_ok=float(self._stem_ok(w, exclude)),
            compound_ok=float(self._compound_ok(w, exclude)),
            capital=float(capital),
        )
        return np.array([f[k] for k in FEATURES], dtype=np.float32), suggestion

    def p_typo(self, w: str, capital: bool = False) -> tuple[float, str | None]:
        x, suggestion = self.features(w, capital)
        z = float(x @ self.coef) + self.intercept
        return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z)))), suggestion


class Predictor(Speller):
    @classmethod
    def from_artefact(cls, arrays, meta):
        vocab = {w: int(f) for w, f in meta["vocab"]}
        return cls(
            vocab,
            lm=arrays["lm"],
            coef=arrays["coef"].astype(np.float64),
            intercept=float(arrays["intercept"][0]),
            meta=meta,
        )

    def check(self, text: str, threshold: float = 0.5) -> list[dict]:
        """Possible typos in `text`: [{word, start, end, suggestion, confidence}], most likely first."""
        out = []
        for m in ALPHA.finditer(text or ""):
            w = m.group(0)
            lw = w.lower()
            if len(lw) < MIN_LEN or lw in self.freq or w.isupper():
                continue
            before = text[m.start() - 1] if m.start() else " "
            after = text[m.end()] if m.end() < len(text) else " "
            if (
                before in "@./#_+"
                or after in "@/#_+"
                or (after == "." and text[m.end() : m.end() + 2] != ". " and text[m.end() : m.end() + 1] != ".")
            ):
                continue  # part of an email, URL, file name or identifier
            # capitalised and not the first word of a sentence -> probably a name
            sentence_start = (
                not re.search(r"[A-Za-z0-9,;:]\s*$", text[: m.start()])
                or re.search(r"[.!?]\s+$", text[: m.start()]) is not None
            )
            capital = w[0].isupper() and not sentence_start
            p, suggestion = self.p_typo(lw, capital)
            if p >= threshold and suggestion:
                out.append({"word": w, "start": m.start(), "end": m.end(), "suggestion": suggestion, "confidence": p})
        return sorted(out, key=lambda d: -d["confidence"])


# --- Vocabulary ------------------------------------------------------------------------------------
def build_vocab() -> dict[str, int]:
    """Authored word list + skill lexicon terms + words from this project's own generators, docs and UI copy."""
    import glob
    from pathlib import Path

    from apps.intelligence import lexicon
    from apps.intelligence.ai.offline import COMMON_MISSPELLINGS
    from ml.synth import words_en

    counts: Counter = Counter()
    for w in words_en.words():
        counts[w] += 8
    for canonical, _cat, _pat in lexicon.entries():
        for tok in re.findall(r"[a-z]{3,}", canonical.lower()):
            counts[tok] += 4

    def walk(obj):
        if isinstance(obj, str):
            yield obj
        elif isinstance(obj, (list, tuple, set)):
            for o in obj:
                yield from walk(o)
        elif isinstance(obj, dict):
            for o in obj.values():
                yield from walk(o)

    import importlib

    for name in ("common", "bullets", "jobs", "resumes", "star", "stacks", "specificity", "roles", "skill_spans"):
        mod = importlib.import_module(f"ml.synth.{name}")
        for attr, value in vars(mod).items():
            if attr.isupper():
                for s in walk(value):
                    for tok in re.findall(r"[a-z]{3,}", s.lower()):
                        counts[tok] += 3
    root = Path(__file__).resolve().parents[3]
    prose = (
        glob.glob(str(root / "docs" / "*.md"))
        + [str(root / "README.md")]
        + glob.glob(str(root / "frontend" / "src" / "**" / "*.tsx"), recursive=True)
    )
    prose_counts: Counter = Counter()
    for path in prose:
        if "/test/" in path.replace("\\", "/"):
            continue
        prose_counts.update(re.findall(r"[a-z]{3,}", Path(path).read_text(encoding="utf-8", errors="ignore").lower()))
    for tok, n in prose_counts.items():
        if n >= 2:
            counts[tok] += min(n, 10)
    for wrong in COMMON_MISSPELLINGS:  # never treat a known misspelling as valid, whatever the corpus says
        counts.pop(wrong, None)
    return dict(counts)


# --- Training --------------------------------------------------------------------------------------
def make_typo(word: str, r) -> str | None:
    ops = r.choice(["swap", "delete", "double", "replace", "vowel", "undouble", "insert"])
    i = r.randrange(1, len(word) - 1)
    if ops == "swap":
        t = word[:i] + word[i + 1] + word[i] + word[i + 2 :] if i + 2 <= len(word) else word
    elif ops == "delete":
        t = word[:i] + word[i + 1 :]
    elif ops == "double":
        t = word[:i] + word[i] + word[i:]
    elif ops == "replace":
        n = NEIGHBOURS.get(word[i], "")
        t = word[:i] + (r.choice(n) if n else word[i]) + word[i + 1 :]
    elif ops == "vowel":
        swaps = {"a": "e", "e": "a", "i": "e", "o": "a", "u": "o"}
        idx = [k for k, ch in enumerate(word[1:-1], 1) if ch in swaps]
        if not idx:
            return None
        k = r.choice(idx)
        t = word[:k] + swaps[word[k]] + word[k + 1 :]
    elif ops == "undouble":
        idx = [k for k in range(1, len(word)) if word[k] == word[k - 1]]
        if not idx:
            return None
        k = r.choice(idx)
        t = word[:k] + word[k + 1 :]
    else:
        t = word[:i] + r.choice("aeiourstn") + word[i:]
    return t if t != word and len(t) >= MIN_LEN else None


def training_rows(scale: float = 1.0) -> list[dict]:
    """Not row-based: the 'rows' are examples (word, label, capital, held-out) built from the vocabulary."""
    import random

    from ml.config import SEED

    r = random.Random(SEED + 8)
    vocab = build_vocab()
    words = sorted(w for w, f in vocab.items() if w.isalpha() and w.isascii())
    longish = [w for w in words if len(w) >= 5]
    held = set(r.sample(longish, int(0.14 * len(longish))))
    rows = []
    n_pos, n_neg = max(300, int(7000 * scale)), max(300, int(8000 * scale))
    weights = [math.sqrt(vocab[w]) for w in longish]
    for _ in range(n_pos):
        w = r.choices(longish, weights)[0]
        t = make_typo(w, r)
        if t and t not in vocab:
            rows.append(
                {"text": t, "label": "typo", "capital": False, "held": [], "source": "synthetic", "split": "train"}
            )
    held_list = sorted(held)
    for _ in range(n_neg):
        w = r.choice(held_list)
        rows.append(
            {
                "text": w,
                "label": "valid",
                "capital": r.random() < 0.2,
                "held": [w],
                "source": "synthetic",
                "split": "train",
            }
        )
    meta_row = {
        "text": "__vocab__",
        "label": "meta",
        "vocab": sorted(vocab.items()),
        "source": "synthetic",
        "split": "train",
    }
    return [meta_row, *rows]


def train(rows: list[dict], seed: int):
    from sklearn.linear_model import LogisticRegression

    meta_row = next(r for r in rows if r["label"] == "meta")
    vocab = {w: f for w, f in meta_row["vocab"]}
    lm = Speller.build_lm(vocab)
    speller = Speller(vocab, lm=lm)
    X, y = [], []
    for r in rows:
        if r["label"] == "meta":
            continue
        x, _s = speller.features(r["text"], r["capital"], set(r["held"]))
        X.append(x)
        y.append(1 if r["label"] == "typo" else 0)
    clf = LogisticRegression(C=2.0, max_iter=2000, random_state=seed, class_weight="balanced")
    clf.fit(np.array(X), np.array(y))
    arrays = {"coef": clf.coef_[0].astype(np.float32), "intercept": clf.intercept_.astype(np.float32), "lm": lm}
    meta = {
        "version": VERSION,
        "labels": LABELS,
        "features": FEATURES,
        "vocab": sorted(vocab.items()),
        "n_vocab": len(vocab),
        "train_examples": len(y),
    }
    return arrays, meta


# --- Rules baseline and evaluation -----------------------------------------------------------------
def rules_flag(text: str) -> set[str]:
    from apps.intelligence.ai.offline import COMMON_MISSPELLINGS

    low = (text or "").lower()
    return {w for w in COMMON_MISSPELLINGS if " " not in w and re.search(rf"\b{re.escape(w)}\b", low)}


def _prf(pred_sets: list[set], gold_sets: list[set]) -> dict:
    tp = sum(len(p & g) for p, g in zip(pred_sets, gold_sets, strict=True))
    npred, ngold = sum(len(p) for p in pred_sets), sum(len(g) for g in gold_sets)
    prec = tp / npred if npred else 1.0
    rec = tp / ngold if ngold else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {
        "precision": prec,
        "recall": rec,
        "f1": f1,
        "macro_f1": f1,
        "accuracy": f1,
        "tp": tp,
        "fp": npred - tp,
        "fn": ngold - tp,
    }


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    gold = [{w.lower() for w in r.get("typos", [])} for r in rows]
    rules = [rules_flag(r["text"]) for r in rows]
    model = [{d["word"].lower() for d in pred.check(r["text"], 0.5)} for r in rows]
    deployed = [
        rl | {d["word"].lower() for d in pred.check(r["text"], threshold)} for rl, r in zip(rules, rows, strict=True)
    ]
    result, extra = {}, []
    clean = [i for i, g in enumerate(gold) if not g]
    for name, sets in (("rules", rules), ("model", model), ("deployed", deployed)):
        res = _prf(sets, gold)
        res["false_alarm_rows"] = sum(bool(sets[i]) for i in clean) / max(1, len(clean))
        result[name] = res
        extra.append(
            f"{name:9} word P {res['precision'] * 100:5.1f}% · R {res['recall'] * 100:5.1f}% · F1 {res['f1'] * 100:5.1f}% · "
            f"clean bullets with a false alarm {res['false_alarm_rows'] * 100:4.1f}% (tp {res['tp']}, fp {res['fp']}, fn {res['fn']})"
        )
    result["extra_lines"] = extra
    result["model_share"] = 1.0
    return result


def predict_row(pred: Predictor, row: dict):
    return tuple(sorted(d["word"].lower() for d in pred.check(row["text"], 0.5))), 1.0


def baseline(row: dict) -> str:
    return ",".join(sorted(rules_flag(row["text"])))
