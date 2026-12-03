"""Interview question bank and the built-in sample job descriptions."""

import pytest

from apps.intelligence.ai import offline
from apps.intelligence.sample_jobs import SAMPLE_JOBS


def test_family_detection_and_mix():
    qs = offline.interview_questions("Registered Nurse", [], ["Care for ward patients."], [], 8).questions
    assert len(qs) == 8
    assert any("patient" in q.text.lower() for q in qs)
    assert {q.category for q in qs} == {"technical", "role", "behavioral"}
    assert all(q.why for q in qs)


@pytest.mark.parametrize("count", [5, 8, 10, 12])
def test_counts_are_met_without_duplicates(count):
    qs = offline.interview_questions(
        "Data Analyst", ["SQL", "Excel"], ["Build dashboards."], ["Sales tool"], count
    ).questions
    assert len(qs) == count
    assert len({q.text for q in qs}) == count


def test_more_questions_do_not_repeat_earlier_ones():
    first = offline.interview_questions("Backend Engineer", ["Python"], [], [], 8).questions
    more = offline.interview_questions(
        "Backend Engineer", ["Python"], [], [], 5, exclude={q.text for q in first}
    ).questions
    assert not {q.text for q in first} & {q.text for q in more}


def test_seniority_changes_questions():
    senior = {q.text for q in offline.interview_questions("Engineering Manager", [], [], [], 12).questions}
    assert any("team" in t.lower() and "feedback" in t.lower() for t in senior)


def test_sample_jobs_are_unique_and_parse(client):
    assert len({j["slug"] for j in SAMPLE_JOBS}) == len(SAMPLE_JOBS) >= 12
    listed = client.get("/api/job-descriptions/samples/").json()
    assert len(listed) == len(SAMPLE_JOBS)
    for j in SAMPLE_JOBS:
        r = client.post("/api/job-descriptions/add-sample/", {"slug": j["slug"]}, format="json")
        assert r.status_code == 201, j["slug"]
        assert r.json()["parsed"]["requirements"], j["slug"]
        assert r.json()["parsed"]["responsibilities"], j["slug"]


def test_add_sample_is_idempotent_and_rejects_unknown(client):
    a = client.post("/api/job-descriptions/add-sample/", {"slug": SAMPLE_JOBS[0]["slug"]}, format="json").json()
    b = client.post("/api/job-descriptions/add-sample/", {"slug": SAMPLE_JOBS[0]["slug"]}, format="json").json()
    assert a["id"] == b["id"]
    assert client.post("/api/job-descriptions/add-sample/", {"slug": "nope"}, format="json").status_code == 404
