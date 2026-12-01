"""JSONL datasets. Row fields: text, label (or model-specific labels), source, split.

source ∈ {synthetic, hand, opted_in}; split ∈ {train, dev, test}.
Rules enforced here:
  * test rows must be source "hand" or "opted_in" — never synthetic;
  * any training row whose normalised text equals a test row is dropped (no leakage).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

from .config import DEV_DIR, TEST_DIR, data_dir

VALID_SOURCES = {"synthetic", "hand", "opted_in"}


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"^[\s•●▪◦‣∙·*\-–\d.)]+", "", text or "")).strip().lower()


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def write_jsonl(path: Path, rows: Iterable[dict]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
            n += 1
    return n


def test_rows(key: str) -> list[dict]:
    rows = read_jsonl(TEST_DIR / f"{key}.jsonl")
    bad = [r for r in rows if r.get("source") not in ("hand", "opted_in") or r.get("split") != "test"]
    if bad:
        raise ValueError(f"{key}: {len(bad)} test row(s) are not hand-written/opted-in test rows")
    return rows


def dev_rows(key: str) -> list[dict]:
    """Hand-written rows for choosing thresholds. Must not overlap the test set (checked)."""
    rows = read_jsonl(DEV_DIR / f"{key}.jsonl")
    bad = [r for r in rows if r.get("source") != "hand" or r.get("split") != "dev"]
    if bad:
        raise ValueError(f"{key}: {len(bad)} dev row(s) are not hand-written dev rows")
    test_texts = {norm(r.get("text", "")) for r in read_jsonl(TEST_DIR / f"{key}.jsonl")}
    clash = [r for r in rows if norm(r.get("text", "")) in test_texts]
    if clash:
        raise ValueError(f"{key}: {len(clash)} dev row(s) also appear in the test set")
    return rows


def train_rows(key: str, synthetic: list[dict] | None = None) -> list[dict]:
    """Synthetic rows (generated or cached) + opted-in/hand train rows, minus anything in the test set."""
    rows = list(synthetic if synthetic is not None else read_jsonl(data_dir() / "synthetic" / f"{key}.jsonl"))
    rows += [r for r in read_jsonl(data_dir() / "train" / f"{key}.jsonl") if r.get("split") == "train"]
    test_texts = {norm(r["text"]) for r in read_jsonl(TEST_DIR / f"{key}.jsonl") if "text" in r}
    from .hand import hand_training_rows

    rows += hand_training_rows(key)
    return [r for r in rows if norm(r.get("text", "")) not in test_texts and r.get("split") == "train"]
