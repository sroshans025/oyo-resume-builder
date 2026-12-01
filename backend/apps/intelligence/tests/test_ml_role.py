"""M13 role/level reader: rules fallback, model use, and the level-fit note on the match result."""

import pytest

from apps.intelligence import jobmatch, ml_runtime, rolelevel
from apps.resumes import content as C

pytest.importorskip("sklearn")


@pytest.fixture(scope="module")
def m13_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m13", scale=0.3, out=root)
    return root


@pytest.fixture
def ml_on(settings, m13_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m13"
    settings.ML_ARTEFACT_DIR = str(m13_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def resume(headline, role, summary=""):
    c = C.default_content()
    c["personal"]["headline"] = headline
    sections = [C.empty_section("summary"), C.empty_section("experience")]
    sections[0]["data"] = {"text": summary}
    item = C.empty_item("experience") if hasattr(C, "empty_item") else {}
    item.update({"role": role, "company": "Acme", "bullets": []})
    sections[1]["data"] = {"items": [item]}
    c["sections"] = sections
    return c


JD = "Senior Data Analyst\nRequirements\n- 7+ years of experience in analytics\n- SQL and Python\n"


def test_rules_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    r = rolelevel.read("Senior Backend Engineer with ten years in Go")
    assert r["engine"] == "rules" and r["level"] == "senior" and r["family"] == "software"


def test_model_read_has_expected_shape(ml_on):
    r = rolelevel.read("Junior data analyst writing SQL reports and Tableau dashboards")
    assert r["engine"] in ("model", "mixed", "rules")
    assert r["family"] in ("data", "software", "finance", "operations") and r["level"] in rolelevel.LEVELS


def test_below_threshold_falls_back_to_rules(ml_on):
    ml_on.ML_THRESHOLDS = {"m13": 1.01}
    assert rolelevel.read("Junior accountant handling payables")["engine"] == "rules"


def test_level_fit_is_added_to_match_result(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    jd = jobmatch.parse_job_description(JD)
    content = resume("Junior data analyst", "Junior Data Analyst", "Graduate analyst, first role.")
    result = jobmatch.match_resume(content, jd)
    fit = result["role_fit"]
    assert fit["fit"] in ("far", "stretch", "below", "aligned")
    assert fit["resume"]["level"] == "junior" and fit["job"]["level"] == "senior"
    assert fit["fit"] == "far" and "big step up" in fit["note"]
    assert "m13" not in result["model_versions"]


def test_level_fit_missing_when_resume_is_empty():
    assert rolelevel.level_fit(C.default_content(), {"role_title": "Analyst", "requirements": []}) is None
