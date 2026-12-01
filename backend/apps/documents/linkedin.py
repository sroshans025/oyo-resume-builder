"""Import from a LinkedIn profile PDF ("More → Save to PDF" on a LinkedIn profile).

LinkedIn offers no public API for reading a member's full profile, but every
member can download their own profile as a PDF. That PDF has a fixed two-column
layout: a narrow sidebar (Contact, Top Skills, Languages, Certifications,
Honors-Awards) and a main column (name, headline, location, Summary, Experience,
Education). Generic line extraction interleaves the two columns, so this module
reads text positions, separates the columns, and maps LinkedIn's predictable
structure onto resume content. The result is still a *proposal* the user reviews.
"""

from __future__ import annotations

import io
import re
from collections import defaultdict

from apps.resumes import content as C

from .parsing import EMAIL_RE, PHONE_RE, RANGE_RE

SIDEBAR_HEADINGS = {
    "contact": "contact",
    "top skills": "skills",
    "skills": "skills",
    "languages": "languages",
    "certifications": "certifications",
    "licenses & certifications": "certifications",
    "honors-awards": "awards",
    "honors & awards": "awards",
    "publications": "publications",
    "patents": None,
}
MAIN_HEADINGS = {
    "summary": "summary",
    "about": "summary",
    "experience": "experience",
    "education": "education",
    "volunteer experience": "volunteering",
    "projects": "projects",
}
PAGE_RE = re.compile(r"^page \d+ of \d+$", re.I)
DURATION_RE = re.compile(r"^\(?\s*(?:\d+\s+years?)?\s*(?:\d+\s+months?)?\s*\)?$", re.I)
PAREN_DURATION_RE = re.compile(r"\s*\((?:less than a year|\d+\s+years?(?:\s+\d+\s+months?)?|\d+\s+months?)\)\s*$", re.I)
EDU_DATES_RE = re.compile(r"\s*·?\s*\((\w*\s*\d{4})\s*-\s*(\w*\s*\d{4}|present)\)\s*$", re.I)


def is_linkedin_pdf(text: str) -> bool:
    low = text.lower()
    return "linkedin.com/in/" in low and bool(re.search(r"page \d+ of \d+", low)) and "experience" in low


def _column_lines(data: bytes) -> tuple[list[str], list[str]]:
    """Returns (sidebar lines, main lines) in reading order across pages."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    sidebar: list[str] = []
    main: list[str] = []
    for page in reader.pages[:12]:
        width = float(page.mediabox.width)
        frags: list[tuple[float, float, str]] = []

        def visit(text, cm, tm, _font, _size, frags=frags):
            if not text or not text.strip():
                return
            x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            frags.append((x, y, text))

        page.extract_text(visitor_text=visit)
        split = width * 0.3
        for col, target in ((lambda x, s=split: x < s, sidebar), (lambda x, s=split: x >= s, main)):
            rows: dict[int, list[tuple[float, str]]] = defaultdict(list)
            for x, y, t in frags:
                if col(x):
                    rows[round(y / 2)].append((x, t))
            for key in sorted(rows, reverse=True):
                line = "".join(t for _, t in sorted(rows[key])).replace("\n", " ")
                line = re.sub(r"\s+", " ", line).strip()
                if line and not PAGE_RE.match(line):
                    target.append(line)
    return sidebar, main


def _split_by_headings(lines: list[str], headings: dict) -> tuple[list[str], dict[str, list[str]]]:
    prelude: list[str] = []
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for line in lines:
        key = line.strip().lower()
        if key in headings:
            current = headings[key] or f"_ignored_{key}"
            sections.setdefault(current, [])
        elif current is None:
            prelude.append(line)
        else:
            sections[current].append(line)
    return prelude, sections


def _paragraphs(lines: list[str]) -> list[str]:
    """Rejoins PDF-wrapped lines into paragraphs; explicit bullets start new ones."""
    out: list[str] = []
    for line in lines:
        stripped = re.sub(r"^[•·\-–*]\s*", "", line)
        if stripped != line or not out or out[-1].endswith((".", "!", "?", ":")):
            out.append(stripped)
        else:
            out[-1] = f"{out[-1]} {stripped}"
    return [p.strip() for p in out if p.strip()]


def _looks_like_location(line: str) -> bool:
    return len(line) <= 60 and not line.endswith(".") and ("," in line or re.search(r"\b(remote|area)\b", line, re.I))


def _short_label(line: str) -> bool:
    return len(line) <= 80 and not line.endswith(".") and len(line.split()) <= 10


def _experience(lines: list[str], stype: str = "experience") -> list[dict]:
    date_idx = [i for i, ln in enumerate(lines) if RANGE_RE.search(ln) and len(ln) <= 80]
    items: list[dict] = []
    company = ""
    used_until = -1
    header_starts: list[int] = []
    for n, i in enumerate(date_idx):
        role = lines[i - 1] if i >= 1 else ""
        header_start = i - 1
        if i >= 3 and DURATION_RE.match(lines[i - 2]) and lines[i - 2].strip("() "):
            company, header_start = lines[i - 3], i - 3
        elif i >= 2 and i - 2 > used_until and _short_label(lines[i - 2]):
            company, header_start = lines[i - 2], i - 2
        header_starts.append(header_start)
        m = RANGE_RE.search(lines[i])
        start, end = m.group(1), m.group(2)
        current = end.lower() in {"present", "current", "now"}
        j = i + 1
        location = ""
        if j < len(lines) and _looks_like_location(lines[j]) and (n + 1 >= len(date_idx) or j < date_idx[n + 1] - 1):
            location, j = lines[j], j + 1
        items.append(
            {
                "role": role,
                "organization": company,
                "location": location,
                "start": start,
                "end": "" if current else end,
                "current": current,
                "_body_start": j,
            }
        )
        used_until = i
    # Bodies run until the next role's header.
    for n, item in enumerate(items):
        stop = header_starts[n + 1] if n + 1 < len(items) else len(lines)
        body = lines[item.pop("_body_start") : stop]
        item["bullets"] = [p[: C.LINE_LIMIT] for p in _paragraphs(body)][: C.MAX_BULLETS]
        if stype == "volunteering":
            item.pop("location", None)
    return items[: C.MAX_ITEMS]


def _education(lines: list[str]) -> list[dict]:
    items: list[dict] = []
    i = 0
    while i < len(lines):
        inst = lines[i]
        detail = lines[i + 1] if i + 1 < len(lines) else ""
        start = end = ""
        m = EDU_DATES_RE.search(detail)
        if m:
            start, end = m.group(1).strip(), m.group(2).strip()
            detail = detail[: m.start()].strip(" ·")
            i += 2
        elif EDU_DATES_RE.search(inst):
            m = EDU_DATES_RE.search(inst)
            start, end = m.group(1).strip(), m.group(2).strip()
            inst, detail = inst[: m.start()].strip(" ·"), ""
            i += 1
        else:
            i += 2 if detail else 1
        degree, _, field = detail.partition(",")
        items.append(
            {
                "institution": inst,
                "degree": degree.strip(),
                "field": field.strip(),
                "location": "",
                "start": start,
                "end": "" if end.lower() == "present" else end,
                "grade": "",
                "details": "",
            }
        )
    return items[: C.MAX_ITEMS]


def parse_linkedin_pdf(data: bytes) -> tuple[dict, float, list[dict]]:
    sidebar, main = _column_lines(data)
    _side_pre, side = _split_by_headings(sidebar, SIDEBAR_HEADINGS)
    prelude, body = _split_by_headings(main, MAIN_HEADINGS)

    personal = C.default_personal()
    if prelude:
        personal["full_name"] = prelude[0]
    if len(prelude) > 1:
        loc_idx = len(prelude) - 1 if _looks_like_location(prelude[-1]) else None
        headline_lines = prelude[1:loc_idx] if loc_idx else prelude[1:]
        personal["headline"] = " ".join(headline_lines)[: C.SHORT_LIMIT]
        if loc_idx:
            personal["location"] = prelude[loc_idx]

    links = []
    contact = " ".join(side.get("contact", []))
    if m := EMAIL_RE.search(contact):
        personal["email"] = m.group(0).strip(".")
    if m := PHONE_RE.search(contact):
        if sum(c.isdigit() for c in m.group(0)) >= 8:
            personal["phone"] = m.group(0).strip()
    for m in re.finditer(r"((?:https?://)?(?:www\.)?[\w.-]+\.[a-z]{2,}/[\w\-./?=#%]*)\s*\((\w[\w ]*)\)", contact, re.I):
        url = m.group(1)
        if "@" in url:
            continue
        url = url if url.startswith("http") else "https://" + url
        links.append({"label": m.group(2).strip()[:40], "url": url})
    personal["links"] = links[:4]

    sections: list[dict] = []

    def add(stype, data, title=None):
        sec = C.empty_section(stype)
        sec["data"] = data
        if title:
            sec["title"] = title
        sections.append(sec)

    if body.get("summary"):
        add("summary", {"text": "\n".join(_paragraphs(body["summary"]))[: C.TEXT_LIMIT]})
    if body.get("experience"):
        add("experience", {"items": _experience(body["experience"])})
    if body.get("education"):
        add("education", {"items": _education(body["education"])})
    if side.get("skills"):
        skills = [s for s in side["skills"] if len(s) <= 60][:60]
        add("skills", {"groups": [{"id": C.new_key(), "name": "", "skills": skills}]})
    if body.get("projects"):
        add(
            "projects",
            {
                "items": [
                    {
                        "name": p,
                        "role": "",
                        "link": "",
                        "start": "",
                        "end": "",
                        "current": False,
                        "bullets": [],
                        "tools": [],
                    }
                    for p in _paragraphs(body["projects"])[:10]
                ]
            },
        )
    if side.get("certifications"):
        add(
            "certifications",
            {
                "items": [
                    {"name": c, "issuer": "", "date": "", "link": "", "credential_id": ""}
                    for c in side["certifications"][:20]
                ]
            },
        )
    if side.get("languages"):
        items = []
        for ln in side["languages"][:12]:
            m = re.match(r"(.+?)\s*\((.+)\)\s*$", ln)
            items.append({"language": (m.group(1) if m else ln)[:60], "proficiency": (m.group(2) if m else "")[:60]})
        add("languages", {"items": items})
    if side.get("awards"):
        add(
            "awards",
            {"items": [{"title": a, "organization": "", "date": "", "description": ""} for a in side["awards"][:20]]},
        )
    if body.get("volunteering"):
        add("volunteering", {"items": _experience(body["volunteering"], "volunteering")})

    found = {s["type"] for s in sections}
    confidence = round(
        min(
            0.95,
            0.4
            + 0.12 * len(found & {"summary", "experience", "education", "skills"})
            + (0.05 if personal["email"] else 0)
            + (0.05 if personal["full_name"] else 0),
        ),
        2,
    )
    warnings = [
        {
            "code": "linkedin_profile",
            "severity": "info",
            "title": "Imported from a LinkedIn profile PDF",
            "detail": "LinkedIn descriptions are often paragraphs. Review each role and turn the key points into "
            "short, results-focused bullets.",
        }
    ]
    content = C.normalize_content({"personal": personal, "sections": sections}, lenient=True)
    return content, confidence, warnings
