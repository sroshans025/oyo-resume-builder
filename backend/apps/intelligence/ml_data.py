"""Opted-in training data: export, de-identification and removal.

Only users with Profile.ml_training_consent=True contribute. Their content is
de-identified (no personal block; e-mails, phone numbers and URLs scrubbed from
text) and written to ML_DATA_DIR/contributed/<pseudonym>.jsonl — outside the
repository, never logged. The pseudonym is an HMAC of the user id, so files
can be found again for removal without storing the id itself.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import re
from pathlib import Path

from django.conf import settings

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s().-]{7,}\d)")
URL_RE = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+\.(?:com|io|dev|me|org|net|in)/\S*", re.I)


def contributed_dir() -> Path:
    from ml.config import data_dir

    return data_dir() / "contributed"


def pseudonym(user) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), f"user:{user.pk}".encode(), hashlib.sha256).hexdigest()[:24]


def _path(user) -> Path:
    return contributed_dir() / f"{pseudonym(user)}.jsonl"


def scrub(text: str) -> str:
    text = EMAIL_RE.sub("[email]", text or "")
    text = URL_RE.sub("[link]", text)
    return PHONE_RE.sub("[phone]", text)


def scrub_any(value):
    """Scrubs every string inside nested dicts/lists (never via JSON text, which a URL regex could corrupt)."""
    if isinstance(value, str):
        return scrub(value)
    if isinstance(value, list):
        return [scrub_any(v) for v in value]
    if isinstance(value, dict):
        return {k: scrub_any(v) for k, v in value.items()}
    return value


def records_for(user) -> list[dict]:
    """De-identified rows for one consenting user. Each row: kind, text, meta."""
    from apps.career.models import AnswerDraft
    from apps.intelligence.models import JobDescription
    from apps.resumes.models import Resume

    rows: list[dict] = []
    for r in Resume.objects.filter(owner=user).prefetch_related("sections"):
        for s in r.get_content()["sections"]:
            rows.append(
                {
                    "kind": "resume_section",
                    "section_type": s["type"],
                    "title": scrub(s["title"]),
                    "data": scrub_any(s["data"]),
                }
            )
    for jd in JobDescription.objects.filter(owner=user):
        rows.append({"kind": "job_description", "text": scrub(jd.text)})
    for a in AnswerDraft.objects.filter(question__session__owner=user).select_related("question"):
        rows.append({"kind": "interview_answer", "question": scrub(a.question.text), "text": scrub(a.text)})
    return [{**row, "source": "opted_in", "split": "train"} for row in rows]


def has_consent(user) -> bool:
    """Always read from the database — a cached profile could predate a withdrawal."""
    from apps.accounts.models import Profile

    return Profile.objects.filter(user=user, ml_training_consent=True).exists()


def export_user(user) -> int:
    if not has_consent(user):
        forget_user(user)
        return 0
    rows = records_for(user)
    path = _path(user)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return len(rows)


def forget_user(user) -> bool:
    """Removes a user's contributed file (consent withdrawn or account deleted)."""
    path = _path(user)
    if path.exists():
        path.unlink()
        return True
    return False


def contributed_records(user) -> int:
    path = _path(user)
    if not path.exists():
        return 0
    with path.open(encoding="utf-8") as fh:
        return sum(1 for _ in fh)
