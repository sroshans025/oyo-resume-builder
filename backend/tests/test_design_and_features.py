"""Design customisation, templates, exports, live scoring, keywords, examples,
references, share downloads and LinkedIn import."""

import io

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from pypdf import PdfReader
from rest_framework.exceptions import ValidationError

from apps.documents.linkedin import is_linkedin_pdf, parse_linkedin_pdf
from apps.intelligence.ats import ats_report
from apps.resumes import content as C
from apps.resumes.examples import EXAMPLES, example_content
from apps.resumes.renderers import render_docx, render_pdf

pytestmark = pytest.mark.django_db


# --- Design --------------------------------------------------------------------------------
def test_normalize_design_validates_and_drops_unknown_keys():
    assert C.normalize_design(None) == {}
    out = C.normalize_design(
        {"accent": "#AABBCC", "font": "serif", "page_size": "letter", "font_scale": "1.05", "x": 1}
    )
    assert out == {"accent": "#aabbcc", "font": "serif", "page_size": "letter", "font_scale": 1.05}
    for bad in ({"accent": "red"}, {"font": "comic"}, {"font_scale": 3}, {"header": "sidebar"}, {"name_size": 99}):
        with pytest.raises(ValidationError):
            C.normalize_design(bad)


def test_patch_design_updates_effective_style(client, resume):
    r = client.patch(
        f"/api/resumes/{resume}/",
        {"design": {"accent": "#0f766e", "header": "band", "page_size": "letter"}},
        format="json",
    )
    assert r.status_code == 200, r.content
    body = client.get(f"/api/resumes/{resume}/").json()
    assert body["design"]["header"] == "band"
    assert body["style"]["accent"] == "#0f766e"
    assert body["style"]["font"] == "sans"  # inherited from the template
    bad = client.patch(f"/api/resumes/{resume}/", {"design": {"accent": "javascript:alert(1)"}}, format="json")
    assert bad.status_code == 400


def test_templates_catalogue_has_all_categories(client):
    templates = client.get("/api/templates/").json()
    cats = {t["category"] for t in templates}
    assert {"Modern", "Minimal", "Creative", "Corporate", "ATS-friendly"} <= cats
    assert all({"header", "date_align", "page_size", "font_scale"} <= set(t["style"]) for t in templates)


@pytest.mark.parametrize(
    "style",
    [
        {"header": "band", "date_align": "right"},
        {"header": "split", "density": "spacious", "font": "serif"},
        {"header": "stacked", "align": "center", "density": "compact", "font_scale": 0.9},
    ],
)
def test_pdf_renders_every_layout_with_selectable_text(sample_content, style):
    data, pages = render_pdf(sample_content, {**C.STYLE_DEFAULTS, **style}, title="Ana — Resume")
    reader = PdfReader(io.BytesIO(data))
    text = "".join(p.extract_text() for p in reader.pages)
    assert pages == len(reader.pages) >= 1
    for needle in ("Ana Pereira", "Software Engineer Intern", "Jun 2024", "Budget Tracker"):
        assert needle in text


def test_letter_page_size_and_docx_options(sample_content):
    data, _ = render_pdf(sample_content, {**C.STYLE_DEFAULTS, "page_size": "letter"})
    box = PdfReader(io.BytesIO(data)).pages[0].mediabox
    assert (round(float(box.width)), round(float(box.height))) == (612, 792)
    from docx import Document

    docx = render_docx(
        sample_content, {**C.STYLE_DEFAULTS, "page_size": "letter", "header": "split", "date_align": "right"}
    )
    d = Document(io.BytesIO(docx))
    assert round(d.sections[0].page_width.mm) == 216
    text = "\n".join(p.text for p in d.paragraphs) + "\n".join(
        c.text for t in d.tables for r in t.rows for c in r.cells
    )
    assert "Ana Pereira" in text and "Jun 2024" in text


def test_export_uses_design_and_restore_brings_design_back(client, resume):
    client.patch(f"/api/resumes/{resume}/", {"design": {"page_size": "letter"}}, format="json")
    r = client.post(f"/api/resumes/{resume}/export/", {"format": "pdf"}, format="json")
    assert r.status_code == 201
    version_id = r.json()["version"]["id"]
    assert r.json()["version"]["design"] == {"page_size": "letter"}
    client.patch(f"/api/resumes/{resume}/", {"design": {}}, format="json")
    assert client.get(f"/api/resumes/{resume}/").json()["design"] == {}
    client.post(f"/api/resumes/{resume}/versions/{version_id}/restore/")
    assert client.get(f"/api/resumes/{resume}/").json()["design"] == {"page_size": "letter"}


# --- Lists ---------------------------------------------------------------------------------
def test_list_filters_ordering_content_and_bounded_queries(client, resume):
    for i in range(4):
        client.post("/api/resumes/", {"title": f"Zeta {i}", "template": "atlas"}, format="json")
    with CaptureQueriesContext(connection) as ctx:
        r = client.get("/api/resumes/?with_content=1&ordering=title")
    assert r.status_code == 200
    rows = r.json()["results"]
    assert [x["title"] for x in rows][0] == "Backend CV"
    assert all("content" in x and "completion" in x for x in rows)
    assert len(ctx.captured_queries) <= 12, "list endpoint must not issue per-row queries"
    assert {x["template"] for x in client.get("/api/resumes/?template=atlas").json()["results"]} == {"atlas"}
    assert client.get("/api/resumes/?q=backend").json()["count"] == 1


def test_completion_reflects_content(sample_content):
    full = C.completion(sample_content)
    assert 50 <= full["percent"] < 100
    assert full["checks"]["name"] and not full["checks"]["skills"]  # only three skills
    empty = C.completion(C.default_content())
    assert empty["percent"] == 0


# --- Score, ATS, keywords -------------------------------------------------------------------
def test_live_score_endpoint(client, resume):
    r = client.get(f"/api/resumes/{resume}/score/")
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["quality_score"] <= 100
    assert {c["id"] for c in body["ats"]["checks"]} >= {"name", "contact", "headings", "skills", "dates", "layout"}
    assert body["completion"]["percent"] > 0


def test_ats_flags_unusual_headings_and_missing_contact(sample_content):
    content = {**sample_content, "personal": {**sample_content["personal"], "email": ""}}
    content["sections"][0] = {**content["sections"][0], "title": "★ My Story ★"}
    report = ats_report(content)
    status = {c["id"]: c["status"] for c in report["checks"]}
    assert status["contact"] == "fail"
    assert status["headings"] == "warn" and status["symbols"] == "warn"
    assert report["score"] < 100


def test_keyword_match_endpoint(client, resume):
    jd = (
        "Backend Engineer\nRequirements:\n- 2+ years of Python experience\n- Experience with Kubernetes\n"
        "- Experience with Terraform\n- Strong SQL skills\nNice to have:\n- Docker"
    )
    r = client.post(f"/api/resumes/{resume}/keywords/", {"job_description": jd}, format="json")
    assert r.status_code == 200, r.content
    terms = {k["term"].lower(): k["status"] for k in r.json()["keywords"]}
    assert terms["python"] in ("demonstrated", "partial")
    assert terms["kubernetes"] in ("verify", "not_found")  # Docker counts as related evidence
    assert terms["terraform"] == "not_found"
    assert "Terraform" in r.json()["missing_required"]
    assert (
        client.post(f"/api/resumes/{resume}/keywords/", {"job_description": "short"}, format="json").status_code == 400
    )


def test_keywords_and_score_are_owner_only(other_client, resume):
    assert other_client.get(f"/api/resumes/{resume}/score/").status_code == 404
    assert other_client.post(f"/api/resumes/{resume}/keywords/", {"job_description": "x" * 50}).status_code == 404


# --- Examples & references ---------------------------------------------------------------------
def test_every_example_is_valid_content():
    for e in EXAMPLES:
        content = example_content(e["slug"])
        assert content["personal"]["full_name"]
        assert len(C.to_plain_text(content).split()) > 80


def test_examples_are_public_and_create_uses_my_identity(client, anon, user):
    listed = anon.get("/api/examples/")
    assert listed.status_code == 200 and len(listed.json()) == len(EXAMPLES)
    r = client.post("/api/resumes/from-example/", {"slug": "registered-nurse"}, format="json")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["source"] == "example" and body["template"] == "plainview"
    p = body["content"]["personal"]
    assert p["full_name"] == user.full_name and p["email"] == user.email and p["phone"] == ""
    assert client.post("/api/resumes/from-example/", {"slug": "nope"}, format="json").status_code == 404


def test_references_section_roundtrip(client, resume):
    current = client.get(f"/api/resumes/{resume}/").json()
    content = current["content"]
    content["sections"].append(
        {
            "key": "refs",
            "type": "references",
            "title": "References",
            "visible": True,
            "data": {
                "items": [
                    {
                        "name": "Dr. Kim Lee",
                        "title": "Head of Engineering",
                        "organization": "Acme Ltd",
                        "relationship": "Former manager",
                        "email": "kim@example.com",
                        "phone": "",
                    }
                ]
            },
        }
    )
    r = client.put(
        f"/api/resumes/{resume}/content/", {"revision": current["revision"], "content": content}, format="json"
    )
    assert r.status_code == 200, r.content
    saved = client.get(f"/api/resumes/{resume}/").json()["content"]
    text = C.to_plain_text(saved)
    assert "REFERENCES" in text and "Dr. Kim Lee" in text and "Former manager" in text


# --- Sharing ---------------------------------------------------------------------------------------
def test_shared_pdf_download_respects_permission_and_privacy(client, anon, resume):
    no_dl = client.post("/api/share-grants/", {"resume": resume, "scope": "view"}, format="json").json()
    assert anon.get(f"/api/shared/{no_dl['token']}/pdf/").status_code == 403
    grant = client.post(
        "/api/share-grants/",
        {"resume": resume, "scope": "view", "allow_download": True, "expires_in_days": 90},
        format="json",
    ).json()
    view = anon.get(f"/api/shared/{grant['token']}/").json()
    assert view["allow_download"] is True
    r = anon.get(f"/api/shared/{grant['token']}/pdf/")
    assert r.status_code == 200 and r["Content-Type"] == "application/pdf"
    text = "".join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)
    assert "Ana Pereira" in text and "ana@example.com" not in text  # contact hidden by default
    client.post(f"/api/share-grants/{grant['id']}/revoke/")
    assert anon.get(f"/api/shared/{grant['token']}/pdf/").status_code == 404


# --- LinkedIn import ---------------------------------------------------------------------------------
def make_linkedin_pdf() -> bytes:
    """Mimics LinkedIn's 'Save to PDF' profile export: sidebar left, main column right."""
    from reportlab.lib.pagesizes import LETTER
    from reportlab.pdfgen import canvas

    from apps.resumes.renderers import resolve_font

    regular, bold, _ = resolve_font("sans")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=LETTER)
    side = [
        ("Contact", bold),
        ("jamie.doe@example.com", regular),
        ("www.linkedin.com/in/jamiedoe (LinkedIn)", regular),
        ("", regular),
        ("Top Skills", bold),
        ("Python", regular),
        ("Data Analysis", regular),
        ("SQL", regular),
        ("", regular),
        ("Languages", bold),
        ("English (Native or Bilingual)", regular),
        ("French (Professional Working)", regular),
        ("", regular),
        ("Certifications", bold),
        ("AWS Cloud Practitioner", regular),
    ]
    main = [
        ("Jamie Doe", bold),
        ("Data Engineer at Rivet Analytics", regular),
        ("Bristol, England, United Kingdom", regular),
        ("Summary", bold),
        ("I build dependable data pipelines and enjoy", regular),
        ("making analytics teams faster.", regular),
        ("Experience", bold),
        ("Rivet Analytics", bold),
        ("3 years 4 months", regular),
        ("Senior Data Engineer", bold),
        ("January 2023 - Present (1 year 10 months)", regular),
        ("Bristol, England, United Kingdom", regular),
        ("Led migration of nightly batch jobs to streaming.", regular),
        ("Data Engineer", bold),
        ("August 2021 - December 2022 (1 year 5 months)", regular),
        ("Built the company's first dbt project.", regular),
        ("Northwind", bold),
        ("Analyst", bold),
        ("June 2019 - July 2021 (2 years 2 months)", regular),
        ("Automated weekly KPI reporting in Python.", regular),
        ("Education", bold),
        ("University of Bristol", bold),
        ("Bachelor of Science - BS, Mathematics · (2016 - 2019)", regular),
    ]
    y = 740
    for text, font in side:
        c.setFont(font, 10)
        if text:
            c.drawString(30, y, text)
        y -= 15
    y = 740
    for text, font in main:
        c.setFont(font, 11)
        c.drawString(220, y, text)
        y -= 17
    c.setFont(regular, 8)
    c.drawString(280, 30, "Page 1 of 1")
    c.showPage()
    c.save()
    return buf.getvalue()


def test_linkedin_profile_pdf_is_parsed_into_sections():
    from apps.documents.parsing import clean_text, extract_pdf

    data = make_linkedin_pdf()
    raw, _pages, _w = extract_pdf(data)
    text, _ = clean_text(raw)
    assert is_linkedin_pdf(text)
    content, confidence, warnings = parse_linkedin_pdf(data)
    p = content["personal"]
    assert p["full_name"] == "Jamie Doe"
    assert p["headline"] == "Data Engineer at Rivet Analytics"
    assert p["location"].startswith("Bristol")
    assert p["email"] == "jamie.doe@example.com"
    assert p["links"][0]["url"] == "https://www.linkedin.com/in/jamiedoe"
    by_type = {s["type"]: s for s in content["sections"]}
    jobs = by_type["experience"]["data"]["items"]
    assert [(j["role"], j["organization"]) for j in jobs] == [
        ("Senior Data Engineer", "Rivet Analytics"),
        ("Data Engineer", "Rivet Analytics"),
        ("Analyst", "Northwind"),
    ]
    assert jobs[0]["current"] and jobs[0]["start"] == "January 2023"
    assert jobs[1]["end"] == "December 2022"
    assert jobs[2]["bullets"] == ["Automated weekly KPI reporting in Python."]
    edu = by_type["education"]["data"]["items"][0]
    assert edu["institution"] == "University of Bristol" and edu["field"] == "Mathematics" and edu["end"] == "2019"
    assert by_type["skills"]["data"]["groups"][0]["skills"] == ["Python", "Data Analysis", "SQL"]
    assert by_type["languages"]["data"]["items"][1] == {
        "id": by_type["languages"]["data"]["items"][1]["id"],
        "language": "French",
        "proficiency": "Professional Working",
    }
    assert "making analytics teams faster" in by_type["summary"]["data"]["text"]
    assert confidence >= 0.8 and warnings[0]["code"] == "linkedin_profile"


def test_linkedin_upload_end_to_end(client, django_capture_on_commit_callbacks):
    from django.core.files.uploadedfile import SimpleUploadedFile

    f = SimpleUploadedFile("Profile.pdf", make_linkedin_pdf(), content_type="application/pdf")
    with django_capture_on_commit_callbacks(execute=True):
        r = client.post("/api/uploads/", {"file": f}, format="multipart")
    assert r.status_code == 201, r.content
    up = client.get(f"/api/uploads/{r.json()['id']}/").json()
    assert up["parsed"]["personal"]["full_name"] == "Jamie Doe"
    assert not any(w["code"] == "columns" for w in up["warnings"])


# --- Template catalogue: every template renders to PDF and Word, and the new style options work ----------
def _sample_content():
    c = C.default_content()
    c["personal"].update(
        full_name="Jordan Lee",
        headline="Data analyst",
        email="jordan@example.com",
        phone="+44 7700 900123",
        location="Leeds",
    )
    exp = C.empty_section("experience")
    exp["data"] = {
        "items": [
            {
                "role": "Data Analyst",
                "organization": "Northfield Retail",
                "location": "Leeds",
                "start": "2021",
                "end": "",
                "current": True,
                "bullets": [
                    "Built weekly sales dashboards for store managers",
                    "Cut report time from three days to four hours",
                ],
            }
        ]
    }
    skills = C.empty_section("skills")
    skills["data"] = {"groups": [{"id": "g1", "name": "Tools", "skills": ["Python", "SQL", "Tableau"]}]}
    c["sections"] = [exp, skills]
    return c


def test_catalogue_has_eighteen_distinct_templates():
    from apps.resumes.templates_catalog import TEMPLATES

    assert len(TEMPLATES) == 18
    assert len({t["slug"] for t in TEMPLATES}) == 18 and len({t["name"] for t in TEMPLATES}) == 18
    looks = {tuple(sorted(t["style"].items())) for t in TEMPLATES}
    assert len(looks) == 18  # no two templates share the same style
    assert {"Tech", "Finance", "Executive", "Consulting", "Healthcare", "Academic", "Sales", "Legal"} <= {
        t["category"] for t in TEMPLATES
    }
    for t in TEMPLATES:
        assert {t["description"], t["best_for"], t["readability_notes"], t["ats_notes"]} and all(
            t[k] for k in ("description", "best_for", "ats_notes")
        )


def test_every_template_renders_to_pdf_and_docx_with_selectable_text():
    import io

    from docx import Document
    from pypdf import PdfReader

    from apps.resumes import renderers
    from apps.resumes.templates_catalog import TEMPLATES

    content = _sample_content()
    for t in TEMPLATES:
        style = renderers.full_style(t["style"])
        pdf, pages = renderers.render_pdf(content, style, "Jordan Lee")
        text = "".join(pg.extract_text() or "" for pg in PdfReader(io.BytesIO(pdf)).pages)
        assert pages == 1 and "Northfield Retail" in text and "Python" in text, t["slug"]
        assert ("JORDAN LEE" in text) == (style["name_case"] == "upper"), t["slug"]
        docx_text = "\n".join(
            p.text for p in Document(io.BytesIO(renderers.render_docx(content, style, "Jordan Lee"))).paragraphs
        )
        assert "Northfield Retail" in docx_text and "Built weekly sales dashboards" in docx_text, t["slug"]


def test_new_style_options_are_validated_and_drawn():
    import io

    from docx import Document

    from apps.resumes import renderers
    from apps.resumes.content import normalize_design

    assert normalize_design({"heading": "tint", "header": "rule", "name_case": "upper", "bullet": "dash"}) == {
        "heading": "tint",
        "header": "rule",
        "name_case": "upper",
        "bullet": "dash",
    }
    for bad in ({"bullet": "star"}, {"name_case": "lower"}, {"heading": "glow"}, {"header": "sidebar"}):
        with pytest.raises(Exception):  # noqa: B017 - DRF ValidationError
            normalize_design(bad)
    docx = Document(
        io.BytesIO(renderers.render_docx(_sample_content(), {"bullet": "dash", "heading": "tint"}, "Jordan Lee"))
    )
    assert any(p.text.startswith("–\tBuilt weekly") for p in docx.paragraphs)
    assert any("w:shd" in p._p.xml for p in docx.paragraphs)  # tinted heading bands are shading, not text boxes
