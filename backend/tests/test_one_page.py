"""Exports are fitted to a single page: the text shrinks until the resume fits."""

import copy
import io

from pypdf import PdfReader

from apps.resumes.examples import EXAMPLES
from apps.resumes.renderers import FIT_FLOOR, fit_one_page, render_docx, render_pdf


def _content(example):
    return example.get("content") or example


def _long(content):
    c = copy.deepcopy(content)
    for s in c["sections"]:
        items = s.get("data", {}).get("items") or []
        if items:
            s["data"]["items"] = items + copy.deepcopy(items)  # double the entries
    return c


def test_every_example_exports_to_one_page():
    for ex in EXAMPLES:
        content = _content(ex)
        data, pages = render_pdf(content, ex.get("style") or {})
        assert pages == 1, ex.get("slug")
        assert len(PdfReader(io.BytesIO(data)).pages) == 1


def test_long_resume_is_shrunk_to_fit():
    content = _long(_content(EXAMPLES[0]))
    style = {"density": "spacious"}
    used, _, pages = fit_one_page(content, style)
    assert pages == 1
    assert used["font_scale"] < 1.0
    assert used["font_scale"] >= FIT_FLOOR


def test_short_resume_is_not_shrunk():
    used, _, pages = fit_one_page(_content(EXAMPLES[0]), {"density": "compact"})
    assert pages == 1 and used["font_scale"] == 1.0


def test_docx_still_builds_for_long_resume():
    assert render_docx(_long(_content(EXAMPLES[0])), {}).startswith(b"PK")


def test_docx_keeps_requested_size_when_it_already_fits(monkeypatch):
    from apps.resumes import renderers

    seen = []
    real = renderers.metrics_for
    monkeypatch.setattr(renderers, "metrics_for", lambda st: (seen.append(st["font_scale"]), real(st))[1])
    render_docx(_content(EXAMPLES[0]), {"density": "compact"})
    assert seen and seen[0] == 1.0
