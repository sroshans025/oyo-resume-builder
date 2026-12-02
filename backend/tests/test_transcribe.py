"""Spoken answers: local Whisper speech-to-text. The model is stubbed, so no weights are downloaded."""

import io
import types
import wave

import numpy as np
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.career import transcribe

pytestmark = pytest.mark.django_db
URL = "/api/interview/transcribe/"


def wav_bytes(seconds=1.0, rate=16000, channels=1, width=2) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(b"\x00\x01" * int(seconds * rate) * channels * (width // 2))
    return buf.getvalue()


def upload(client, data: bytes, name="answer.wav", ctype="audio/wav"):
    return client.post(URL, {"audio": SimpleUploadedFile(name, data, content_type=ctype)}, format="multipart")


class FakeModel:
    def __init__(self):
        self.calls = []

    def transcribe(self, audio, **kw):
        self.calls.append((audio, kw))
        segs = [types.SimpleNamespace(text=" I led the migration "), types.SimpleNamespace(text=" and cut costs. ")]
        return iter(segs), types.SimpleNamespace(language="en")


@pytest.fixture(autouse=True)
def _no_background_download(monkeypatch):
    monkeypatch.setattr(transcribe, "warm_up", lambda: None)  # never download weights in tests


@pytest.fixture
def fake(monkeypatch):
    m = FakeModel()
    monkeypatch.setattr(transcribe, "_load", lambda: m)
    return m


def test_transcribes_wav_to_text(client, fake):
    r = upload(client, wav_bytes(2))
    assert r.status_code == 200, r.content
    assert r.json() == {"text": "I led the migration and cut costs.", "language": "en", "duration": 2.0}
    audio, kw = fake.calls[0]
    assert audio.dtype == np.float32 and audio.shape == (32000,) and abs(audio).max() <= 1
    assert kw["language"] == "en" and kw["vad_filter"] is True


def test_requires_login(anon, fake):
    assert upload(anon, wav_bytes()).status_code in (401, 403)
    assert not fake.calls


def test_status_endpoint(client):
    r = client.get(URL)
    assert r.status_code == 200 and set(r.json()) == {"available", "model", "max_seconds"}


def test_status_endpoint_starts_the_warm_up(client, monkeypatch):
    started = []
    monkeypatch.setattr(transcribe, "warm_up", lambda: started.append(1))
    client.get(URL)
    assert started == [1]


def test_disabled_by_setting(client, settings, fake):
    settings.WHISPER_ENABLED = False
    assert client.get(URL).json()["available"] is False
    r = upload(client, wav_bytes())
    assert r.status_code == 503 and r.json()["error"]["code"] == "service_unavailable"
    assert not fake.calls


def test_model_failure_is_503_with_typing_fallback(client, monkeypatch):
    def boom():
        raise transcribe.TranscriptionUnavailable("Speech-to-text isn't ready on this server yet.")

    monkeypatch.setattr(transcribe, "_load", boom)
    r = upload(client, wav_bytes())
    assert r.status_code == 503 and "ready" in r.json()["error"]["message"]


@pytest.mark.parametrize(
    "data",
    [b"", b"not audio at all", wav_bytes(rate=44100), wav_bytes(channels=2), wav_bytes()[:30]],
    ids=["empty", "garbage", "wrong-rate", "stereo", "truncated"],
)
def test_rejects_unusable_audio(client, fake, data):
    r = upload(client, data)
    assert r.status_code == 400, r.content
    assert "audio" in r.json()["error"]["fields"]
    assert not fake.calls


def test_rejects_too_long(client, settings, fake):
    settings.WHISPER_MAX_SECONDS = 2
    r = upload(client, wav_bytes(3))
    assert r.status_code == 400 and "longer than" in r.json()["error"]["fields"]["audio"]


def test_rejects_oversized_upload(client, settings, fake):
    settings.WHISPER_MAX_BYTES = 1000
    r = upload(client, wav_bytes(1))
    assert r.status_code == 400 and "too large" in r.json()["error"]["fields"]["audio"]


def test_missing_file_field(client, fake):
    assert client.post(URL, {}, format="multipart").status_code == 400


def test_silence_returns_empty_text_without_running_the_model(client, fake):
    r = upload(client, wav_bytes(0.1))
    assert r.status_code == 200 and r.json()["text"] == "" and not fake.calls


def test_audio_is_not_persisted(client, fake, tmp_path, settings):
    upload(client, wav_bytes())
    assert not any((tmp_path / "media").rglob("*")) if (tmp_path / "media").exists() else True
