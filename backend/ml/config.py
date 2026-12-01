"""Paths, seeds and model catalogue shared by training, evaluation and runtime."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parent
REPO_DATA_DIR = ML_ROOT / "data"  # schemas, tiny fixtures and the hand-written test sets only
TEST_DIR = REPO_DATA_DIR / "test"
DEV_DIR = REPO_DATA_DIR / "dev"  # hand-written rows used ONLY to choose thresholds/policies; never the test set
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
    "m8": ModelSpec("m8", "spelling_checker", "Spelling checker", "word -> typo or valid (+ suggestion)"),
    "m9": ModelSpec(
        "m9", "entity_tagger", "Entry entity tagger", "header tokens -> title/company/location/degree/school"
    ),
    "m10": ModelSpec("m10", "evidence_matcher", "Evidence matcher", "requirement + bullet -> P(bullet supports it)"),
    "m11": ModelSpec("m11", "rewrite_bank", "Rewrite pattern picker", "weak bullet -> rewrite pattern"),
    "m12": ModelSpec("m12", "answer_specificity", "Answer specificity", "answer sentence -> specific / vague / filler"),
    "m13": ModelSpec("m13", "role_level", "Role and level reader", "headline -> role family + seniority"),
}

# Default confidence thresholds (overridable at runtime via ML_THRESHOLD_Mx). Evaluation scores the deployed
# behaviour: the model's answer when its confidence is at or above the threshold, the rules otherwise.
#: How many times each hand-labelled row (ml/data/dev/) is repeated in training. 0 = synthetic data only.
#: Set only after `python -m ml.crossval <model>` shows a clear gain on held-out hand rows.
HAND_WEIGHT: dict[str, int] = {"m2": 3, "m5": 3, "m6": 20, "m9": 10, "m10": 10}  # cross-validated on held-out hand rows

DEFAULT_THRESHOLDS = {
    "m1": 0.8,
    "m2": 0.35,
    "m3": 0.6,
    "m4": 0.55,
    "m5": 0.7,
    "m6": 0.6,
    "m7": 0.5,
    "m8": 0.7,
    "m9": 0.6,
    "m10": 0.5,
    "m11": 0.25,
    "m12": 0.6,
    "m13": 0.6,
}
