"""Train in-house models from scratch.

    python -m ml.train m1            # one model
    python -m ml.train all           # every buildable model
    python -m ml.train m1 --scale 0.05 --out /tmp/artefacts   # tiny (CI fixtures)

Training data = synthetic rows (regenerated deterministically from fixed seeds)
+ hand-labelled/opted-in train rows in ML_DATA_DIR, minus anything that also
appears in a test set. Artefacts go to ML_ARTEFACT_DIR (default ml/artefacts).
"""

from __future__ import annotations

import importlib
import sys
import time
from collections import Counter
from pathlib import Path

from .config import MODELS, SEED
from .models import PREDICTORS

BUILDABLE = ["m1", "m2", "m3", "m4", "m5", "m6"]  # m7 waits for real correction data (docs/ML.md)


def train_one(key: str, scale: float = 1.0, out: Path | None = None) -> dict:
    from . import registry
    from .data_io import train_rows
    from .synth import GENERATORS, generate

    module = importlib.import_module(PREDICTORS[key])
    started = time.perf_counter()
    if hasattr(module, "training_rows"):
        rows = module.training_rows(scale)
    else:
        rows = train_rows(key, generate(key, scale) if key in GENERATORS else None)
    if not rows:
        raise SystemExit(f"{key}: no training rows")
    arrays, meta = module.train(rows, SEED)
    meta.update(
        seed=SEED,
        scale=scale,
        train_rows=len(rows),
        train_sources=dict(Counter(r.get("source", "?") for r in rows)),
        train_seconds=round(time.perf_counter() - started, 1),
    )
    saved = registry.save(MODELS[key].name, arrays, meta, out)
    print(
        f"{key} {MODELS[key].title} v{meta['version']}: {len(rows)} rows {meta['train_sources']} -> sha256 {saved['sha256'][:12]}… ({meta['train_seconds']}s)"
    )
    return saved


def main(argv: list[str]) -> int:
    from ._django import setup

    setup()
    if not argv:
        print(__doc__)
        return 2
    keys = BUILDABLE if argv[0] == "all" else [argv[0]]
    scale = float(argv[argv.index("--scale") + 1]) if "--scale" in argv else 1.0
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else None
    for key in keys:
        if key not in BUILDABLE:
            print(f"{key}: not buildable yet (see docs/ML.md)")
            continue
        try:
            importlib.import_module(PREDICTORS[key])
        except ModuleNotFoundError:
            print(f"{key}: not implemented yet — skipped")
            continue
        train_one(key, scale, out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
