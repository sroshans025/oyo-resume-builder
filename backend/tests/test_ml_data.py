"""Model-improvement consent, opted-in data export, de-identification and synthetic data rules."""

import io
import json
import zipfile

import pytest
from django.core.management import call_command

from apps.core.models import AuditEvent
from apps.intelligence import ml_data
from ml import data_io
from ml.synth import GENERATORS, generate
from tests.conftest import PASSWORD

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("ML_DATA_DIR", str(tmp_path / "mldata"))
    return tmp_path / "mldata"


def test_consent_defaults_off_and_is_timestamped_and_audited(client, user):
    p = client.get("/api/auth/profile/").json()
    assert p["ml_training_consent"] is False and p["ml_training_consent_at"] is None
    p = client.patch("/api/auth/profile/", {"ml_training_consent": True}, format="json").json()
    assert p["ml_training_consent"] is True and p["ml_training_consent_at"]
    assert AuditEvent.objects.filter(action="privacy.ml_training_consent_changed").exists()
    # The timestamp can't be forged.
    p = client.patch("/api/auth/profile/", {"ml_training_consent_at": "2000-01-01T00:00:00Z"}, format="json").json()
    assert not p["ml_training_consent_at"].startswith("2000")


def test_export_only_includes_consenting_users_and_is_deidentified(client, user, other_user, resume, data_dir):
    call_command("export_training_data", stdout=io.StringIO())
    assert not (data_dir / "contributed").exists() or not list((data_dir / "contributed").glob("*.jsonl"))
    client.patch("/api/auth/profile/", {"ml_training_consent": True}, format="json")
    out = io.StringIO()
    call_command("export_training_data", stdout=out)
    assert "for 1 consenting user" in out.getvalue()
    files = list((data_dir / "contributed").glob("*.jsonl"))
    assert [f.name for f in files] == [f"{ml_data.pseudonym(user)}.jsonl"]  # keyed pseudonym, not the user id
    blob = files[0].read_text(encoding="utf-8")
    assert "Ana Pereira" not in blob and "ana@example.com" not in blob and "github.com/ana-example" not in blob
    rows = [json.loads(line) for line in blob.splitlines()]
    assert all(r["source"] == "opted_in" and r["split"] == "train" for r in rows)
    assert any(r.get("section_type") == "experience" for r in rows)


def test_withdrawing_consent_and_deleting_account_remove_contributions(client, user, resume, data_dir):
    client.patch("/api/auth/profile/", {"ml_training_consent": True}, format="json")
    ml_data.export_user(user)
    assert ml_data.contributed_records(user) > 0
    client.patch("/api/auth/profile/", {"ml_training_consent": False}, format="json")
    assert ml_data.contributed_records(user) == 0
    client.patch("/api/auth/profile/", {"ml_training_consent": True}, format="json")
    ml_data.export_user(user)
    path = ml_data._path(user)
    assert path.exists()
    r = client.post("/api/privacy/delete-account/", {"password": PASSWORD, "confirm": "DELETE"}, format="json")
    assert r.status_code in (200, 204), r.content
    assert not path.exists()


def test_data_export_reports_training_status(client, user, resume):
    client.patch("/api/auth/profile/", {"ml_training_consent": True}, format="json")
    ml_data.export_user(user)
    r = client.post("/api/privacy/export/")
    assert r.status_code in (200, 201), r.content
    link = r.json()["url"]
    blob = client.get(link).content
    data = json.loads(zipfile.ZipFile(io.BytesIO(blob)).read("infyro-data.json"))
    assert data["model_training"]["consent"] is True and data["model_training"]["contributed_records"] > 0


def test_scrub_any_keeps_structure():
    data = {"items": [{"link": 'https://x.dev/a"b', "bullets": ["Email me at a@b.co"]}], "n": 3}
    out = ml_data.scrub_any(data)
    assert (
        out["n"] == 3 and out["items"][0]["link"] == "[link]" and out["items"][0]["bullets"] == ["Email me at [email]"]
    )


def test_scrub_removes_contact_details():
    s = ml_data.scrub("Mail jo@x.io, call +44 7000 123456 or see https://jo.dev/cv and github.com/jo")
    assert "jo@x.io" not in s and "7000" not in s and "jo.dev" not in s and "github.com/jo" not in s


@pytest.mark.parametrize("key", list(GENERATORS))
def test_synthetic_data_is_deterministic_labelled_and_never_test(key):
    a, b = generate(key, scale=0.02), generate(key, scale=0.02)
    assert a == b and len(a) > 0
    assert all(r["source"] == "synthetic" and r["split"] == "train" for r in a)


def test_training_rows_exclude_anything_in_the_test_set(tmp_path, monkeypatch):
    test_dir = tmp_path / "test"
    monkeypatch.setattr(data_io, "TEST_DIR", test_dir)
    data_io.write_jsonl(
        test_dir / "m6.jsonl", [{"text": "I rewrote the query.", "label": "action", "source": "hand", "split": "test"}]
    )
    synthetic = [
        {"text": "• I rewrote the  query.", "label": "action", "source": "synthetic", "split": "train"},
        {"text": "We shipped on time.", "label": "result", "source": "synthetic", "split": "train"},
    ]
    from ml import hand

    monkeypatch.setattr(hand, "WEIGHT_OVERRIDE", {"m6": 0})  # this test is about synthetic rows only
    kept = data_io.train_rows("m6", synthetic)
    assert [r["text"] for r in kept] == ["We shipped on time."]
    data_io.write_jsonl(test_dir / "m6.jsonl", [{"text": "x", "label": "none", "source": "synthetic", "split": "test"}])
    with pytest.raises(ValueError):
        data_io.test_rows("m6")


def test_hand_rows_are_added_to_training_with_their_weight_and_never_from_the_test_set(monkeypatch):
    from ml import hand

    monkeypatch.setattr(hand, "WEIGHT_OVERRIDE", {"m12": 3})
    base = data_io.train_rows("m12", [])
    dev = data_io.dev_rows("m12")
    assert len(base) == 3 * len(dev) and all(r["source"] == "hand" and r["split"] == "train" for r in base)
    test_texts = {data_io.norm(r["text"]) for r in data_io.test_rows("m12")}
    assert not ({data_io.norm(r["text"]) for r in base} & test_texts)
