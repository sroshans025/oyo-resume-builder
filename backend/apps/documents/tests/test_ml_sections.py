"""M1 section classifier wired into upload parsing: model on, off, below threshold, missing."""

import pytest

from apps.documents.parsing import heading_type, rule_heading_type, structure_resume
from apps.intelligence import ml_runtime

pytest.importorskip("sklearn")  # training needs requirements-ml.txt

RESUME = """Jamie Doe
jamie@example.com | London
PROFESSIONAL BACKGROUND
Analyst — Acme Ltd, 2021 – 2024
• Built weekly sales dashboards
TOOLKIT
Python, SQL, Tableau
Education
BSc Economics, University of Leeds, 2021
"""


@pytest.fixture(scope="module")
def m1_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m1", scale=0.3, out=root)
    return root


@pytest.fixture
def ml_on(settings, m1_dir):
    settings.ML_ENABLED = True
    settings.ML_MODELS = "m1"
    settings.ML_ARTEFACT_DIR = str(m1_dir)
    settings.ML_THRESHOLDS = {"m1": 0.6}
    ml_runtime.reset()
    yield settings
    ml_runtime.reset()


def types(content):
    return [s["type"] for s in content["sections"]]


def test_rules_only_when_ml_off(settings):
    settings.ML_ENABLED = False
    ml_runtime.reset()
    content, _conf, warnings = structure_resume(RESUME)
    assert types(content) == ["education"]  # the synonym list doesn't know the informal headings
    assert not any(w["code"] == "parse_engine" for w in warnings)
    ctx = {"pos": 0.5, "prev": "", "next": ""}
    for line in ["Experience", "PROFESSIONAL BACKGROUND", "Python, SQL"]:
        assert heading_type(line, ctx) == rule_heading_type(line) == heading_type(line)


def test_model_recognises_informal_headings_and_reports_engine(ml_on):
    content, _conf, warnings = structure_resume(RESUME)
    assert types(content)[:2] == ["experience", "skills"]
    assert "education" in types(content)
    note = next(w for w in warnings if w["code"] == "parse_engine")
    assert note["severity"] == "info" and "section model" in note["title"]


def test_below_threshold_falls_back_to_rules(ml_on):
    ml_on.ML_THRESHOLDS = {"m1": 1.01}
    content, _conf, warnings = structure_resume(RESUME)
    assert types(content) == ["education"]
    assert not any(w["code"] == "parse_engine" for w in warnings)


def test_missing_artefact_falls_back_to_rules(ml_on, tmp_path):
    ml_on.ML_ARTEFACT_DIR = str(tmp_path / "empty")
    ml_runtime.reset()
    content, _conf, _w = structure_resume(RESUME)
    assert types(content) == ["education"]


def test_training_is_deterministic(m1_dir, tmp_path):
    import json

    from ml.train import train_one

    again = train_one("m1", scale=0.3, out=tmp_path)
    first = json.loads((m1_dir / "section_classifier" / "meta.json").read_text())
    assert again["sha256"] == first["sha256"]


STANDARD_RESUME = """PRIYA SHARMA
Data Analyst
priya.sharma@example.com | +91 98765 43210

SUMMARY
Data analyst with experience in SQL and Power BI dashboards.

EXPERIENCE
Data Analyst Intern | Northwind Retail
Jan 2024 - Jun 2024
• Built Power BI dashboards for weekly sales reporting
• Wrote SQL queries to clean 2 years of order data

EDUCATION
B.Tech Computer Science, Anna University
2020 - 2024

SKILLS
Python, SQL, Power BI, Excel
"""


def test_a_standard_heading_is_never_dropped_by_the_model(ml_on):
    """Regression: with the model on, "SKILLS" (an exact synonym) was read as body text and the section vanished."""
    content, _conf, _warnings = structure_resume(STANDARD_RESUME)
    types = {s["type"] for s in content["sections"]}
    assert {"summary", "experience", "education", "skills"} <= types


def test_decide_label_policy():
    from ml.models.m1_section import decide_label

    assert decide_label("skills", "none", 0.99, 0.8) == "skills"  # model may not remove an exact match
    assert decide_label("summary", "experience", 0.99, 0.8) == "summary"  # nor relabel one
    assert decide_label("none", "projects", 0.9, 0.8) == "projects"  # but may add a heading the rules miss
    assert decide_label("none", "projects", 0.5, 0.8) == "none"  # when it is confident
    # ...and never out of body text: the line after a heading, a comma list, or a sentence
    assert decide_label("none", "skills", 0.99, 0.8, "Python, SQL, Power BI", False) == "none"
    assert decide_label("none", "skills", 0.99, 0.8, "Python", True) == "none"
    assert decide_label("none", "summary", 0.99, 0.8, "Data analyst with SQL experience.", False) == "none"
