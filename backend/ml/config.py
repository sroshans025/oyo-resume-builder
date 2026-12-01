"""Paths, seeds and model catalogue shared by training, evaluation and runtime."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parent
REPO_DATA_DIR = ML_ROOT / "data"  # schemas, tiny fixtures and the hand-written test sets only
TEST_DIR = REPO_DATA_DIR / "test"
FIXTURE_DIR = REPO_DATA_DIR / "fixtures"

SEED = 1729


def artefact_dir() -> Path:
    return Path(os.getenv("ML_ARTEFACT_DIR", str(ML_ROOT / "artefacts"))).resolve()


def data_dir() -> Path:
    """Training data (synthetic + opted-in real) lives OUTSIDE the repository."""
    default = Path.home() / ".infyro-ml" / "data"
    return Path(os.getenv("ML_DATA_DIR", str(default))).resolve()


@dataclass(frozen=True)
class ModelSpec:
    key: str  # m1..m7
    name: str  # artefact directory name
    title: str
    task: str


MODELS = {
    "m1": ModelSpec("m1", "section_classifier", "Section classifier", "resume line -> section type or none"),
    "m2": ModelSpec("m2", "requirement_classifier", "Requirement classifier", "JD line -> kind + category"),
    "m3": ModelSpec("m3", "skill_tagger", "Skill tagger", "tokens -> BIO skill spans"),
    "m4": ModelSpec("m4", "skill_embeddings", "Skill embeddings", "skill -> vector (PPMI + SVD)"),
    "m5": ModelSpec("m5", "bullet_scorer", "Bullet quality scorer", "bullet -> weak/ok/strong + flags"),
    "m6": ModelSpec("m6", "star_detector", "STAR detector", "sentence -> situation/task/action/result/none"),
    "m7": ModelSpec("m7", "parse_confidence", "Parse-confidence model", "parser features -> P(correct)"),
}

# Default confidence thresholds (overridable at runtime via ML_THRESHOLD_Mx). Evaluation scores the deployed
# behaviour: the model's answer when its confidence is at or above the threshold, the rules otherwise.
DEFAULT_THRESHOLDS = {"m1": 0.8, "m2": 0.75, "m3": 0.6, "m4": 0.55, "m5": 0.7, "m6": 0.6, "m7": 0.5}
