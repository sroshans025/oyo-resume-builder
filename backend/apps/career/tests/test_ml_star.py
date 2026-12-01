"""M6 STAR detector wired into the interview rubric."""

import pytest

from apps.career.rubric import score_answer
from apps.intelligence import ml_runtime

pytest.importorskip("sklearn")

Q = "Tell me about a time you improved a process."
ANSWER = (
    "Our month-end close took eight working days. "
    "The finance director wanted it under five. "
    "I mapped every step with the team and removed three manual reconciliations. "
    "The next close took four and a half days."
)


@pytest.fixture(scope="module")
def m6_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m6", scale=0.3, out=root)
    return root


@pytest.fixture
def ml_on(settings, m6_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m6"
    settings.ML_ARTEFACT_DIR = str(m6_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def shape(r):
    return [c["key"] for c in r["criteria"]], r["max"], sorted(r["star_detected"])


def test_rules_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    r = score_answer(Q, ANSWER)
    assert r["engine"] == {"engine": "rules"}
    # The regexes find no situation, task or result cue words in this answer.
    assert r["star_detected"] == {"situation": False, "task": False, "action": True, "result": False}


def test_model_labels_sentences_and_keeps_rubric_shape(ml_on, settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    rules = score_answer(Q, ANSWER)
    settings.ML_ENABLED = True
    ml_runtime.reset()
    model = score_answer(Q, ANSWER)
    assert shape(model) == shape(rules)
    assert model["engine"]["engine"] == "model" and model["engine"]["model"] == "m6"
    assert [s["text"][:10] for s in model["engine"]["sentences"]] == [s[:10] for s in ANSWER.split(". ")]
    assert sum(model["star_detected"].values()) >= sum(rules["star_detected"].values())
    assert 5 <= model["total"] <= 25


def test_below_threshold_uses_rules_per_sentence(ml_on):
    ml_on.ML_THRESHOLDS = {"m6": 1.01}
    r = score_answer(Q, ANSWER)
    assert r["engine"]["engine"] == "rules"
    assert all(s["engine"] == "rules" for s in r["engine"]["sentences"])


def test_missing_artefact_falls_back(ml_on, tmp_path):
    ml_on.ML_ARTEFACT_DIR = str(tmp_path / "none")
    ml_runtime.reset()
    assert score_answer(Q, ANSWER)["engine"] == {"engine": "rules"}
