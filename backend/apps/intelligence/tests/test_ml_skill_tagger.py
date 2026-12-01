"""M3 skill tagger in job-description parsing; the fact checker stays lexicon-only."""

import pytest

from apps.intelligence import jobmatch, ml_runtime
from apps.intelligence.ai import schemas as S
from apps.intelligence.ai.guardrails import enforce_facts

pytest.importorskip("sklearn")

JD = "Support Analyst\nRequirements:\n- Experience with Zendesk and SQL\n- Strong communication skills"


@pytest.fixture(scope="module")
def m3_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m3", scale=0.3, out=root)
    return root


@pytest.fixture
def ml_on(settings, m3_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m3"
    settings.ML_ARTEFACT_DIR = str(m3_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def zendesk_req(parsed):
    return next(r for r in parsed["requirements"] if "Zendesk" in r["text"] and not r["text"].startswith("Mentions"))


def test_lexicon_only_when_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    parsed = jobmatch.parse_job_description(JD)
    assert zendesk_req(parsed)["skills"] == ["SQL"]
    assert "m3" not in parsed["engine"]


def test_tagger_adds_unknown_tools_with_evidence(ml_on):
    parsed = jobmatch.parse_job_description(JD)
    req = zendesk_req(parsed)
    assert "SQL" in req["skills"] and "Zendesk" in req["skills"]
    assert req["engine"]["skills_by_model"] == ["Zendesk"]
    assert parsed["engine"]["m3"] == "1.0.0"
    assert "Zendesk" in parsed["skills"]["required"]


def test_fact_checker_is_unchanged_by_the_tagger(ml_on):
    out = S.BulletOut(suggestions=[S.Suggestion(text="Resolved tickets in Zendesk using Kubernetes")])
    _sanitised, warnings = enforce_facts(out, "Resolved support tickets")
    flagged = next(w for w in warnings if w["code"] == "unsupported_skills")["skills"]
    assert flagged == ["Kubernetes"]  # lexicon-only: the tagger never adds or removes fact-check flags


def test_below_threshold_keeps_lexicon_skills(ml_on):
    ml_on.ML_THRESHOLDS = {"m3": 1.01}
    parsed = jobmatch.parse_job_description(JD)
    assert zendesk_req(parsed)["skills"] == ["SQL"]
