"""M5 bullet scorer wired into the health check (it has not passed its gate, so 'gated' must skip it)."""

import pytest

from apps.intelligence import health, ml_runtime
from apps.resumes import content as C

pytest.importorskip("sklearn")

CONTENT = C.normalize_content(
    {
        "personal": {"full_name": "Sam Lee", "email": "sam@example.com"},
        "sections": [
            {
                "key": "exp",
                "type": "experience",
                "title": "Experience",
                "data": {
                    "items": [
                        {
                            "role": "Analyst",
                            "organization": "Acme",
                            "start": "Jan 2022",
                            "end": "Dec 2023",
                            "bullets": [
                                "Responsible for weekly reports",
                                "Helped with various tasks",
                                "Cut report time from 9 seconds to 2 by rewriting the SQL",
                                "Built a dashboard for the sales team",
                            ],
                        }
                    ]
                },
            }
        ],
    }
)


@pytest.fixture(scope="module")
def m5_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m5", scale=0.3, out=root)
    return root


@pytest.fixture
def ml_on(settings, m5_dir):
    settings.ML_ENABLED = True
    settings.ML_ARTEFACT_DIR = str(m5_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def finding(report, code):
    return next((f for f in report["findings"] if f["code"] == code), None)


def test_rules_when_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    r = health.analyse_resume(CONTENT)
    assert r["model_versions"] == {} and r["rules_version"] == "health-1.3"
    assert finding(r, "weak_openers")["engine"] == {"engine": "rules"}


def test_gated_mode_skips_a_model_that_has_not_passed(ml_on):
    ml_on.ML_MODELS = "gated"  # freshly trained artefact has no passing gate recorded
    r = health.analyse_resume(CONTENT)
    assert r["model_versions"] == {}
    assert all(f["engine"] == {"engine": "rules"} for f in r["findings"])


def test_explicitly_enabled_model_scores_bullets(ml_on):
    ml_on.ML_MODELS = "m5"
    r = health.analyse_resume(CONTENT)
    assert r["model_versions"] == {"m5": "1.0.0"}
    weak = finding(r, "weak_openers")
    assert weak is not None and "Responsible for weekly reports" in weak["evidence"]
    assert weak["engine"]["engine"] in ("model", "rules")
    assert all(set(f) >= {"code", "severity", "evidence", "engine"} for f in r["findings"])


def test_health_report_records_model_versions(ml_on, client, resume):
    ml_on.ML_MODELS = "m5"
    r = client.post("/api/reports/health/", {"resume_id": resume}, format="json")
    assert r.status_code == 201, r.content
    report = client.get(f"/api/reports/{r.json()['id']}/").json()
    assert report["model_versions"] == {"m5": "1.0.0"} and report["rules_version"] == "health-1.3"
