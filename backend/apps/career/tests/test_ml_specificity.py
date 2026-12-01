"""M12 answer-specificity model wired into the interview rubric's Clarity criterion."""

import pytest

from apps.career.rubric import score_answer
from apps.intelligence import ml_runtime

pytest.importorskip("sklearn")

Q = "Tell me about a time you improved a process."
VAGUE = (
    "I am a hard worker and a quick learner. It went really well in the end. "
    "I always try to give one hundred percent. We worked together as a team to get it done. "
    "Everyone was happy with the outcome."
)
SPECIFIC = (
    "I rebuilt the rota in a shared spreadsheet so each of the twelve nurses had two fixed weekends off. "
    "I tested it with the ward sister for two weeks. Swap requests dropped from nine a month to two."
)


@pytest.fixture(scope="module")
def m12_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m12", scale=0.4, out=root)
    return root


@pytest.fixture
def ml_on(settings, m12_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m12"
    settings.ML_ARTEFACT_DIR = str(m12_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def clarity(r):
    return next(c for c in r["criteria"] if c["key"] == "clarity")


def test_rules_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    r = score_answer(Q, VAGUE)
    assert "also" not in r["engine"] and "vague" not in clarity(r)["note"]


def test_model_flags_vague_answer_and_keeps_rubric_shape(ml_on, settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    rules = score_answer(Q, VAGUE)
    settings.ML_ENABLED = True
    ml_runtime.reset()
    model = score_answer(Q, VAGUE)
    assert [c["key"] for c in model["criteria"]] == [c["key"] for c in rules["criteria"]] and model["max"] == 25
    assert model["engine"]["also"]["m12"] and "read as vague" in clarity(model)["note"]
    assert clarity(model)["score"] <= clarity(rules)["score"]
    assert any("concrete example" in f for f in model["follow_ups"])


def vague_count(r):
    import re

    m = re.search(r"(\d+) sentence\(s\) read as vague", clarity(r)["note"])
    return int(m.group(1)) if m else 0


def test_specific_answer_is_flagged_less_than_vague_answer(ml_on):
    specific, vague = score_answer(Q, SPECIFIC), score_answer(Q, VAGUE)
    assert vague_count(specific) <= 1 < vague_count(vague)
    assert clarity(specific)["score"] >= clarity(vague)["score"]


def test_below_threshold_uses_rules(ml_on):
    ml_on.ML_THRESHOLDS = {"m12": 1.01}
    r = score_answer(Q, VAGUE)
    assert "also" not in r["engine"]
