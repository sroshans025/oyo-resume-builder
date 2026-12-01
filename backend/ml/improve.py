"""Try training settings on the DEV set and report how each one scores (never the test set).

    python -m ml.improve m2                       # sweep C (regularisation) and the amount of synthetic data
    python -m ml.improve m2 --C 0.5 1 2 4 8 --scale 1 2

For each setting a model is trained into a temporary folder and scored on ml/data/dev/<model>.jsonl with the model's
current threshold. Pick by the dev metric; then run `python -m ml.evaluate <model>` once for the test result."""

from __future__ import annotations

import importlib
import sys
import tempfile
from pathlib import Path

from .config import DEFAULT_THRESHOLDS, MODELS
from .evaluate import GATES, load_predictor, score_rows
from .models import PREDICTORS


def _floats(argv: list[str], flag: str, default: list[float]) -> list[float]:
    if flag not in argv:
        return default
    out = []
    for a in argv[argv.index(flag) + 1 :]:
        if a.startswith("--"):
            break
        out.append(float(a))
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
    module = importlib.import_module(PREDICTORS[key])
    if not hasattr(module, "HYPER"):
        print(f"{key} has no HYPER settings to sweep")
        return 2
    rows = dev_rows(key)
    metric = GATES[key]["metric"]
    base = dict(module.HYPER)
    cs = _floats(argv, "--C", [base["C"] / 4, base["C"] / 2, base["C"], base["C"] * 2, base["C"] * 4, base["C"] * 8])
    scales = _floats(argv, "--scale", [1.0, 2.0])
    print(
        f"{key} {MODELS[key].title}: {len(rows)} dev rows · metric {metric} · threshold {DEFAULT_THRESHOLDS[key]} · baseline {base}"
    )
    print(f"{'C':>6} {'scale':>6} {'rules':>8} {'model':>8} {'deployed':>9}")
    results = []
    for scale in scales:
        for c in cs:
            module.HYPER["C"] = c
            with tempfile.TemporaryDirectory() as tmp:
                train_one(key, scale, Path(tmp))
                _m, pred, meta = load_predictor(key, Path(tmp))
                res = score_rows(module, pred, meta, rows, DEFAULT_THRESHOLDS[key])
            dep, mod, rul = res["deployed"][metric], res["model"][metric], res["rules"][metric]
            results.append((dep, c, scale))
            print(f"{c:6.2f} {scale:6.1f} {rul * 100:7.1f}% {mod * 100:7.1f}% {dep * 100:8.1f}%", flush=True)
    best = max(results, key=lambda r: (round(r[0], 4), -abs(r[1] - base["C"]), -r[2]))
    print(f"-> best on dev: C={best[1]} scale={best[2]} (deployed {metric} {best[0] * 100:.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
