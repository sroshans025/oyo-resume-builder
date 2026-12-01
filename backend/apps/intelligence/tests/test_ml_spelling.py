"""M8 spelling model: suggestions, health findings, proofreader, and the fallback to the fixed misspelling list."""

import pytest

from apps.intelligence import health, ml_runtime
from apps.intelligence.ai import offline
from apps.resumes import content as C

pytest.importorskip("sklearn")

TEXT = "Colaborated with designers and shiped the new onboarding. Recieved an award for outstanding work."


@pytest.fixture(scope="module")
def m8_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m8", scale=0.4, out=root)
    return root


@pytest.fixture
def ml_on(settings, m8_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m8"
    settings.ML_ARTEFACT_DIR = str(m8_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def resume_with(bullet: str) -> dict:
    c = C.default_content()
    sec = C.empty_section("experience")
    item = {"role": "Analyst", "company": "Acme", "start": "2022", "end": "", "current": True, "bullets": [bullet]}
    sec["data"] = {"items": [item]}
    c["sections"] = [sec]
    return c


def typo_finding(report):
    return next((f for f in report["findings"] if f["code"] == "typos"), None)


def test_rules_catch_only_the_fixed_list_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    f = typo_finding(health.analyse_resume(resume_with(TEXT)))
    assert f and f["engine"] == {"engine": "rules"}
    assert [e for e in f["evidence"] if e.startswith("recieved")] and not [
        e for e in f["evidence"] if "colaborated" in e.lower()
    ]


def test_model_adds_suggestions_beyond_the_fixed_list(ml_on):
    pred = ml_runtime.predictor("m8")
    words = {
        d["word"].lower(): d["suggestion"]
        for d in pred.check("Colaborated with the team and priortised the backlog", 0.5)
    }
    assert words.get("colaborated") == "collaborated" or "colaborated" in words
    report = health.analyse_resume(resume_with(TEXT))
    f = typo_finding(report)
    assert f["engine"]["engine"] == "model" and f["engine"]["model"] == "m8" and f["engine"]["typos_by_model"] >= 1
    assert report["model_versions"].get("m8")
    assert any("recieved" in e.lower() for e in f["evidence"])  # the fixed list still applies


def test_valid_unusual_words_and_names_are_left_alone(ml_on):
    pred = ml_runtime.predictor("m8")
    text = "Worked with Ravi and Priya in Manchester using Kubernetes, Terraform and Okta."
    assert pred.check(text, 0.7) == []


def test_emails_urls_and_identifiers_are_skipped(ml_on):
    pred = ml_runtime.predictor("m8")
    assert pred.check("Contact jordanlee@exmple.com or see github.com/jordanlee/portfoli", 0.5) == []


def test_proofreader_uses_the_model_and_degrades_to_rules(ml_on, settings):
    issues = offline.proofread(TEXT).issues
    spelled = {i.excerpt.lower() for i in issues if i.type == "spelling"}
    assert "recieved" in spelled and ({"colaborated", "shiped"} & spelled)
    settings.ML_THRESHOLDS = {"m8": 1.01}
    ml_runtime.reset()
    spelled = {i.excerpt.lower() for i in offline.proofread(TEXT).issues if i.type == "spelling"}
    assert spelled == {"recieved"}
