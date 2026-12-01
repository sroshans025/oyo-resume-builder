"""M5 — bullet quality scorer: resume bullet -> weak | ok | strong, plus flags
has_result, has_metric, starts_with_verb, vague (0/1).

Augments intelligence.health.check_clarity (weak-opener and measurable-outcome
findings) when enabled and confident. A false "strong" misleads users more than a
missed one, so the evaluation gate caps the false-strong rate."""

from __future__ import annotations

import re
from collections import Counter

from ml.features import ngram_features
from ml.models.linear_text import LinearTextPredictor, fit_linear_text

#: Minimum model confidence to call a bullet "strong" (otherwise "ok"). Chosen on the dev set (python -m ml.tune m5).
STRONG_MIN = 0.7
#: When the model is not confident and the rules would call a bullet "strong" just because it contains a digit, call it
#: "ok" instead (a number alone is not a result). Chosen on the dev set.
RULE_STRONG_DOWNGRADE = True
#: Training settings (chosen on the dev set with python -m ml.improve).
HYPER = {"C": 2.0, "min_df": 3}
VERSION = "1.0.0"
LABELS = ["weak", "ok", "strong"]
FLAGS = ["has_result", "has_metric", "starts_with_verb", "vague"]
DENSE = ["digit", "percent", "money", "from_to", "pronoun", "n_words", "comma_clause", "by_ing"]
BULLET_RE = re.compile(r"^\s*(?:[•●▪◦‣∙·*\-–]|\d{1,2}[.)])\s+")


def features(text: str, ctx: dict | None = None) -> tuple[Counter, dict[str, float]]:
    s = BULLET_RE.sub("", text or "").strip()
    feats = ngram_features(s)
    first = s.split(" ", 1)[0].lower() if s else ""
    feats[f"first:{first}"] += 1
    words = s.split()
    dense = {
        "digit": float(any(c.isdigit() for c in s)),
        "percent": float("%" in s or "percent" in s.lower()),
        "money": float(bool(re.search(r"[£$€₹]\s?\d|\d+\s?(k|m|bn)\b", s, re.I))),
        "from_to": float(bool(re.search(r"\bfrom\b.+\bto\b", s, re.I))),
        "pronoun": float(first in ("i", "my", "we", "our")),
        "n_words": min(len(words), 30) / 30,
        "comma_clause": float("," in s),
        "by_ing": float(bool(re.search(r"\bby \w+ing\b", s, re.I))),
    }
    return feats, dense


class Predictor(LinearTextPredictor):
    @classmethod
    def from_artefact(cls, arrays, meta):
        return cls.from_saved(arrays, meta, feature_fn=features)

    def score(self, bullet: str) -> dict[str, tuple[str, float]]:
        return self.predict_all(bullet)


def train(rows: list[dict], seed: int):
    labels = {"label": [r["label"] for r in rows], **{f: [str(int(r[f])) for r in rows] for f in FLAGS}}
    arrays, meta = fit_linear_text(
        [r["text"] for r in rows],
        labels,
        feature_fn=features,
        dense=DENSE,
        min_df=HYPER["min_df"],
        C=HYPER["C"],
        seed=seed,
    )
    return arrays, {**meta, "version": VERSION, "labels": LABELS, "flags": FLAGS}


# --- Rules baseline (declared before evaluation) ---------------------------------------------
def rule_scores(text: str) -> dict:
    """What health.check_clarity and the offline assistant can say about one bullet:
    weak opener -> weak; else any digit -> strong (the 'measurable outcome' proxy); else ok."""
    from apps.intelligence.ai.offline import FILLER_RE, WEAK_RE, _starts_with_verb

    s = BULLET_RE.sub("", text or "").strip()
    weak = bool(WEAK_RE.match(s))
    digit = any(c.isdigit() for c in s)
    return {
        "label": "weak" if weak else ("strong" if digit else "ok"),
        "has_result": int(digit),
        "has_metric": int(digit),
        "starts_with_verb": int(_starts_with_verb(s) and not weak),
        "vague": int(weak or bool(FILLER_RE.search(s))),
    }


def deployed_scores(pred: Predictor, text: str, threshold: float) -> dict:
    """Each head independently: the model when confident, else the rule answer."""
    rules = rule_scores(text)
    res = pred.score(text)
    out = {"engines": {}}
    for head in ["label", *FLAGS]:
        value, conf = res[head]
        if head == "label" and value == "strong" and conf < STRONG_MIN:
            value = "ok"  # a false "strong" misleads more than a missed one: only call a bullet strong when sure
        if conf >= threshold:
            out[head] = value if head == "label" else int(value)
            out["engines"][head] = "model"
        else:
            out[head] = rules[head]
            if head == "label" and RULE_STRONG_DOWNGRADE and out[head] == "strong":
                out[head] = "ok"
            out["engines"][head] = "rules"
    out["confidence"] = res["label"][1]
    return out


def evaluate(pred: Predictor, rows: list[dict], threshold: float) -> dict:
    from sklearn.metrics import f1_score

    from ml.evaluate import classification

    systems = {
        "rules": [rule_scores(r["text"]) for r in rows],
        "model": [{h: (v if h == "label" else int(v)) for h, (v, _c) in pred.score(r["text"]).items()} for r in rows],
        "deployed": [deployed_scores(pred, r["text"], threshold) for r in rows],
    }
    truth = [r["label"] for r in rows]
    not_strong = [i for i, t in enumerate(truth) if t != "strong"]
    result, extra = {}, []
    for name, preds in systems.items():
        c = classification(truth, [p["label"] for p in preds], LABELS)
        c["false_strong"] = sum(preds[i]["label"] == "strong" for i in not_strong) / max(1, len(not_strong))
        flag_f1 = {f: float(f1_score([r[f] for r in rows], [p[f] for p in preds], zero_division=0)) for f in FLAGS}
        c["flags"] = flag_f1
        result[name] = c
        extra.append(
            f"{name:9} false 'strong' {c['false_strong'] * 100:4.1f}% · flag F1 "
            + " · ".join(f"{f} {v * 100:.0f}%" for f, v in flag_f1.items())
        )
    result["model_share"] = sum(p["engines"]["label"] == "model" for p in systems["deployed"]) / len(rows)
    result["extra_lines"] = extra
    return result


def predict_row(pred: Predictor, row: dict) -> tuple[str, float]:
    return pred.score(row["text"])["label"]


def baseline(row: dict) -> str:
    return rule_scores(row["text"])["label"]
