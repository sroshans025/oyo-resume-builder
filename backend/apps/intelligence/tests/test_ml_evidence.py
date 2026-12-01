"""M10 evidence matcher inside the job-match report: possible evidence for requirements that name no skill."""

import pytest

from apps.intelligence import jobmatch, ml_runtime
from apps.resumes import content as C

pytest.importorskip("sklearn")

JD = """Support Team Lead
Requirements
- Experience supervising a group of support agents and running their reviews
- Handling customer complaints with empathy
- Fluency in French or German
"""


@pytest.fixture(scope="module")
def m10_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m10", scale=1.0, out=root)
    return root


@pytest.fixture
def ml_on(settings, m10_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m10"
    settings.ML_ARTEFACT_DIR = str(m10_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def resume():
    c = C.default_content()
    sec = C.empty_section("experience")
    sec["data"] = {
        "items": [
            {
                "role": "Support Agent",
                "organization": "Acme",
                "start": "2021",
                "end": "",
                "current": True,
                "bullets": [
                    "Supervised a group of six agents and ran their weekly reviews",
                    "Calmly handled escalated complaints and turned unhappy customers into repeat buyers",
                    "Counted stock each Friday",
                ],
            }
        ]
    }
    c["sections"] = [sec]
    return c


def by_text(result, fragment):
    return next(r for r in result["requirements"] if fragment in r["text"])


def test_rules_only_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    result = jobmatch.match_resume(resume(), jobmatch.parse_job_description(JD))
    assert "m10" not in result["model_versions"]
    assert all("evidence model" not in n for r in result["requirements"] for n in r["notes"])


def test_model_finds_possible_evidence_and_never_upgrades_the_status(ml_on):
    result = jobmatch.match_resume(resume(), jobmatch.parse_job_description(JD))
    team = by_text(result, "supervising")
    assert result["model_versions"].get("m10")
    assert team["status"] == "verify" and team["evidence"]
    assert "Supervised a group" in team["evidence"][0]["snippet"]
    assert any("evidence model" in n for n in team["notes"])
    assert by_text(result, "French")["status"] in ("verify", "not_found")  # never "demonstrated"


def test_below_threshold_falls_back_to_the_overlap_rule(ml_on):
    ml_on.ML_THRESHOLDS = {"m10": 1.01}
    result = jobmatch.match_resume(resume(), jobmatch.parse_job_description(JD))
    assert "m10" not in result["model_versions"]
