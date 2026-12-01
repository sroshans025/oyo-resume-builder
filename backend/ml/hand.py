"""Hand-labelled rows as extra TRAINING data.

The rows in ml/data/dev/ are hand-written and labelled by a person (never the test sets). Besides choosing thresholds
they can teach a model what real wording looks like. Whether that helps is checked first with cross-validation
(`python -m ml.crossval <model>`): train on synthetic + some hand rows, score on hand rows the model never saw.

WEIGHT is how many times each hand row is repeated in training (0 = synthetic data only). It is set per model in
ml/config.py (HAND_WEIGHT) after cross-validation, and can be overridden for experiments."""

from __future__ import annotations

import re

from .config import HAND_WEIGHT

OVERRIDE: dict[str, list[dict]] | None = None  # cross-validation: key -> dev-format rows to train on
WEIGHT_OVERRIDE: dict[str, int] = {}

TAGS = {"role": "ROLE", "org": "ORG", "loc": "LOC", "inst": "INST", "deg": "DEG", "field": "FIELD"}


def weight(key: str) -> int:
    return WEIGHT_OVERRIDE.get(key, HAND_WEIGHT.get(key, 0))


def _spans(text: str, gold: dict[str, str]) -> list[list]:
    spans: list[list] = []
    for field, value in gold.items():
        start = text.find(value)
        if start < 0:
            continue
        end = start + len(value)
        if any(s < end and start < e for s, e, _t in spans):
            continue
        spans.append([start, end, TAGS[field]])
    return spans


def to_training_rows(key: str, rows: list[dict]) -> list[dict]:
    """Converts dev-format rows into the row format `train()` expects for this model."""
    out: list[dict] = []
    if key == "m10":
        for r in rows:
            for c in r["candidates"]:
                out.append({"text": r["text"], "bullet": c["text"], "label": "supports" if c["supports"] else "none"})
    elif key == "m9":
        for r in rows:
            out.append(
                {
                    "text": r["text"].replace("¶", " ¶ ").replace("  ", " "),
                    "kind": r["kind"],
                    "spans": None,
                    "gold": r["gold"],
                }
            )
        for row in out:  # spans are located in the rendered text
            row["spans"] = _spans(row["text"], row["gold"])
    elif key == "m7":
        from ml.models.m7_parse_confidence import is_correct
        from ml.models.m9_entities import rule_fields

        for r in rows:
            lines = [p.strip() for p in r["text"].split("¶")]
            fields = rule_fields(r["kind"], lines)
            out.append(
                {
                    "text": r["text"],
                    "kind": r["kind"],
                    "lines": lines,
                    "fields": fields,
                    "label": "correct" if is_correct(r["kind"], fields, r["gold"]) else "wrong",
                }
            )
    else:
        out = [dict(r) for r in rows]
    for row in out:
        row["source"], row["split"] = "hand", "train"
    return out


def hand_training_rows(key: str) -> list[dict]:
    w = weight(key)
    if w <= 0 and OVERRIDE is None:
        return []
    if OVERRIDE is not None:
        rows = OVERRIDE.get(key if key != "m7" else "m9", [])
    else:
        from .data_io import dev_rows

        try:
            rows = dev_rows(key if key != "m7" else "m9")
        except FileNotFoundError:
            return []
    if not rows:
        return []
    base = to_training_rows(key, rows)
    return [dict(r, doc=f"{r.get('doc', 'hand')}#{k}") for k in range(max(1, w)) for r in base]


_ = re  # (kept for clarity when extending conversions)
