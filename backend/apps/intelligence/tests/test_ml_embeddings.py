"""M4 skill embeddings in job matching: related evidence may only ever produce 'verify'."""

import pytest

from apps.intelligence import jobmatch, lexicon, ml_runtime
from apps.resumes import content as C

pytest.importorskip("sklearn")

CONTENT = C.normalize_content(
    {
        "personal": {"full_name": "Kim Ray"},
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
                            "bullets": ["Built weekly Tableau dashboards for the sales directors"],
                        }
                    ]
                },
            }
        ],
    }
)
JD = "BI Analyst\nRequirements:\n- Experience building dashboards in Looker"


@pytest.fixture(scope="module")
def m4_dir(tmp_path_factory):
    from ml._django import setup

    setup()
    from ml.train import train_one

    root = tmp_path_factory.mktemp("artefacts")
    train_one("m4", scale=0.3, out=root)
    return root


def looker(settings, enabled: bool, root=None):
    settings.ML_ENABLED = enabled
    settings.ML_MODELS = "m4"
    if root:
        settings.ML_ARTEFACT_DIR = str(root)
    ml_runtime.reset()
    parsed = jobmatch.rule_parse_job_description(JD)
    res = jobmatch.match_resume(CONTENT, parsed)
    req = next(r for r in res["requirements"] if "Looker" in r["skills"])
    return req, res


def test_without_model_looker_is_not_found(settings):
    assert "Tableau" not in lexicon.related("Looker")  # the curated list can't help here
    req, res = looker(settings, False)
    assert req["skill_status"]["Looker"] == "not_found" and "m4" not in res["model_versions"]


def test_model_suggests_related_evidence_but_only_verify(settings, m4_dir):
    req, res = looker(settings, True, m4_dir)
    assert req["skill_status"]["Looker"] == "verify"
    assert req["status"] != "demonstrated"
    assert any("suggested by Infyro's skill model" in n for n in req["notes"])
    assert res["model_versions"].get("m4") == "1.0.0"
    ml_runtime.reset()


def test_neighbours_are_deterministic_and_exclude_self(m4_dir):
    from ml.evaluate import load_predictor

    _m, pred, _meta = load_predictor("m4", m4_dir)
    a, b = pred.neighbours("React", 5), pred.neighbours("React", 5)
    assert a == b and "React" not in [s for s, _ in a]
    assert pred.neighbours("Not A Real Skill") == []
