"""PDF (ReportLab) and DOCX (python-docx) renderers.

Both produce single-column, text-selectable documents whose reading order
matches the on-screen preview (frontend/src/components/resume/ResumePreview.tsx).
`style` is a resume's *effective* style (template style + design overrides, see
apps.resumes.content.effective_style) and controls presentation only, so content
is never lost when switching templates or design options.
"""

from __future__ import annotations

import io
import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .content import STYLE_DEFAULTS, item_date, item_heading, section_lines

REPORTLAB_FONTS = Path(__import__("reportlab").__file__).parent / "fonts"
_MAC_SUPP = "/System/Library/Fonts/Supplemental"
# Metric-compatible families first (Liberation ≈ Arial / Times New Roman) so the PDF
# wraps lines the way the browser preview does with its Arial / Times stacks.
FONT_CANDIDATES = {
    "sans": [
        (
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf",
        ),
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/ariali.ttf"),
        (f"{_MAC_SUPP}/Arial.ttf", f"{_MAC_SUPP}/Arial Bold.ttf", f"{_MAC_SUPP}/Arial Italic.ttf"),
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
        ),
        (str(REPORTLAB_FONTS / "Vera.ttf"), str(REPORTLAB_FONTS / "VeraBd.ttf"), str(REPORTLAB_FONTS / "VeraIt.ttf")),
    ],
    "serif": [
        (
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
        ),
        ("C:/Windows/Fonts/times.ttf", "C:/Windows/Fonts/timesbd.ttf", "C:/Windows/Fonts/timesi.ttf"),
        (
            f"{_MAC_SUPP}/Times New Roman.ttf",
            f"{_MAC_SUPP}/Times New Roman Bold.ttf",
            f"{_MAC_SUPP}/Times New Roman Italic.ttf",
        ),
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
        ),
    ],
}
INK = "#0b1220"
BODY = "#1e293b"
MUTED = "#475569"


@lru_cache(maxsize=4)
def resolve_font(family: str) -> tuple[str, str, str]:
    """Registers and returns (regular, bold, italic) TTF font names with broad
    Unicode coverage. Falls back to the bundled Vera family."""
    candidates = FONT_CANDIDATES.get(family, []) + FONT_CANDIDATES["sans"]
    for regular, bold, italic in candidates:
        if all(os.path.exists(p) for p in (regular, bold, italic)):
            base = f"Infyro{family.title()}{abs(hash(regular)) % 10000}"
            names = (base, base + "-Bold", base + "-Italic")
            for name, path in zip(names, (regular, bold, italic), strict=True):
                if name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(name, path))
            return names
    return ("Helvetica", "Helvetica-Bold", "Helvetica-Oblique")  # pragma: no cover


@dataclass(frozen=True)
class Metrics:
    """Typographic scale shared by the renderers. Mirrors METRICS in ResumePreview.tsx."""

    base: float  # body size, pt
    leading: float  # line-height multiplier
    margin_mm: float
    section_gap: float  # pt before a section heading
    item_gap: float  # pt before an entry


DENSITY = {
    "compact": Metrics(base=9.6, leading=1.28, margin_mm=14, section_gap=9, item_gap=4),
    "comfortable": Metrics(base=10.2, leading=1.36, margin_mm=17, section_gap=12, item_gap=6),
    "spacious": Metrics(base=10.6, leading=1.45, margin_mm=19, section_gap=15, item_gap=8),
}
PAGE_SIZES = {"a4": A4, "letter": LETTER}
BULLET_GLYPHS = {"dot": "•", "dash": "–", "square": "▪"}


def full_style(style: dict | None) -> dict:
    return {**STYLE_DEFAULTS, **(style or {})}


def metrics_for(style: dict) -> Metrics:
    m = DENSITY.get(style.get("density"), DENSITY["comfortable"])
    scale = float(style.get("font_scale") or 1.0)
    return Metrics(m.base * scale, m.leading, m.margin_mm, m.section_gap, m.item_gap * scale)


def mix(hex_color: str, other: str, t: float) -> str:
    """Linear blend of two #rrggbb colours (t=0 → hex_color, t=1 → other)."""
    a = [int(hex_color.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)]
    b = [int(other.lstrip("#")[i : i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b, strict=True))


def _p(text: str) -> str:
    return escape(text or "").replace("\n", "<br/>")


def _attr(value: str) -> str:
    return escape(value or "", {'"': "&quot;"})


def display_url(url: str) -> str:
    return url.replace("https://", "").replace("http://", "").rstrip("/")


def contact_items(personal: dict) -> list[tuple[str, str | None]]:
    """(display text, link target) pairs, honouring the privacy toggles."""
    parts: list[tuple[str, str | None]] = []
    if personal.get("show_email", True) and personal.get("email"):
        parts.append((personal["email"], f"mailto:{personal['email']}"))
    if personal.get("show_phone", True) and personal.get("phone"):
        parts.append((personal["phone"], None))
    if personal.get("show_location", True) and personal.get("location"):
        parts.append((personal["location"], None))
    parts.extend((display_url(link["url"]), link["url"]) for link in personal.get("links", []))
    return parts


def contact_line(personal: dict) -> list[str]:
    return [text for text, _ in contact_items(personal)]


def _contact_markup(item: tuple[str, str | None]) -> str:
    text, href = item
    return f'<a href="{_attr(href)}">{_p(text)}</a>' if href else _p(text)


# --- PDF --------------------------------------------------------------------------------
FIT_FLOOR = 0.6
FIT_STEP = 0.03


def shrunk_style(style: dict, factor: float) -> dict:
    """Style with the text scaled by `factor` (compact spacing once it shrinks a lot). Mirrors shrunkStyle() in ResumePreview.tsx."""
    if factor >= 1:
        return style
    out = {**style, "font_scale": float(style.get("font_scale") or 1.0) * factor}
    if factor < 0.88:
        out["density"] = "compact"
    return out


def fit_one_page(content: dict, style: dict | None, title: str = "Resume") -> tuple[dict, bytes, int]:
    """Shrink the text until the resume fits on one page. Returns (style used, PDF bytes, page count).

    If it still spills at the smallest size, the smallest version is returned rather than unreadable text.
    """
    base = full_style(style)
    key = (json.dumps(content, sort_keys=True, default=str), json.dumps(base, sort_keys=True, default=str), title)
    if key in _FIT_CACHE:  # the same resume is often exported as PDF and Word back to back
        return _FIT_CACHE[key]
    result = _fit(content, base, title)
    if len(_FIT_CACHE) >= 64:
        _FIT_CACHE.pop(next(iter(_FIT_CACHE)))
    _FIT_CACHE[key] = result
    return result


_FIT_CACHE: dict = {}


def _fit(content: dict, base: dict, title: str) -> tuple[dict, bytes, int]:
    steps = int(round((1.0 - FIT_FLOOR) / FIT_STEP))  # factor = 1 - k * FIT_STEP, k = 0..steps

    def attempt(k: int):
        used = shrunk_style(base, round(1.0 - k * FIT_STEP, 2) if k < steps else FIT_FLOOR)
        data, pages = _render_pdf(content, used, title)
        return used, data, pages

    best = attempt(0)
    if best[2] <= 1:
        return best
    smallest = attempt(steps)
    if smallest[2] > 1:  # hopeless even at the floor: don't spend more renders
        return smallest
    # Binary search for the largest text size that still fits (about four renders, not fourteen).
    lo, hi, best = 0, steps, smallest  # lo does not fit, hi fits
    while hi - lo > 1:
        mid = (lo + hi) // 2
        trial = attempt(mid)
        if trial[2] <= 1:
            hi, best = mid, trial
        else:
            lo = mid
    return best


def render_pdf(content: dict, style: dict, title: str = "Resume") -> tuple[bytes, int]:
    """PDF that always tries to fit on a single page."""
    _, data, pages = fit_one_page(content, style, title)
    return data, pages


def _render_pdf(content: dict, style: dict, title: str = "Resume") -> tuple[bytes, int]:
    style = full_style(style)
    regular, bold, italic = resolve_font(style["font"])
    accent_hex = style["accent"]
    accent = colors.HexColor(accent_hex)
    m = metrics_for(style)
    lead = m.base * m.leading
    header_mode = style["header"]
    align = TA_CENTER if style["align"] == "center" and header_mode == "stacked" else TA_LEFT
    heading_mode = style["heading"]
    right_dates = style["date_align"] == "right"
    pagesize = PAGE_SIZES.get(style["page_size"], A4)
    margin = m.margin_mm * mm
    width = pagesize[0] - 2 * margin
    on_band = header_mode == "band"
    name_size = style["name_size"] * (float(style.get("font_scale") or 1.0) ** 0.5)
    tinted = heading_mode == "tint"
    upper_headings = heading_mode in ("caps-rule", "accent-bar", "small-caps", "tint")
    ruled = heading_mode in ("caps-rule", "accent-bar", "small-caps", "underline")
    bullet_glyph = BULLET_GLYPHS.get(style["bullet"], "•")
    if bullet_glyph == "▪" and regular in ("Helvetica", "Times-Roman"):  # core fonts have no square bullet
        bullet_glyph = "•"

    s_name = ParagraphStyle(
        "name",
        fontName=bold,
        fontSize=name_size,
        leading=name_size * 1.2,
        alignment=align,
        textColor=colors.white if on_band else colors.HexColor(INK),
    )
    s_headline = ParagraphStyle(
        "headline",
        fontName=regular,
        fontSize=m.base + 1.4,
        leading=lead + 2,
        alignment=align,
        textColor=colors.HexColor(mix(accent_hex, "#ffffff", 0.82)) if on_band else accent,
        spaceBefore=1,
    )
    s_contact = ParagraphStyle(
        "contact",
        fontName=regular,
        fontSize=m.base - 0.6,
        leading=lead,
        alignment=align,
        textColor=colors.HexColor(mix(accent_hex, "#ffffff", 0.9)) if on_band else colors.HexColor(MUTED),
        spaceBefore=3,
    )
    s_heading = ParagraphStyle(
        "heading",
        fontName=bold,
        fontSize=m.base + 1,
        leading=lead + 1,
        textColor=accent if heading_mode != "bold" else colors.HexColor(INK),
        spaceBefore=m.section_gap + (3 if tinted else 0),
        spaceAfter=5 if tinted else (2 if heading_mode != "bold" else 3),
        backColor=colors.HexColor(mix(accent_hex, "#ffffff", 0.88)) if tinted else None,
        borderPadding=(2, 4, 2, 4) if tinted else 0,
    )
    s_body = ParagraphStyle("body", fontName=regular, fontSize=m.base, leading=lead, textColor=colors.HexColor(BODY))
    s_item = ParagraphStyle("item", parent=s_body, fontName=bold, textColor=colors.HexColor(INK))
    s_date = ParagraphStyle("date", parent=s_body, alignment=TA_RIGHT, textColor=colors.HexColor(MUTED))
    s_meta = ParagraphStyle("meta", parent=s_body, fontName=italic, textColor=colors.HexColor(MUTED))

    p = content.get("personal", {})
    contact = contact_items(p)
    name_text = p.get("full_name") or title
    if style["name_case"] == "upper":
        name_text = name_text.upper()
    header: list = [Paragraph(_p(name_text), s_name)]
    if p.get("headline"):
        header.append(Paragraph(_p(p["headline"]), s_headline))

    story: list = []
    band_height = 0.0
    band_flowables: list = []
    if header_mode == "split":
        right = ParagraphStyle("contact-r", parent=s_contact, alignment=TA_RIGHT, spaceBefore=0)
        right_col = [Paragraph(_contact_markup(c), right) for c in contact]
        table = Table([[header, right_col]], colWidths=[width * 0.6, width * 0.4])
        table.setStyle(_flat_table(valign="BOTTOM"))
        story.append(table)
        story.append(HRFlowable(width="100%", thickness=0.6, color=accent, spaceBefore=6, spaceAfter=0))
    elif on_band:
        if contact:
            header.append(Paragraph("  ·  ".join(_contact_markup(c) for c in contact), s_contact))
        pad_top, pad_bottom = 11 * mm, 8 * mm
        heights = [f.wrap(width, pagesize[1])[1] + f.getSpaceBefore() for f in header]
        band_height = pad_top + sum(heights) + pad_bottom
        band_flowables = list(zip(header, heights, strict=True))
        story.append(Spacer(1, max(0.0, band_height - margin)))
    else:
        if contact:
            header.append(Paragraph("  ·  ".join(_contact_markup(c) for c in contact), s_contact))
        story.extend(header)
        if header_mode == "rule":
            story.append(HRFlowable(width="100%", thickness=2.2, color=accent, spaceBefore=7, spaceAfter=0))
    story.append(Spacer(1, 4))

    def first_page(canvas, doc):
        if not on_band:
            return
        canvas.saveState()
        canvas.setFillColor(accent)
        canvas.rect(0, pagesize[1] - band_height, pagesize[0], band_height, stroke=0, fill=1)
        y = pagesize[1] - 11 * mm
        for flowable, h in band_flowables:
            y -= h
            flowable.drawOn(canvas, margin, y)
        canvas.restoreState()

    def date_row(primary_markup: str, date: str) -> list:
        if not right_dates or not date:
            head = primary_markup
            if date:
                head += f"<font name='{regular}' color='{MUTED}'>  ·  {_p(date)}</font>"
            return [Paragraph(head, s_item)] if head else []
        date_w = min(width * 0.4, pdfmetrics.stringWidth(date, regular, m.base) + 8)
        t = Table(
            [[Paragraph(primary_markup, s_item), Paragraph(_p(date), s_date)]],
            colWidths=[width - date_w, date_w],
        )
        t.setStyle(_flat_table())
        return [t]

    for section in content.get("sections", []):
        if not section.get("visible", True) or not section_lines(section):
            continue
        heading_text = section["title"].upper() if upper_headings else section["title"]
        block: list = [Paragraph(_p(heading_text), s_heading)]
        if ruled:
            block.append(
                HRFlowable(
                    width="100%",
                    thickness={"accent-bar": 1.4, "underline": 0.9}.get(heading_mode, 0.6),
                    color=accent,
                    spaceBefore=1,
                    spaceAfter=4,
                )
            )
        stype, data = section["type"], section["data"]
        if stype in ("summary", "custom"):
            block.append(Paragraph(_p(data.get("text", "")), s_body))
            story.append(KeepTogether(block))
            continue
        if stype == "skills":
            for g in data.get("groups", []):
                if g["skills"]:
                    label = f"<font name='{bold}'>{_p(g['name'])}:</font> " if g["name"] else ""
                    block.append(Paragraph(label + _p(", ".join(g["skills"])), s_body))
            story.append(KeepTogether(block))
            continue
        first = True
        for item in data.get("items", []):
            primary, secondary = item_heading(stype, item)
            entry: list = [Spacer(1, m.item_gap)]
            entry.extend(date_row(_p(primary), item_date(stype, item)))
            if secondary:
                entry.append(Paragraph(_p(secondary), s_meta))
            for f in ("details", "description"):
                if item.get(f):
                    entry.append(Paragraph(_p(item[f]), s_body))
            bullets = [b for b in item.get("bullets", []) if b.strip()]
            if bullets:
                entry.append(
                    ListFlowable(
                        [ListItem(Paragraph(_p(b), s_body), leftIndent=11, value=bullet_glyph) for b in bullets],
                        bulletType="bullet",
                        start=bullet_glyph,
                        leftIndent=11,
                        bulletFontName=regular,
                        bulletFontSize=m.base,
                    )
                )
            if item.get("link"):
                entry.append(Paragraph(f'<a href="{_attr(item["link"])}">{_p(item["link"])}</a>', s_meta))
            if first:
                story.append(KeepTogether(block + entry))
                first = False
            else:
                story.append(KeepTogether(entry))

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=pagesize,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title=title,
        author=p.get("full_name", ""),
        subject="Resume",
        creator="AI Resume Builder",
    )
    doc.build(story, onFirstPage=first_page)
    return buf.getvalue(), doc.page


def _flat_table(valign: str = "TOP") -> TableStyle:
    return TableStyle(
        [
            ("VALIGN", (0, 0), (-1, -1), valign),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ]
    )


# --- DOCX -------------------------------------------------------------------------------
DOCX_FONTS = {"sans": "Arial", "serif": "Times New Roman"}


def render_docx(content: dict, style: dict, title: str = "Resume") -> bytes:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor

    # Word has no page count to measure, so reuse the size the PDF needed to fit one page.
    requested = full_style(style)
    style = fit_one_page(content, requested, title)[0]
    shrank = style["font_scale"] != requested["font_scale"]
    if shrank:  # leave Word a little slack: its line breaks differ slightly from the PDF's
        style = shrunk_style(style, 0.97)
    m = metrics_for(style)
    accent_hex = style["accent"]
    accent = RGBColor.from_string(accent_hex.lstrip("#").upper())
    muted = RGBColor.from_string(MUTED.lstrip("#").upper())
    header_mode = style["header"]
    heading_mode = style["heading"]
    right_dates = style["date_align"] == "right"
    center = style["align"] == "center" and header_mode == "stacked"
    font_name = DOCX_FONTS.get(style["font"], "Arial")

    doc = Document()
    page_w, page_h = (Mm(215.9), Mm(279.4)) if style["page_size"] == "letter" else (Mm(210), Mm(297))
    for sec in doc.sections:
        sec.page_width, sec.page_height = page_w, page_h
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Mm(m.margin_mm)
    text_width = page_w - 2 * Mm(m.margin_mm)

    normal = doc.styles["Normal"]
    normal.font.name = font_name
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), font_name)
    normal.font.size = Pt(m.base)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = m.leading * 0.86
    bullet_style = doc.styles["List Bullet"]
    bullet_style.font.name = font_name
    bullet_style.paragraph_format.space_after = Pt(0)
    doc.core_properties.title = title
    doc.core_properties.subject = "Resume"

    def shade(paragraph, hex_fill: str):
        ppr = paragraph._p.get_or_add_pPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), hex_fill.lstrip("#").upper())
        ppr.append(shd)

    def bottom_rule(paragraph, size_eighths: int):
        ppr = paragraph._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), str(size_eighths))
        bottom.set(qn("w:space"), "1")
        bottom.set(qn("w:color"), accent_hex.lstrip("#").upper())
        bdr.append(bottom)
        ppr.append(bdr)

    p = content.get("personal", {})
    contact = contact_line(p)
    on_band = header_mode == "band"
    white = RGBColor(0xFF, 0xFF, 0xFF)
    tinted = heading_mode == "tint"
    upper_headings = heading_mode in ("caps-rule", "accent-bar", "small-caps", "tint")
    ruled = heading_mode in ("caps-rule", "accent-bar", "small-caps", "underline")
    bullet_glyph = BULLET_GLYPHS.get(style["bullet"], "•")
    full_name = p.get("full_name") or title
    if style["name_case"] == "upper":
        full_name = full_name.upper()

    def header_para(text, size, bold_=False, color=None, align=None):
        para = doc.add_paragraph()
        run = para.add_run(text)
        run.bold = bold_
        run.font.size = Pt(size)
        if color is not None:
            run.font.color.rgb = color
        if align is not None:
            para.alignment = align
        if on_band:
            shade(para, accent_hex)
        return para

    if header_mode == "split":
        table = doc.add_table(rows=1, cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.LEFT
        left, right = table.rows[0].cells
        left.width, right.width = int(text_width * 0.6), int(text_width * 0.4)
        lp = left.paragraphs[0]
        r = lp.add_run(full_name)
        r.bold, r.font.size = True, Pt(style["name_size"])
        if p.get("headline"):
            hr = left.add_paragraph().add_run(p["headline"])
            hr.font.color.rgb, hr.font.size = accent, Pt(m.base + 1.4)
        for i, c in enumerate(contact):
            para = right.paragraphs[0] if i == 0 else right.add_paragraph()
            para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            cr = para.add_run(c)
            cr.font.color.rgb, cr.font.size = muted, Pt(m.base - 0.6)
        bottom_rule(doc.add_paragraph(), 6)
    else:
        align = WD_ALIGN_PARAGRAPH.CENTER if center else None
        if on_band:
            header_para(" ", 6)
        last = header_para(full_name, style["name_size"], True, white if on_band else None, align)
        if p.get("headline"):
            last = header_para(p["headline"], m.base + 1.4, False, white if on_band else accent, align)
        if contact:
            last = header_para("  ·  ".join(contact), m.base - 0.6, False, white if on_band else muted, align)
        if on_band:
            header_para(" ", 6)
        if header_mode == "rule":
            bottom_rule(last, 16)

    for section in content.get("sections", []):
        if not section.get("visible", True) or not section_lines(section):
            continue
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(m.section_gap)
        h.paragraph_format.space_after = Pt(3)
        if tinted:
            shade(h, mix(accent_hex, "#ffffff", 0.88))
        hr = h.add_run(section["title"].upper() if upper_headings else section["title"])
        hr.bold = True
        hr.font.color.rgb = accent if heading_mode != "bold" else RGBColor.from_string(INK.lstrip("#").upper())
        hr.font.size = Pt(m.base + 1)
        if ruled:
            bottom_rule(h, {"accent-bar": 12, "underline": 6}.get(heading_mode, 4))
        stype, data = section["type"], section["data"]
        if stype in ("summary", "custom"):
            doc.add_paragraph(data.get("text", ""))
        elif stype == "skills":
            for g in data.get("groups", []):
                if g["skills"]:
                    sp = doc.add_paragraph()
                    if g["name"]:
                        sp.add_run(g["name"] + ": ").bold = True
                    sp.add_run(", ".join(g["skills"]))
        else:
            for item in data.get("items", []):
                primary, secondary = item_heading(stype, item)
                date = item_date(stype, item)
                ip = doc.add_paragraph()
                ip.paragraph_format.space_before = Pt(m.item_gap)
                ip.add_run(primary).bold = True
                if date and right_dates:
                    ip.paragraph_format.tab_stops.add_tab_stop(text_width, WD_TAB_ALIGNMENT.RIGHT)
                    dr = ip.add_run(f"\t{date}")
                    dr.font.color.rgb = muted
                elif date:
                    dr = ip.add_run(f"  ·  {date}")
                    dr.font.color.rgb = muted
                if secondary:
                    sr = doc.add_paragraph().add_run(secondary)
                    sr.italic = True
                    sr.font.color.rgb = muted
                for f in ("details", "description"):
                    if item.get(f):
                        doc.add_paragraph(item[f])
                for b in item.get("bullets", []):
                    if not b.strip():
                        continue
                    if bullet_glyph == "•":
                        doc.add_paragraph(b, style="List Bullet")
                    else:  # dash / square: a hanging-indent paragraph with the glyph typed in
                        bp = doc.add_paragraph()
                        bp.paragraph_format.left_indent = Pt(11)
                        bp.paragraph_format.first_line_indent = Pt(-11)
                        bp.paragraph_format.tab_stops.add_tab_stop(Pt(11))
                        bp.add_run(f"{bullet_glyph}\t{b}")
                if item.get("link"):
                    doc.add_paragraph(item["link"])
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
