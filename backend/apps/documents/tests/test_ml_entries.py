"""M9 entry tagger wired into upload parsing: company-first layouts, new location/field values, fallbacks."""

import pytest

from apps.documents.parsing import structure_resume
from apps.intelligence import ml_runtime

pytest.importorskip("sklearn")

RESUME = """Jordan Lee
jordan@example.com | Leeds
EXPERIENCE
Brightside Media — Marketing Executive, Manchester    Mar 2021 – Present
• Ran paid search and email campaigns
EDUCATION
MSc Data Science | Imperial College London | London    2019 – 2020
"""


@pytest.fixture(scope="module")
def m9_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m9", scale=0.5, out=root)
    return root


@pytest.fixture
def ml_on(settings, m9_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m9"
    settings.ML_ARTEFACT_DIR = str(m9_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def entries(content):
    out = {}
    for s in content["sections"]:
        if s["type"] in ("experience", "education") and s["data"].get("items"):
            out[s["type"]] = s["data"]["items"][0]
    return out


def codes(warnings):
    return {w["code"] for w in warnings}


def test_rules_split_on_the_first_separator_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    content, _conf, warnings = structure_resume(RESUME)
    exp = entries(content)["experience"]
    assert exp["role"] == "Brightside Media"  # company-first order fools the fixed split
    assert exp["location"] == "" and "parse_engine_entries" not in codes(warnings)
    assert entries(content)["education"]["field"] == ""


def test_model_fixes_company_first_order_and_fills_location_and_field(ml_on):
    content, _conf, warnings = structure_resume(RESUME)
    exp, edu = entries(content)["experience"], entries(content)["education"]
    assert "Marketing Executive" in exp["role"] and "Brightside" in exp["organization"]
    assert exp["location"] == "Manchester"
    assert edu["field"] == "Data Science" and "Imperial" in edu["institution"] and edu["location"] == "London"
    assert "parse_engine_entries" in codes(warnings)
    assert exp["start"] and exp["current"]  # dates are still parsed by the rules


def test_below_threshold_keeps_rule_values(ml_on):
    ml_on.ML_THRESHOLDS = {"m9": 1.01}
    content, _conf, warnings = structure_resume(RESUME)
    assert entries(content)["experience"]["role"] == "Brightside Media"
    assert "parse_engine_entries" not in codes(warnings)
