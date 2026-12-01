"""Artefact storage: one directory per model holding `arrays.npz` (NumPy only,
loaded with allow_pickle=False) and `meta.json` (version, labels, vocabulary,
SHA-256 of the arrays, evaluation results). Loading verifies the checksum, so
a truncated, corrupted or tampered file is rejected and the caller falls back
to the rule-based code."""

from __future__ import annotations

import hashlib
import io
import json
import time
from pathlib import Path

import numpy as np

from .config import MODELS, artefact_dir

FORMAT_VERSION = 1


class ArtefactError(Exception):
    """The artefact is missing, unreadable or fails verification."""


def model_path(name: str, root: Path | None = None) -> Path:
    return (root or artefact_dir()) / name


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def save(name: str, arrays: dict[str, np.ndarray], meta: dict, root: Path | None = None) -> dict:
    """Writes arrays deterministically and records their checksum in meta.json."""
    folder = model_path(name, root)
    folder.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    # np.savez is deterministic for identical inputs (fixed key order, no timestamps in members).
    np.savez(buf, **{k: np.ascontiguousarray(arrays[k]) for k in sorted(arrays)})
    blob = buf.getvalue()
    (folder / "arrays.npz").write_bytes(blob)
    full = {
        "format": FORMAT_VERSION,
        "name": name,
        "sha256": _sha256(blob),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        **meta,
    }
    (folder / "meta.json").write_text(json.dumps(full, indent=1, sort_keys=True), encoding="utf-8")
    return full


def load(name: str, root: Path | None = None) -> tuple[dict[str, np.ndarray], dict]:
    folder = model_path(name, root)
    meta_file, arr_file = folder / "meta.json", folder / "arrays.npz"
    if not meta_file.exists() or not arr_file.exists():
        raise ArtefactError(f"artefact '{name}' not found")
    try:
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        blob = arr_file.read_bytes()
    except (OSError, ValueError) as exc:
        raise ArtefactError(f"artefact '{name}' unreadable: {type(exc).__name__}") from None
    if meta.get("format") != FORMAT_VERSION:
        raise ArtefactError(f"artefact '{name}' has unsupported format {meta.get('format')!r}")
    if _sha256(blob) != meta.get("sha256"):
        raise ArtefactError(f"artefact '{name}' failed checksum verification")
    try:
        with np.load(io.BytesIO(blob), allow_pickle=False) as npz:
            arrays = {k: npz[k] for k in npz.files}
    except (OSError, ValueError) as exc:
        raise ArtefactError(f"artefact '{name}' arrays unreadable: {type(exc).__name__}") from None
    return arrays, meta


def describe(root: Path | None = None) -> list[dict]:
    """Summary of every known model and whether an artefact exists (for evaluate/CLI)."""
    out = []
    for key, spec in MODELS.items():
        try:
            _arrays, meta = load(spec.name, root)
            out.append(
                {
                    "key": key,
                    "name": spec.name,
                    "version": meta.get("version"),
                    "status": "ok",
                    "gate": meta.get("gate"),
                }
            )
        except ArtefactError as exc:
            out.append({"key": key, "name": spec.name, "version": None, "status": str(exc), "gate": None})
    return out
