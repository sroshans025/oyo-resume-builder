"""Choose a confidence threshold (or policy) on the hand-written DEV set — never on the test set.

    python -m ml.tune m11            # deployed score on the dev set at a grid of thresholds
    python -m ml.tune m5             # false-"strong" policy grid

The rule for picking a value is fixed in advance and printed with the table: the threshold with the best deployed
metric on the dev set; ties go to the higher (more conservative) threshold. Copy the chosen value into
ml/config.py (DEFAULT_THRESHOLDS), then run `python -m ml.evaluate` once for the test-set result."""

from __future__ import annotations

import sys

from .config import DEFAULT_THRESHOLDS, MODELS
from .evaluate import GATES, load_predictor, score_rows

GRID = [round(0.25 + 0.05 * i, 2) for i in range(15)]  # 0.25 .. 0.95


def main(argv: list[str]) -> int:
    from ._django import setup

    setup()
    from .data_io import dev_rows

    key = argv[0] if argv else ""
    if key not in GATES:
        print(__doc__)
        return 2
    rows = dev_rows(key)
    module, pred, meta = load_predictor(key)
    metric = GATES[key]["metric"]
    print(
        f"{key} {MODELS[key].title}: {len(rows)} dev rows · metric {metric} · current threshold {DEFAULT_THRESHOLDS[key]}"
    )
    best = None
    if key == "m5":
        from ml.models import m5_bullet

        print(f"{'STRONG_MIN':>11} {'rule-strong->ok':>16} {'accuracy':>9} {'false strong':>13}")
        for down in (False, True):
            for s in (0.0, 0.7, 0.9):
                m5_bullet.STRONG_MIN, m5_bullet.RULE_STRONG_DOWNGRADE = s, down
                res = score_rows(module, pred, meta, rows, DEFAULT_THRESHOLDS[key])["deployed"]
                print(f"{s:11.2f} {str(down):>16} {res['accuracy'] * 100:8.1f}% {res['false_strong'] * 100:12.1f}%")
        return 0
    print(f"{'threshold':>9} {'rules':>8} {'deployed':>9} {'model share':>12}")
    for thr in GRID:
        res = score_rows(module, pred, meta, rows, thr)
        dep, base = res["deployed"][metric], res["rules"][metric]
        print(f"{thr:9.2f} {base * 100:7.1f}% {dep * 100:8.1f}% {res.get('model_share', 1) * 100:11.0f}%")
        if best is None or dep >= best[1]:
            best = (thr, dep)
    print(f"-> best on dev: threshold {best[0]} (deployed {metric} {best[1] * 100:.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
