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
    assert not edu["institution"].rstrip().endswith("| London")  # no duplicated location in the name
    assert "parse_engine_entries" in codes(warnings)
    assert exp["start"] and exp["current"]  # dates are still parsed by the rules


def test_below_threshold_keeps_rule_values(ml_on):
    ml_on.ML_THRESHOLDS = {"m9": 1.01}
    content, _conf, warnings = structure_resume(RESUME)
    assert entries(content)["experience"]["role"] == "Brightside Media"
    assert "parse_engine_entries" not in codes(warnings)


# --- M7: entry-level parse confidence ---------------------------------------------------------------
M7_RESUME = """Jordan Lee
jordan@example.com | Leeds
EXPERIENCE
Brightside Media — Marketing Executive    Mar 2021 – Present
• Ran paid search and email campaigns
Marketing Executive | Orbital Payments    2019 – 2021
• Wrote the monthly newsletter
"""


@pytest.fixture(scope="module")
def m7_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m7", scale=0.5, out=root)
    return root


@pytest.fixture
def m7_on(settings, m7_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m7"
    settings.ML_ARTEFACT_DIR = str(m7_dir)
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def without_ids(obj):
    """Drops the random section/item keys so two parses of the same text can be compared."""
    if isinstance(obj, dict):
        return {k: without_ids(v) for k, v in obj.items() if k not in ("key", "id")}
    if isinstance(obj, list):
        return [without_ids(v) for v in obj]
    return obj


def test_m7_flags_the_doubtful_entry_and_never_changes_values(m7_on, settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    plain, _c, plain_warnings = structure_resume(M7_RESUME)
    settings.ML_ENABLED = True
    ml_runtime.reset()
    content, _c, warnings = structure_resume(M7_RESUME)
    assert without_ids(content) == without_ids(plain)  # the review note changes nothing about the parsed values
    assert "entry_review" not in codes(plain_warnings)
    note = next(w for w in warnings if w["code"] == "entry_review")
    assert "Brightside Media" in note["detail"] and "Orbital Payments" not in note["detail"]


def test_m7_below_threshold_adds_no_note(m7_on):
    m7_on.ML_THRESHOLDS = {"m7": 0.0}
    _content, _c, warnings = structure_resume(M7_RESUME)
    assert "entry_review" not in codes(warnings)
