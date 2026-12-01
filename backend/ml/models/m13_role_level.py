"""M13 — role family and seniority: a resume headline/summary (or a job title line) -> family + level.

Two heads on shared n-gram features: `family` (software, data, design, product, marketing, sales, finance, operations,
people, healthcare, education, other) and `level` (intern, junior, mid, senior, lead). Used to describe how a resume
reads, and to compare it with the level a job asks for. It never changes a score; it only adds an explained note.

Rules baseline: title keywords for the family; prefix words and "N years" for the level."""

from __future__ import annotations

import re
from collections import Counter

from ml.features import ngram_features
from ml.models.linear_text import LinearTextPredictor, fit_linear_text

#: Training settings (chosen on the dev set with python -m ml.improve).
HYPER = {"C": 2.0, "min_df": 3}
VERSION = "1.0.0"
FAMILIES = [
    "software",
    "data",
    "design",
    "product",
    "marketing",
    "sales",
    "finance",
    "operations",
    "people",
    "healthcare",
    "education",
    "other",
]
LEVELS = ["intern", "junior", "mid", "senior", "lead"]
DENSE = ["years", "years_known", "team_size", "has_digit"]
_NUM = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "fifteen": 15,
}
YEARS_RE = re.compile(r"\b(\d{1,2}|" + "|".join(_NUM) + r")\+?\s*(?:years?|yrs?)\b", re.I)
TEAM_RE = re.compile(r"\b(?:team of|managing|leading)\s+(\d{1,3}|" + "|".join(_NUM) + r")\b", re.I)


def _num(tok: str) -> int:
    return int(tok) if tok.isdigit() else _NUM.get(tok.lower(), 0)


def years_in(text: str) -> int | None:
    vals = [_num(m.group(1)) for m in YEARS_RE.finditer(text or "")]
    return max(vals) if vals else None


def features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    s = (text or "").strip()
    feats = ngram_features(s)
    first = s.split(" ", 1)[0].lower().strip(".,") if s else ""
    feats[f"first:{first}"] += 1
    y = years_in(s)
    team = TEAM_RE.search(s)
    dense = {
        "years": min(y or 0, 20) / 20,
        "years_known": float(y is not None),
        "team_size": min(_num(team.group(1)) if team else 0, 40) / 40,
        "has_digit": float(any(c.isdigit() for c in s)),
    }
    return feats, dense


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def read(self, text: str) -> dict[str, tuple[str, float]]:
        return self.predict_all(text)


def training_rows(scale: float = 1.0) -> list[dict]:
    from ml.data_io import train_rows
    from ml.synth import generate

    return train_rows("m13", generate("m13", scale))


def train(rows: list[dict], seed: int):
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        {"family": [r["family"] for r in rows], "level": [r["level"] for r in rows]},
        feature_fn=features,
        dense=DENSE,
        min_df=HYPER["min_df"],
        C=HYPER["C"],
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": FAMILIES, "levels": LEVELS}


# --- Rules baseline (declared before evaluation) ---------------------------------------------
FAMILY_KEYWORDS = [
    (
        "software",
        r"software|developer|programmer|backend|back-end|front-?end|full.?stack|devops|\bsre\b|reliability engineer|qa engineer|test automation|firmware|embedded|android|\bios\b|web engineer|engineer",
    ),
    ("data", r"data|analytics|machine learning|statistic|\bbi\b|business intelligence"),
    ("design", r"design|\bux\b|\bui\b|illustrat|creative director"),
    (
        "product",
        r"product (?:manager|owner|assistant|management)|program manager|programme manager|business analyst|\bpm\b",
    ),
    ("marketing", r"marketing|seo|content|social media|brand|communications|\bpr\b|copywrit"),
    ("sales", r"sales|account (?:executive|manager)|business development|customer success|key account"),
    ("finance", r"financ|account(?:ant|ing)|audit|bookkeep|payroll|credit|investment|treasury|controller"),
    (
        "operations",
        r"operations|logistic|supply chain|procurement|project manager|administrat|facilities|quality|warehouse manager|plant manager",
    ),
    ("people", r"\bhr\b|human resources|recruit|talent|people|learning and development"),
    ("healthcare", r"nurs|physio|pharmac|clinical|radiograph|dental|patient|medical|midwi|therapist|healthcare"),
    ("education", r"teach|lecturer|tutor|headteacher|school|education"),
]
LEVEL_PREFIX = [
    ("intern", r"\bintern(?:ship)?\b|placement|work experience"),
    (
        "lead",
        r"\bhead of\b|\bdirector\b|\blead\b|\bmanager\b|\bchief\b|\bprincipal\b|managing a team|team of \d+|leading (?:a )?\w* ?team",
    ),
    ("senior", r"\bsenior\b|\bsr\b|\bstaff\b|\bconsultant\b"),
    (
        "junior",
        r"\bjunior\b|\bjr\b|\bassociate\b|\bgraduate\b|\bentry[- ]level\b|\btrainee\b|newly qualified|recent graduate",
    ),
]


def rule_role(text: str) -> dict[str, str]:
    s = (text or "").lower()
    family = "other"
    for fam, pat in FAMILY_KEYWORDS:
        if re.search(pat, s):
            family = fam
            break
    level = None
    for lev, pat in LEVEL_PREFIX:
        if re.search(pat, s):
            level = lev
            break
    if level is None:
        y = years_in(s)
        level = "mid" if y is None else "junior" if y <= 2 else "mid" if y <= 6 else "senior"
    return {"family": family, "level": level}


def deployed_role(pred: Predictor, text: str, threshold: float) -> dict[str, str]:
    rules = rule_role(text)
    res = pred.read(text)
    return {h: (res[h][0] if res[h][1] >= threshold else rules[h]) for h in ("family", "level")}


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    from ml.evaluate import classification

    systems = {
        "rules": [rule_role(r["text"]) for r in rows],
        "model": [{h: v for h, (v, _c) in pred.read(r["text"]).items()} for r in rows],
        "deployed": [deployed_role(pred, r["text"], threshold) for r in rows],
    }
    result, extra = {}, []
    for name, preds in systems.items():
        fam = classification([r["family"] for r in rows], [p["family"] for p in preds], FAMILIES)
        lev = classification([r["level"] for r in rows], [p["level"] for p in preds], LEVELS)
        mean = (fam["macro_f1"] + lev["macro_f1"]) / 2
        result[name] = {
            **lev,
            "macro_f1": mean,
            "accuracy": (fam["accuracy"] + lev["accuracy"]) / 2,
            "family": fam,
            "level": lev,
        }
        extra.append(
            f"{name:9} family F1 {fam['macro_f1'] * 100:5.1f}% · level F1 {lev['macro_f1'] * 100:5.1f}% (acc {fam['accuracy'] * 100:.0f}% / {lev['accuracy'] * 100:.0f}%)"
        )
    share = sum(max(pred.read(r["text"])[h][1] for h in ("family", "level")) >= threshold for r in rows) / len(rows)
    result["model_share"] = share
    result["extra_lines"] = extra
    return result


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    res = pred.read(row["text"])
    return f"{res['family'][0]}/{res['level'][0]}", min(res["family"][1], res["level"][1])


def baseline(row: dict) -> str:
    r = rule_role(row["text"])
    return f"{r['family']}/{r['level']}"
