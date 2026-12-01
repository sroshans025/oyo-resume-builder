"""Evaluate models against the current rule-based code on the hand-written test sets.

    python -m ml.evaluate            # every model with a test set; exit 1 if any gate fails
    python -m ml.evaluate m1 m6      # selected models
    python -m ml.evaluate --smoke    # CI: prove the pipeline runs (gates reported, never fatal)
    python -m ml.evaluate --no-record

Three systems are scored per model:
  rules     – the existing rule-based code (baseline)
  model     – the model's prediction for every row
  deployed  – what users get: the model when confidence >= threshold, else the rules
Gates are applied to the DEPLOYED system and recorded in the artefact's meta.json,
which is what ML_MODELS=gated reads at runtime.
"""

from __future__ import annotations

import importlib
import json
import sys
import time
import tracemalloc
from pathlib import Path

from .config import DEFAULT_THRESHOLDS, MODELS
from .models import PREDICTORS

LATENCY_MS = 20.0
MEMORY_MB = 200.0
GATES = {
    "m1": {"metric": "macro_f1", "margin": 0.03},
    "m2": {"metric": "macro_f1", "margin": 0.03},
    "m3": {"metric": "span_f1", "margin": 0.03},
    "m4": {"metric": "precision_at_5", "margin": 0.0},
    "m5": {"metric": "accuracy", "margin": 0.0, "false_strong_max": 0.05},
    "m6": {"metric": "macro_f1", "margin": 0.03},
    "m7": {"metric": "macro_f1", "margin": 0.05},
    "m8": {"metric": "macro_f1", "margin": 0.03, "min_precision": 0.85},
    "m9": {"metric": "accuracy", "margin": 0.03},
    "m10": {"metric": "accuracy", "margin": 0.03},
    "m11": {"metric": "macro_f1", "margin": 0.03},
    "m12": {"metric": "macro_f1", "margin": 0.03},
    "m13": {"metric": "macro_f1", "margin": 0.03},
}


def classification(y_true: list[str], y_pred: list[str], labels: list[str]) -> dict:
    from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

    present = [lab for lab in labels if lab in set(y_true) | set(y_pred)]
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=present, zero_division=0)
    truth_labels = [lab for lab in present if lab in set(y_true)]
    macro = sum(f[present.index(lab)] for lab in truth_labels) / max(1, len(truth_labels))
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(macro),  # averaged over classes that occur in the test set
        "per_class": {
            lab: {"p": float(p[i]), "r": float(r[i]), "f1": float(f[i]), "n": int(s[i])}
            for i, lab in enumerate(present)
        },
        "labels": present,
        "confusion": confusion_matrix(y_true, y_pred, labels=present).tolist(),
    }


def load_predictor(key: str, root: Path | None = None):
    from . import registry

    module = importlib.import_module(PREDICTORS[key])
    arrays, meta = registry.load(MODELS[key].name, root)
    return module, module.Predictor.from_artefact(arrays, meta), meta


def performance(module, pred, rows: list[dict]) -> dict:
    """Latency per call (mean, p95) and peak memory of load + predict; determinism of outputs."""
    fn = module.predict_row
    times, first = [], []
    for r in rows:
        t0 = time.perf_counter()
        first.append(fn(pred, r))
        times.append((time.perf_counter() - t0) * 1000)
    second = [fn(pred, r) for r in rows]
    times.sort()
    return {
        "latency_ms_mean": sum(times) / len(times),
        "latency_ms_p95": times[int(0.95 * (len(times) - 1))],
        "deterministic": first == second,
    }


def score_rows(module, pred, meta: dict, rows: list[dict], thr: float) -> dict:
    """rules / model / deployed scores for any model on any list of labelled rows (test rows or dev rows)."""
    if hasattr(module, "evaluate"):
        return module.evaluate(pred, rows, thr)
    labels = meta.get("labels") or sorted({r["label"] for r in rows})
    truth = [r["label"] for r in rows]
    rules = [module.baseline(r) for r in rows]
    model = [module.predict_row(pred, r) for r in rows]
    decide = getattr(module, "decide_row", None)  # a model may define its own deployed policy
    if decide:
        deployed = [
            decide(row, rule, lab, conf, thr) for row, (lab, conf), rule in zip(rows, model, rules, strict=True)
        ]
    else:
        deployed = [lab if conf >= thr else rule for (lab, conf), rule in zip(model, rules, strict=True)]
    return {
        "rules": classification(truth, rules, labels),
        "model": classification(truth, [m[0] for m in model], labels),
        "deployed": classification(truth, deployed, labels),
        "model_share": sum(conf >= thr for _l, conf in model) / len(model),
    }


def evaluate_one(key: str, root: Path | None = None) -> dict:
    from . import registry
    from .data_io import test_rows

    rows = test_rows(key)
    if not rows:
        return {"key": key, "status": "no test set"}
    tracemalloc.start()
    try:
        module, pred, meta = load_predictor(key, root)
    except registry.ArtefactError as exc:
        tracemalloc.stop()
        return {"key": key, "status": f"not trained ({exc})"}
    thr = DEFAULT_THRESHOLDS[key]
    result = score_rows(module, pred, meta, rows, thr)
    # Memory: peak of load + a full evaluation pass. Stop tracing BEFORE timing — tracemalloc
    # instruments every allocation and would inflate the latency figures.
    _cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    result["perf"] = performance(module, pred, rows)
    result["perf"]["memory_mb"] = peak / 1e6
    gate = GATES[key]
    metric = gate["metric"]
    base, dep = result["rules"][metric], result["deployed"][metric]
    checks = {
        f"{metric} ≥ rules + {gate['margin']:.2f}": dep >= base + gate["margin"] - 1e-9,
        f"p95 latency < {LATENCY_MS:.0f} ms": result["perf"]["latency_ms_p95"] < LATENCY_MS,
        f"memory < {MEMORY_MB:.0f} MB": result["perf"]["memory_mb"] < MEMORY_MB,
        "deterministic": result["perf"]["deterministic"],
    }
    if "false_strong_max" in gate:
        checks[f"false 'strong' < {gate['false_strong_max']:.0%}"] = (
            result["deployed"]["false_strong"] < gate["false_strong_max"]
        )
    if "min_precision" in gate:
        checks[f"word precision ≥ {gate['min_precision']:.0%}"] = (
            result["deployed"]["precision"] >= gate["min_precision"]
        )
    result.update(
        key=key,
        status="ok",
        version=meta.get("version"),
        sha256=meta.get("sha256"),
        threshold=thr,
        test_rows=len(rows),
        test_sources=sorted({r.get("source") for r in rows}),
        gate={
            "passed": all(checks.values()),
            "checks": checks,
            "metric": metric,
            "rules": base,
            "deployed": dep,
            "model": result["model"][metric],
        },
    )
    return result


def record(key: str, result: dict, root: Path | None = None) -> None:
    from .registry import model_path

    meta_file = model_path(MODELS[key].name, root) / "meta.json"
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    meta["gate"] = {
        **result["gate"],
        "evaluated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "test_rows": result["test_rows"],
        "test_sources": result["test_sources"],
        "threshold": result["threshold"],
        "perf": result["perf"],
    }
    meta_file.write_text(json.dumps(meta, indent=1, sort_keys=True), encoding="utf-8")


def print_report(res: dict) -> None:
    key = res["key"]
    print(f"\n━━ {key.upper()} {MODELS[key].title} ━━")
    if res.get("status") != "ok":
        print(f"   {res['status']}")
        return
    print(
        f"   v{res['version']} · sha256 {res['sha256'][:12]}… · test rows {res['test_rows']} ({', '.join(res['test_sources'])}) · threshold {res['threshold']}"
    )
    metric = res["gate"]["metric"]
    cols = ["rules", "model", "deployed"]
    print(f"   {'':22}" + "".join(f"{c:>12}" for c in cols))
    for m in [metric, "accuracy", "macro_f1"]:
        if all(m in res[c] for c in cols):
            print(f"   {m:22}" + "".join(f"{res[c][m] * 100:11.1f}%" for c in cols))
    if "model_share" in res:
        print(f"   model decided {res['model_share']:.0%} of rows; the rules decided the rest")
    if "per_class" in res["deployed"]:
        print(f"   {'class':16}{'n':>5}" + "".join(f"{c + ' F1':>14}" for c in cols) + f"{'dep P':>8}{'dep R':>8}")
        for lab in res["deployed"]["labels"]:
            pc = {c: res[c]["per_class"].get(lab, {"f1": 0, "n": 0}) for c in cols}
            d = res["deployed"]["per_class"][lab]
            print(
                f"   {lab:16}{d['n']:5}"
                + "".join(f"{pc[c]['f1'] * 100:13.1f}%" for c in cols)
                + f"{d['p'] * 100:7.0f}%{d['r'] * 100:7.0f}%"
            )
        print("   confusion (deployed; rows = truth, cols = predicted):")
        labs = res["deployed"]["labels"]
        print("   " + " " * 14 + "".join(f"{lab[:5]:>6}" for lab in labs))
        for lab, line in zip(labs, res["deployed"]["confusion"], strict=True):
            print(f"   {lab[:14]:14}" + "".join(f"{v:6}" for v in line))
    for extra in res.get("extra_lines", []):
        print("   " + extra)
    p = res["perf"]
    print(
        f"   latency {p['latency_ms_mean']:.2f} ms mean / {p['latency_ms_p95']:.2f} ms p95 · peak memory {p['memory_mb']:.1f} MB · deterministic {p['deterministic']}"
    )
    for name, ok in res["gate"]["checks"].items():
        print(f"   {'PASS' if ok else 'FAIL'}  {name}")
    print(f"   GATE {'PASSED' if res['gate']['passed'] else 'FAILED'}")


BASELINES = {}  # filled lazily for ml.label suggestions


def main(argv: list[str]) -> int:
    from ._django import setup

    setup()
    smoke = "--smoke" in argv
    rec = "--no-record" not in argv
    root = Path(argv[argv.index("--root") + 1]) if "--root" in argv else None
    keys = [a for a in argv if a in GATES] or list(GATES)
    failed, total_mem = [], 0.0
    for key in keys:
        try:
            importlib.import_module(PREDICTORS[key])
        except ModuleNotFoundError:
            print(f"\n━━ {key.upper()} {MODELS[key].title} ━━\n   not implemented yet")
            continue
        res = evaluate_one(key, root)
        print_report(res)
        if res.get("status") == "ok":
            total_mem += res["perf"]["memory_mb"]
            if rec:
                record(key, res, root)
            if not res["gate"]["passed"]:
                failed.append(key)
        elif "not trained" in res.get("status", ""):
            failed.append(key)
    print(f"\nTotal peak memory across evaluated models: {total_mem:.1f} MB (limit {MEMORY_MB:.0f} MB)")
    if total_mem >= MEMORY_MB:
        failed.append("memory")
    print(f"Gates failed: {', '.join(failed)}" if failed else "All evaluated gates passed.")
    return 0 if (smoke or not failed) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
