"""Synthetic data generators (training split only).

python -m ml.synth all            # writes ML_DATA_DIR/synthetic/m1.jsonl, m2, m5, m6
python -m ml.synth m1 --scale 0.1 # smaller set (CI fixtures)
"""

from __future__ import annotations

import sys

GENERATORS = {
    "m1": ("ml.synth.resumes", 1200),
    "m2": ("ml.synth.jobs", 900),
    "m5": ("ml.synth.bullets", 6000),
    "m6": ("ml.synth.star", 6000),
    "m9": ("ml.synth.entries", 12000),
    "m10": ("ml.synth.evidence", 5000),
    "m11": ("ml.synth.rewrites", 6000),
    "m12": ("ml.synth.specificity", 6000),
    "m13": ("ml.synth.roles", 5000),
}


def generate(key: str, scale: float = 1.0) -> list[dict]:
    import importlib

    module, n = GENERATORS[key]
    return importlib.import_module(module).generate(max(20, int(n * scale)))


def main(argv: list[str]) -> int:
    from ml.config import data_dir
    from ml.data_io import write_jsonl

    keys = list(GENERATORS) if not argv or argv[0] == "all" else [argv[0]]
    scale = float(argv[argv.index("--scale") + 1]) if "--scale" in argv else 1.0
    for key in keys:
        rows = generate(key, scale)
        n = write_jsonl(data_dir() / "synthetic" / f"{key}.jsonl", rows)
        print(f"{key}: {n} synthetic rows -> {data_dir() / 'synthetic' / f'{key}.jsonl'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
