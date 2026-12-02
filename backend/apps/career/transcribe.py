"""Speech-to-text for spoken interview answers, using OpenAI's open-source Whisper model.

Whisper runs *locally* through faster-whisper (CTranslate2), inside this server process. The
recording is never sent to a third-party service and never written to disk: the browser sends plain
16 kHz mono 16-bit WAV, which is parsed in memory with the standard library and handed to the model
as an array. Only the transcript is returned. (Because the browser does the decoding, the server needs
no ffmpeg and never parses untrusted compressed media.)

The model is loaded lazily on first use (the first call downloads the weights once, ~140 MB for the
default `base.en`) and then kept in memory.
"""

from __future__ import annotations

import io
import logging
import sys
import threading
import types
import wave

import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000

_model = None
_lock = threading.Lock()


class TranscriptionUnavailable(Exception):
    """Whisper is switched off, not installed, or its model could not be loaded."""


class UnreadableAudio(Exception):
    """The upload is not a usable recording."""


class AudioTooLong(UnreadableAudio):
    """The recording exceeds WHISPER_MAX_SECONDS."""


def _import_whisper_model():
    try:
        import av  # noqa: F401
    except ImportError:
        # faster-whisper imports PyAV at module load only to decode *files*. We always pass in-memory arrays, so
        # if PyAV can't load (e.g. a locked-down machine blocks its native DLLs) a placeholder is enough.
        sys.modules["av"] = types.ModuleType("av")
    from faster_whisper import WhisperModel

    return WhisperModel


def available() -> bool:
    if not settings.WHISPER_ENABLED:
        return False
    try:
        import faster_whisper  # noqa: F401
    except ImportError:
        try:
            _import_whisper_model()
        except ImportError:
            return False
    return True


def _load():
    global _model
    if _model is not None:
        return _model
    with _lock:
        if _model is None:
            try:
                _model = _import_whisper_model()(
                    settings.WHISPER_MODEL,
                    device=settings.WHISPER_DEVICE,
                    compute_type=settings.WHISPER_COMPUTE_TYPE,
                    download_root=settings.WHISPER_MODEL_DIR or None,
                )
            except Exception as exc:  # missing package, no network for the first download, bad model name…
                logger.warning("Whisper model could not be loaded: %s", type(exc).__name__)
                raise TranscriptionUnavailable(
                    "Speech-to-text isn't ready on this server yet. You can type your answer instead."
                ) from exc
    return _model


def warm_up() -> None:
    """Start loading (and, the first time, downloading) the model in the background so it is ready by the time
    someone has finished recording. Safe to call repeatedly."""
    if _model is not None or _lock.locked():
        return

    def run():
        try:
            _load()
        except TranscriptionUnavailable:
            pass  # reported to the user if they actually record something

    threading.Thread(target=run, name="whisper-warmup", daemon=True).start()


def reset() -> None:
    """Drop the cached model (tests)."""
    global _model
    _model = None


def read_wav(data: bytes) -> np.ndarray:
    """Parse 16 kHz mono 16-bit PCM WAV into float32 samples in [-1, 1]."""
    try:
        with wave.open(io.BytesIO(data), "rb") as w:
            if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (SAMPLE_RATE, 1, 2):
                raise UnreadableAudio("Unsupported recording format. Please try recording again.")
            if w.getnframes() / SAMPLE_RATE > settings.WHISPER_MAX_SECONDS:
                raise AudioTooLong(
                    f"That recording is longer than {settings.WHISPER_MAX_SECONDS // 60} minutes. "
                    "Try a shorter answer."
                )
            pcm = w.readframes(w.getnframes())
    except (wave.Error, EOFError) as exc:
        raise UnreadableAudio("We couldn't read that recording. Please try recording again.") from exc
    return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0


def transcribe(wav: bytes) -> dict:
    """Return {"text", "language", "duration"} for a WAV recording. Raises UnreadableAudio / TranscriptionUnavailable."""
    if not settings.WHISPER_ENABLED:
        raise TranscriptionUnavailable("Speech-to-text is turned off on this server. You can type your answer instead.")
    audio = read_wav(wav)
    if audio.size < SAMPLE_RATE // 4:  # < 0.25 s
        return {"text": "", "language": settings.WHISPER_LANGUAGE or None, "duration": 0.0}
    model = _load()
    try:
        segments, info = model.transcribe(
            audio,
            language=settings.WHISPER_LANGUAGE or None,
            beam_size=1,
            vad_filter=True,  # skips silences, which also stops Whisper "hallucinating" text into them
            condition_on_previous_text=False,
        )
        text = " ".join(seg.text.strip() for seg in segments).strip()
    except Exception as exc:
        logger.info("Audio could not be transcribed: %s", type(exc).__name__)
        raise UnreadableAudio("We couldn't transcribe that recording. Please try again.") from exc
    return {"text": text, "language": info.language, "duration": round(audio.size / SAMPLE_RATE, 1)}
