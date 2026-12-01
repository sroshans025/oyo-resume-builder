"""M2 requirement classifier wired into job-description parsing and job matching."""

import pytest

from apps.intelligence import jobmatch, ml_runtime

pytest.importorskip("sklearn")

JD = """Backend Engineer
# What you'll need
- Have 3+ years building APIs with Python
- Know PostgreSQL well
- Communicate clearly in writing
# Even better if
- Have used Kubernetes
# Day to day
- Build services in Django
- Review pull requests
Experience with Terraform.
""".replace("# ", "")


@pytest.fixture(scope="module")
def m2_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m2", scale=0.3, out=root)
    return root


@pytest.fixture
def ml_on(settings, m2_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m2"
    settings.ML_ARTEFACT_DIR = str(m2_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def test_ml_off_is_exactly_the_rules(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    parsed = jobmatch.parse_job_description(JD)
    assert parsed.pop("engine") == {"m2": None}
    assert parsed == jobmatch.rule_parse_job_description(JD)


def test_model_reads_unusual_headings_and_records_engine(ml_on):
    parsed = jobmatch.parse_job_description(JD)
    assert parsed["engine"]["m2"] == "1.1.0"
    by_text = {r["text"]: r for r in parsed["requirements"]}
    k8s = next(r for t, r in by_text.items() if "Kubernetes" in t)
    assert k8s["kind"] == "preferred"
    assert any("Python" in t and r["kind"] == "required" for t, r in by_text.items())
    assert any("Django" in line for line in parsed["responsibilities"])
    assert all("engine" in r for r in parsed["requirements"])
    # The line with no heading and no cue must not be promoted to "required".
    tf = next(r for t, r in by_text.items() if "Terraform" in t)
    assert tf["kind"] in ("unspecified", "preferred")


def test_match_report_records_model_versions(ml_on, client, resume):
    jd = client.post("/api/job-descriptions/", {"title": "Backend", "text": JD}, format="json")
    assert jd.status_code == 201, jd.content
    r = client.post("/api/reports/match/", {"resume_id": resume, "job_description_id": jd.json()["id"]}, format="json")
    assert r.status_code == 201, r.content
    report = client.get(f"/api/reports/{r.json()['id']}/").json()
    assert report["model_versions"] == {"m2": "1.1.0"} and report["rules_version"] == "match-1.2"


def test_missing_artefact_uses_rules(ml_on, tmp_path):
    ml_on.ML_ARTEFACT_DIR = str(tmp_path / "none")
    ml_runtime.reset()
    parsed = jobmatch.parse_job_description(JD)
    assert parsed["engine"] == {"m2": None}
