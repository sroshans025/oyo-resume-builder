"""Thin, cached, thread-safe access to the in-house models for the apps.

Fail-closed contract: `predictor(key)` returns None — and the caller runs its
existing rule-based code — whenever ML is disabled, the model isn't enabled,
its artefact is missing/corrupt/fails its checksum, its evaluation gate didn't
pass (unless explicitly allowed), or it can't be constructed. Callers then
compare a prediction's confidence with `threshold(key)` before using it.

Only metadata (model key, version, reason) is ever logged — never input text.
No network access happens here: artefacts are local NumPy files.
"""

from __future__ import annotations

import importlib
import logging
import threading
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

_lock = threading.Lock()
_cache: dict[str, object | None] = {}
_versions: dict[str, str] = {}

from ml.config import DEFAULT_THRESHOLDS  # noqa: E402  (single source of truth)


@dataclass(frozen=True)
class Decision:
    """Which engine produced a result. Surfaced in reports so it is visible to users."""

    engine: str  # "model" | "rules"
    model: str | None = None  # e.g. "m1"
    version: str | None = None
    confidence: float | None = None

    def as_dict(self) -> dict:
        d = {"engine": self.engine}
        if self.engine == "model":
            d.update(model=self.model, version=self.version, confidence=round(self.confidence or 0.0, 3))
        return d


RULES = Decision("rules")


def _enabled_keys() -> set[str] | str:
    raw = (getattr(settings, "ML_MODELS", "") or "").strip().lower()
    if raw in ("gated", "all"):
        return raw
    return {k.strip() for k in raw.split(",") if k.strip()}


def is_enabled(key: str) -> bool:
    if not getattr(settings, "ML_ENABLED", False):
        return False
    keys = _enabled_keys()
    return keys in ("gated", "all") or key in keys


def threshold(key: str) -> float:
    return float(getattr(settings, "ML_THRESHOLDS", {}).get(key, DEFAULT_THRESHOLDS.get(key, 0.8)))


def _load(key: str):
    from ml.config import MODELS
    from ml.models import PREDICTORS
    from ml.registry import ArtefactError, load

    spec = MODELS[key]
    root = Path(settings.ML_ARTEFACT_DIR) if getattr(settings, "ML_ARTEFACT_DIR", "") else None
    try:
        arrays, meta = load(spec.name, root)
    except ArtefactError as exc:
        logger.warning("ml: %s unavailable (%s); using rules", key, exc)
        return None
    if _enabled_keys() == "gated" and not (meta.get("gate") or {}).get("passed"):
        logger.info("ml: %s v%s did not pass its evaluation gate; using rules", key, meta.get("version"))
        return None
    try:
        module = importlib.import_module(PREDICTORS[key])
        pred = module.Predictor.from_artefact(arrays, meta)
    except Exception as exc:  # malformed arrays, missing module, shape mismatch …
        logger.warning("ml: %s could not be constructed (%s); using rules", key, type(exc).__name__)
        return None
    _versions[key] = str(meta.get("version", "?"))
    return pred


def predictor(key: str):
    if not is_enabled(key):
        return None
    if key in _cache:
        return _cache[key]
    with _lock:
        if key not in _cache:
            _cache[key] = _load(key)
        return _cache[key]


def decision(key: str, confidence: float) -> Decision:
    return Decision("model", key, _versions.get(key), confidence)


def safe_call(key: str, fn, *args, **kwargs):
    """Runs a predictor method; any runtime error disables nothing but returns None (rules decide)."""
    pred = predictor(key)
    if pred is None:
        return None
    try:
        return fn(pred, *args, **kwargs)
    except Exception as exc:
        logger.warning("ml: %s prediction failed (%s); using rules", key, type(exc).__name__)
        return None


def versions() -> dict[str, str]:
    """Versions of the models actually loaded in this process (for AnalysisReport metadata)."""
    return {k: v for k, v in _versions.items() if _cache.get(k) is not None}


def reset():
    """Clears the cache (tests, or after replacing artefacts)."""
    with _lock:
        _cache.clear()
        _versions.clear()
