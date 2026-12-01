"""Robustness: odd input must never crash the exports, the importers or the API (no 500s, no exceptions).

Everything here is something a real user (or a broken PDF, or a paste from Word) can send."""

import io
import itertools
import random

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from docx import Document
from pypdf import PdfReader

from apps.resumes import content as C
from apps.resumes import renderers
from apps.resumes.content import STYLE_CHOICES
from apps.resumes.templates_catalog import TEMPLATES

pytestmark = pytest.mark.django_db

NASTY_STRINGS = [
    "",
    "   ",
    "x" * 3000,  # one unbroken token far wider than a page
    "word " * 800,
    "<b>bold</b> & <i>italic</i> &amp; <script>alert(1)</script>",
    "Zoë Šimić-Ñúñez 日本語のテキスト 中文 العربية עברית",
    "‮ right-to-left override ​ zero width ́ combining",
    "emoji 🚀🔥 and symbols ★ ✓ ▪ → ™ ©",
    "line one\nline two\n\n\nline five",
    "tab\tseparated\tvalues",
    "%s %d {0} {name} ${HOME} \\n \\x00",
    "'; DROP TABLE resumes; --",
]


def ok(response):
    assert response.status_code < 500, (response.status_code, response.content[:400])
    return response


def build_content(text: str, items: int = 2, bullets: int = 3) -> dict:
    c = C.default_content()
    c["personal"].update(
        full_name=text[:80] or "N",
        headline=text[:120],
        email="a@example.com",
        phone="+44 7000 000000",
        location=text[:60],
    )
    sections = []
    for stype in (
        "summary",
        "experience",
        "education",
        "skills",
        "projects",
        "certifications",
        "languages",
        "references",
        "custom",
    ):
        sec = C.empty_section(stype)
        if stype in ("summary", "custom"):
            sec["data"] = {"text": text}
        elif stype == "skills":
            sec["data"] = {"groups": [{"id": "g", "name": text[:40], "skills": [text[:30], "Python", text[:200]]}]}
        else:
            sec["data"] = {
                "items": [
                    {
                        "role": text[:100],
                        "organization": text[:100],
                        "name": text[:100],
                        "institution": text[:100],
                        "degree": text[:80],
                        "language": text[:30],
                        "title": text[:80],
                        "start": "2020",
                        "end": "",
                        "current": True,
                        "bullets": [text[:400]] * bullets,
                    }
                    for _ in range(items)
                ]
            }
        sections.append(sec)
    c["sections"] = sections
    return c


# --- Renderers --------------------------------------------------------------------------------------
def random_styles(n: int, seed: int = 7):
    rng = random.Random(seed)
    keys = sorted(STYLE_CHOICES)
    for _ in range(n):
        s = {k: rng.choice(sorted(STYLE_CHOICES[k])) for k in keys}
        s["accent"] = rng.choice(["#000000", "#ffffff", "#4338ca", "#c2410c"])
        s["font_scale"] = rng.choice([0.85, 1.0, 1.15])
        s["name_size"] = rng.choice([16, 22, 32])
        yield s


@pytest.mark.parametrize("text", NASTY_STRINGS)
def test_renderers_survive_nasty_text_in_every_template(text):
    content = build_content(text)
    for t in TEMPLATES:
        style = renderers.full_style(t["style"])
        pdf, pages = renderers.render_pdf(content, style, "T")
        assert pages >= 1 and pdf.startswith(b"%PDF"), t["slug"]
        assert len(Document(io.BytesIO(renderers.render_docx(content, style, "T"))).paragraphs) >= 1, t["slug"]


def test_renderers_survive_random_style_combinations_and_empty_or_huge_content():
    contents = [
        C.default_content(),
        build_content("Backend developer", items=30, bullets=12),
        build_content("x" * 600, items=3),
    ]
    for style in random_styles(40):
        for content in contents:
            full = renderers.full_style(style)
            pdf, pages = renderers.render_pdf(content, full, "Résumé")
            assert pdf.startswith(b"%PDF") and pages >= 1, style
            renderers.render_docx(content, full, "Résumé")


def test_every_style_option_value_renders():
    content = build_content("Jordan Lee")
    for key, values in STYLE_CHOICES.items():
        for value in sorted(values):
            full = renderers.full_style({key: value})
            renderers.render_pdf(content, full, "T")
            renderers.render_docx(content, full, "T")


def test_a_very_long_resume_paginates_and_text_survives():
    content = build_content("Delivered measurable results across teams", items=25, bullets=10)
    pdf, pages = renderers.render_pdf(content, renderers.full_style({"density": "compact"}), "Long")
    assert pages >= 3
    text = "".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(pdf)).pages)
    assert "Delivered measurable results" in text


# --- Resume API ----------------------------------------------------------------------------------------
def test_every_template_exports_pdf_and_docx_through_the_api(client, resume):
    for t in TEMPLATES:
        assert ok(client.patch(f"/api/resumes/{resume}/", {"template": t["slug"]}, format="json")).status_code == 200
        for fmt in ("pdf", "docx"):
            r = ok(client.post(f"/api/resumes/{resume}/export/", {"format": fmt}, format="json"))
            assert r.status_code == 201, (t["slug"], fmt, r.content[:200])
            assert ok(client.get(r.json()["url"])).status_code == 200


def test_resume_content_with_wrong_shapes_is_rejected_or_cleaned_never_a_500(client, resume):
    rev = client.get(f"/api/resumes/{resume}/").json()["revision"]
    bad_payloads = [
        "just a string",
        [],
        {"personal": "x", "sections": "y"},
        {"personal": {}, "sections": {"a": 1}},
        {"personal": {"full_name": 123, "links": "nope"}, "sections": [None, 5, "x", {"type": "nope"}]},
        {"personal": {}, "sections": [{"type": "experience", "title": 1, "data": {"items": "not a list"}}]},
        {
            "personal": {},
            "sections": [
                {"type": "experience", "title": "E", "data": {"items": [None, 3, {"bullets": "text", "start": ["x"]}]}}
            ],
        },
        {"personal": {}, "sections": [{"type": "skills", "title": "S", "data": {"groups": [{"skills": "Python"}, 7]}}]},
        {"personal": {"full_name": "x" * 100000}, "sections": []},
        {"personal": {}, "sections": [{"type": "summary", "title": "S", "data": {"text": "y" * 500000}}]},
        {"personal": {}, "sections": [{"type": "summary", "title": "S", "data": {"text": "a\u0000b"}}]},
    ]
    for payload in bad_payloads:
        r = ok(client.put(f"/api/resumes/{resume}/content/", {"revision": rev, "content": payload}, format="json"))
        assert r.status_code in (200, 400, 409, 413), (payload if len(str(payload)) < 200 else "big", r.status_code)
        if r.status_code == 200:
            rev = r.json()["revision"]
            # whatever was stored must still render
            ok(client.post(f"/api/resumes/{resume}/export/", {"format": "pdf"}, format="json"))
            ok(client.get(f"/api/resumes/{resume}/score/"))


def test_invalid_design_and_template_values_are_rejected_cleanly(client, resume):
    for body in (
        {"design": {"heading": "nope"}},
        {"design": {"accent": "red"}},
        {"design": {"font_scale": "big"}},
        {"design": {"name_size": 999}},
        {"design": "string"},
        {"design": [1, 2]},
        {"template": "does-not-exist"},
        {"template": None},
        {"title": "x" * 5000},
        {"target_role": "y" * 5000},
        {"status": "nonsense"},
    ):
        r = ok(client.patch(f"/api/resumes/{resume}/", body, format="json"))
        assert r.status_code in (200, 400), (body, r.status_code)


def test_unknown_ids_and_foreign_ids_are_404_not_500(client, other_client, resume):
    for url in (
        "/api/resumes/999999/",
        "/api/resumes/999999/score/",
        "/api/uploads/999999/",
        "/api/reports/999999/",
        "/api/cover-letters/999999/",
        "/api/job-descriptions/999999/",
        "/api/applications/999999/",
    ):
        assert ok(client.get(url)).status_code == 404, url
    assert ok(other_client.get(f"/api/resumes/{resume}/")).status_code == 404
    assert ok(other_client.post(f"/api/resumes/{resume}/export/", {"format": "pdf"}, format="json")).status_code == 404
    assert ok(client.post(f"/api/resumes/{resume}/export/", {"format": "exe"}, format="json")).status_code == 400
    assert ok(client.get(f"/api/resumes/{resume}/compare/?a=abc&b=draft")).status_code in (400, 404)


# --- Uploads -------------------------------------------------------------------------------------------
UPLOADS = [
    ("empty.pdf", b"", "application/pdf"),
    ("one-byte.pdf", b"%", "application/pdf"),
    ("garbage.pdf", b"\x00\x01\x02garbage" * 500, "application/pdf"),
    ("truncated.pdf", b"%PDF-1.7\n1 0 obj\n<< /Type /Catalog", "application/pdf"),
    (
        "not-a-zip.docx",
        b"this is plain text, not a zip",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ),
    ("empty-zip.docx", b"PK\x05\x06" + b"\x00" * 18, "application/octet-stream"),
    ("image-as.pdf", b"\x89PNG\r\n\x1a\n" + b"\x00" * 200, "application/pdf"),
    ("text.txt", b"Just some text", "text/plain"),
    ("script.exe", b"MZ" + b"\x00" * 100, "application/octet-stream"),
    ("no-extension", b"%PDF-1.4 minimal", "application/pdf"),
    ("../../etc/passwd.pdf", b"%PDF-1.4", "application/pdf"),
    ("name with spaces & symbols (1).pdf", b"%PDF-1.4", "application/pdf"),
    ("x" * 400 + ".pdf", b"%PDF-1.4", "application/pdf"),
]


@pytest.mark.parametrize("name,data,ctype", UPLOADS, ids=[u[0][:30] for u in UPLOADS])
def test_bad_uploads_fail_cleanly(client, django_capture_on_commit_callbacks, name, data, ctype):
    with django_capture_on_commit_callbacks(execute=True):
        r = ok(
            client.post(
                "/api/uploads/", {"file": SimpleUploadedFile(name, data, content_type=ctype)}, format="multipart"
            )
        )
    assert r.status_code in (200, 201, 400, 413, 415), (r.status_code, r.content[:200])
    if r.status_code in (200, 201):
        doc = ok(client.get(f"/api/uploads/{r.json()['id']}/")).json()
        assert doc["status"] in ("parsed", "needs_review", "failed", "pending", "processing"), doc["status"]


def test_missing_or_oversized_upload_is_a_clean_error(client):
    assert ok(client.post("/api/uploads/", {}, format="multipart")).status_code == 400
    big = SimpleUploadedFile("big.pdf", b"%PDF-1.4\n" + b"0" * (13 * 1024 * 1024), content_type="application/pdf")
    assert ok(client.post("/api/uploads/", {"file": big}, format="multipart")).status_code in (400, 413)


# --- Text-in endpoints ---------------------------------------------------------------------------------
@pytest.mark.parametrize("text", NASTY_STRINGS)
def test_writing_assistant_survives_nasty_text(client, resume, text):
    for url, body in (
        ("/api/ai/bullet/", {"text": text}),
        ("/api/ai/verbs/", {"text": text}),
        ("/api/ai/proofread/", {"text": text}),
        ("/api/ai/achievement/", {"notes": text}),
        ("/api/ai/project/", {"name": text, "description": text}),
        ("/api/ai/summary/", {"resume_id": resume, "tone": "professional"}),
    ):
        r = ok(client.post(url, body, format="json"))
        assert r.status_code in (200, 400, 429), (url, r.status_code, r.content[:150])


@pytest.mark.parametrize("text", NASTY_STRINGS)
def test_job_description_analysis_survives_nasty_text(client, resume, text):
    r = ok(client.post("/api/job-descriptions/", {"title": text[:100] or "t", "text": text}, format="json"))
    assert r.status_code in (200, 201, 400)
    r = ok(client.post("/api/reports/match/", {"resume_id": resume, "text": text}, format="json"))
    assert r.status_code in (200, 201, 400)
    assert ok(client.post("/api/reports/health/", {"resume_id": resume}, format="json")).status_code in (200, 201)


def test_health_and_match_on_an_empty_resume(client):
    r = client.post("/api/resumes/", {"title": "Empty"}, format="json")
    rid = r.json()["id"]
    assert ok(client.post("/api/reports/health/", {"resume_id": rid}, format="json")).status_code in (200, 201)
    assert ok(
        client.post("/api/reports/match/", {"resume_id": rid, "text": "Python developer with SQL"}, format="json")
    ).status_code in (200, 201, 400)
    assert ok(client.post(f"/api/resumes/{rid}/export/", {"format": "pdf"}, format="json")).status_code == 201
    assert ok(client.post(f"/api/resumes/{rid}/export/", {"format": "docx"}, format="json")).status_code == 201


def test_auth_endpoints_reject_garbage_without_crashing(anon):
    for url, body in (
        ("/api/auth/register/", {}),
        ("/api/auth/register/", {"email": "not-an-email", "password": "x", "full_name": ""}),
        ("/api/auth/register/", {"email": "a@b.co", "password": "x" * 5000, "full_name": "y" * 5000}),
        ("/api/auth/login/", {}),
        ("/api/auth/login/", {"email": ["a"], "password": {"b": 1}}),
        ("/api/auth/login/", {"email": "a@b.co" * 1000, "password": "x"}),
        ("/api/auth/password/reset/", {"email": "nobody@example.com"}),
        ("/api/auth/password/reset/", {"email": "bad"}),
        ("/api/auth/password/reset/confirm/", {"uid": "x", "token": "y", "password": "z"}),
    ):
        r = ok(anon.post(url, body, format="json"))
        assert r.status_code in (200, 201, 202, 204, 400, 401, 429), (url, r.status_code)
    assert ok(anon.get("/api/shared/not-a-token/")).status_code == 404
    assert ok(anon.get("/api/auth/me/")).status_code in (200, 401, 403)


def test_unauthenticated_requests_are_refused_not_crashed(anon):
    for url in (
        "/api/resumes/",
        "/api/uploads/",
        "/api/reports/",
        "/api/dashboard/",
        "/api/privacy/export/",
        "/api/ai/status/",
    ):
        r = ok(anon.get(url))
        assert r.status_code in (401, 403, 405), (url, r.status_code)


def test_malformed_request_bodies_are_400_not_500(client, resume):
    for url in (
        "/api/resumes/",
        f"/api/resumes/{resume}/content/",
        "/api/job-descriptions/",
        "/api/applications/",
        "/api/ai/bullet/",
    ):
        r = ok(
            client.generic(
                "POST" if "content" not in url else "PUT", url, b"{not json", content_type="application/json"
            )
        )
        assert r.status_code in (400, 415), (url, r.status_code)
        r = ok(client.generic("POST" if "content" not in url else "PUT", url, b"", content_type="application/json"))
        assert r.status_code in (400, 415), (url, r.status_code)


def test_style_option_cross_product_validates_without_error():
    # every combination of the three most visual options is accepted by the validator
    for heading, header, bullet in itertools.product(
        sorted(STYLE_CHOICES["heading"]), sorted(STYLE_CHOICES["header"]), sorted(STYLE_CHOICES["bullet"])
    ):
        assert C.normalize_design({"heading": heading, "header": header, "bullet": bullet}) == {
            "heading": heading,
            "header": header,
            "bullet": bullet,
        }
