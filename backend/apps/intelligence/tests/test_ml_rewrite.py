"""M11 rewrite-pattern picker: which verb family the writing assistant tries first."""

import pytest

from apps.intelligence import ml_runtime
from apps.intelligence.ai import offline

pytest.importorskip("sklearn")

DUTY = "Responsible for answering customer emails and calls"


@pytest.fixture(scope="module")
def m11_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m11", scale=0.5, out=root)
    return root


@pytest.fixture
def ml_on(settings, m11_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m11"
    settings.ML_ARTEFACT_DIR = str(m11_dir)
    settings.ML_THRESHOLDS = {"m11": 0.3}
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def first_verb(text):
    out = offline.bullet(text, "professional")
    return out.suggestions[0].text.split()[0] if out.suggestions else ""


def test_keyword_hints_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    assert offline._ranked_topics(DUTY)[0] == "communicate"  # "customer" is a communicate keyword
    assert first_verb(DUTY) == "Presented"


def test_model_reads_the_whole_phrase(ml_on):
    assert offline._ranked_topics(DUTY)[0] == "support"
    assert first_verb(DUTY) == "Supported"


def test_drafts_keep_the_users_words_and_the_placeholder(ml_on):
    out = offline.bullet(DUTY, "professional")
    assert out.suggestions and all("customer emails and calls" in s.text for s in out.suggestions)
    assert all("[describe the measurable result]" in s.text for s in out.suggestions)


def test_below_threshold_uses_keyword_hints(ml_on):
    ml_on.ML_THRESHOLDS = {"m11": 1.01}
    assert offline._ranked_topics(DUTY)[0] == "communicate"
