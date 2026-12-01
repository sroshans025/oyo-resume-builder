"""Does adding hand-labelled rows to training help? Checked on rows the model never trained on.

    python -m ml.crossval m13                    # 5 folds, hand-row weights 0 (synthetic only), 3, 10
    python -m ml.crossval m6 --w 0 5 15 --folds 4

Each fold trains on synthetic data + the other folds' hand rows (repeated `w` times) and scores the held-out fold
with the model's usual deployed score. w=0 is the synthetic-only baseline on the same folds. Only dev rows are used
— never the test set. Adopt a weight only if it helps clearly here, then set HAND_WEIGHT in ml/config.py."""

from __future__ import annotations

import importlib
import random
import sys
import tempfile
from pathlib import Path

from . import hand
from .config import DEFAULT_THRESHOLDS, MODELS
from .evaluate import GATES, load_predictor, score_rows
from .models import PREDICTORS

GROUP_KEYS = {"m6": "answer", "m2": "doc"}


def _ints(argv: list[str], flag: str, default: list[int]) -> list[int]:
    if flag not in argv:
        return default
    out = []
    for a in argv[argv.index(flag) + 1 :]:
        if a.startswith("--"):
            break
        out.append(int(a))
    return out


def folds_of(key: str, rows: list[dict], k: int) -> list[list[dict]]:
    gkey = GROUP_KEYS.get(key)
    rng = random.Random(1729)
    if gkey:
        groups: dict[str, list[dict]] = {}
        for r in rows:
            groups.setdefault(str(r.get(gkey, r.get("doc"))), []).append(r)
        names = sorted(groups)
        rng.shuffle(names)
        out: list[list[dict]] = [[] for _ in range(min(k, len(names)))]
        for i, n in enumerate(names):
            out[i % len(out)].extend(groups[n])
        return out
    idx = list(range(len(rows)))
    rng.shuffle(idx)
    out = [[] for _ in range(k)]
    for j, i in enumerate(idx):
        out[j % k].append(rows[i])
    return out


def main(argv: list[str]) -> int:
    from ._django import setup

    setup()
    from .data_io import dev_rows
    from .train import train_one

    key = argv[0] if argv else ""
    if key not in GATES:
        print(__doc__)
        return 2
    data_key = "m9" if key == "m7" else key
    rows = dev_rows(data_key)
    k = _ints(argv, "--folds", [5])[0]
    weights = _ints(argv, "--w", [0, 3, 10])
    module = importlib.import_module(PREDICTORS[key])
    metric = GATES[key]["metric"]
    folds = folds_of(key, rows, k)
    print(
        f"{key} {MODELS[key].title}: {len(rows)} hand rows in {len(folds)} folds · metric {metric} · threshold {DEFAULT_THRESHOLDS[key]}"
    )
    print(f"{'w':>4} {'rules':>8} {'model':>8} {'deployed':>9}  (mean over folds)")
    summary = {}
    for w in weights:
        dep, mod, rul, n = 0.0, 0.0, 0.0, 0
        for i, held in enumerate(folds):
            train_hand = [r for j, f in enumerate(folds) if j != i for r in f]
            hand.OVERRIDE = {data_key: train_hand}
            hand.WEIGHT_OVERRIDE = {key: w}
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    train_one(key, 1.0, Path(tmp))
                    _m, pred, meta = load_predictor(key, Path(tmp))
                    res = score_rows(module, pred, meta, held, DEFAULT_THRESHOLDS[key])
                dep += res["deployed"][metric]
                mod += res["model"][metric]
                rul += res["rules"][metric]
                n += 1
            except Exception as exc:  # a tiny fold can lack a class (e.g. AUC): skip it
                print(f"      (fold {i} skipped: {type(exc).__name__})")
        hand.OVERRIDE, hand.WEIGHT_OVERRIDE = None, {}
        if n:
            summary[w] = dep / n
            print(f"{w:4d} {rul / n * 100:7.1f}% {mod / n * 100:7.1f}% {dep / n * 100:8.1f}%", flush=True)
    if summary:
        base = summary.get(0)
        best_w = max(summary, key=lambda w: (round(summary[w], 4), -w))
        gain = (summary[best_w] - base) * 100 if base is not None else 0.0
        print(f"-> best w={best_w} (deployed {summary[best_w] * 100:.1f}%, {gain:+.1f} points vs synthetic only)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
