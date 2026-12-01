"""ATS compatibility checks.

Applicant tracking systems differ, so these are conservative, explainable checks
for things that commonly break automated parsing — not a simulation of any
vendor's system. Each check is pass / warn / fail with a plain explanation.

Score = (passes + 0.5 × warnings) / checks × 100, rounded.
"""

from __future__ import annotations

import re

from apps.resumes.content import to_plain_text

from .health import EMOJI_RE, KNOWN_HEADINGS, date_format

ATS_VERSION = "ats-1.0"
ATS_FORMULA = "Score = (passes + 0.5 × warnings) ÷ number of checks × 100."
SYMBOL_RE = re.compile(r"[^\w\s&/,.()'+-]")


def _check(id_, label, status, detail):
    return {"id": id_, "label": label, "status": status, "detail": detail}


def ats_report(content: dict, style: dict | None = None) -> dict:
    style = style or {}
    p = content.get("personal", {})
    visible = [s for s in content.get("sections", []) if s.get("visible", True)]
    by_type = {}
    for s in visible:
        by_type.setdefault(s["type"], []).append(s)

    def items(*types):
        return [i for t in types for s in by_type.get(t, []) for i in s["data"].get("items", [])]

    checks = []

    # Contact details
    has_email = bool(p.get("email")) and p.get("show_email", True)
    has_phone = bool(p.get("phone")) and p.get("show_phone", True)
    checks.append(
        _check(
            "name",
            "Name at the top",
            "pass" if p.get("full_name") else "fail",
            "Your name is the first line of the document."
            if p.get("full_name")
            else "Add your full name — parsers use the first line to identify the candidate.",
        )
    )
    if has_email and has_phone:
        checks.append(_check("contact", "Email and phone", "pass", "Both are visible as plain text."))
    else:
        missing = [x for x, ok in (("email", has_email), ("phone number", has_phone)) if not ok]
        checks.append(
            _check(
                "contact",
                "Email and phone",
                "fail" if not has_email else "warn",
                f"Add a visible {' and '.join(missing)} so recruiters can reach you.",
            )
        )

    # Headings
    odd = [s["title"] for s in visible if s["title"].strip().lower() not in KNOWN_HEADINGS]
    checks.append(
        _check(
            "headings",
            "Standard section headings",
            "pass" if not odd else "warn",
            "All headings use names parsers recognise."
            if not odd
            else f"Unusual heading(s): {', '.join(odd[:4])}. Prefer standard names such as "
            "Experience, Education, Skills or Projects.",
        )
    )
    symbols = [s["title"] for s in visible if SYMBOL_RE.search(s["title"]) or EMOJI_RE.search(s["title"])]
    checks.append(
        _check(
            "symbols",
            "No symbols or emoji in headings",
            "pass" if not symbols else "warn",
            "Headings are plain text."
            if not symbols
            else f"Remove symbols from: {', '.join(symbols[:4])}. Some parsers drop or misread them.",
        )
    )

    # Core sections
    exp = items("experience")
    proj = items("projects")
    edu = items("education")
    checks.append(
        _check(
            "experience",
            "Experience or projects section",
            "pass" if exp or proj else "fail",
            "Work history is present." if exp else ("Projects are present." if proj else "Add experience or projects."),
        )
    )
    checks.append(
        _check(
            "education",
            "Education section",
            "pass" if edu else "warn",
            "Education is listed." if edu else "Most portals have an education field; add your highest qualification.",
        )
    )
    skills = [sk for s in by_type.get("skills", []) for g in s["data"].get("groups", []) for sk in g.get("skills", [])]
    checks.append(
        _check(
            "skills",
            "Dedicated skills section",
            "pass" if len(skills) >= 5 else ("warn" if skills else "fail"),
            f"{len(skills)} skills listed as keywords."
            if len(skills) >= 5
            else "List at least five concrete skills — keyword search relies on them.",
        )
    )

    # Dates
    dated = exp + edu + items("volunteering")
    undated = [i for i in dated if not i.get("start") and not i.get("end") and not i.get("current")]
    formats = {date_format(v) for i in dated for v in (i.get("start", ""), i.get("end", "")) if v}
    formats.discard(None)
    if undated:
        checks.append(
            _check(
                "dates",
                "Dates on every role and qualification",
                "warn",
                f"{len(undated)} entr{'y has' if len(undated) == 1 else 'ies have'} no dates. Parsers use dates to "
                "calculate experience.",
            )
        )
    elif len(formats) > 1:
        checks.append(
            _check(
                "dates",
                "Consistent date format",
                "warn",
                f"Mixed formats ({', '.join(sorted(formats))}). Pick one, e.g. 'Mar 2024'.",
            )
        )
    else:
        checks.append(
            _check("dates", "Dates on every role and qualification", "pass", "Dates are present and consistent.")
        )

    # Bullets
    no_bullets = [i for i in exp if not any(b.strip() for b in i.get("bullets", []))]
    checks.append(
        _check(
            "bullets",
            "Achievements as bullet points",
            "warn" if no_bullets else "pass",
            f"{len(no_bullets)} role(s) have no bullet points describing your work."
            if no_bullets
            else ("Each role describes what you did." if exp else "No roles listed yet, so nothing to check."),
        )
    )

    # Length
    words = len(to_plain_text(content).split())
    if words < 200:
        status, detail = "warn", f"About {words} words — likely too thin to match many keywords."
    elif words > 1200:
        status, detail = "warn", f"About {words} words — consider trimming to the most relevant content."
    else:
        status, detail = "pass", f"About {words} words."
    checks.append(_check("length", "Appropriate length", status, detail))

    # Layout (properties of every AI Resume Builder template; reported so users know why it matters)
    layout_note = "Single column, real selectable text, no tables of content, images or text boxes."
    if style.get("header") == "band":
        layout_note += " The colour banner is a background shape — your name stays plain text."
    checks.append(_check("layout", "Parser-friendly layout", "pass", layout_note))

    passes = sum(c["status"] == "pass" for c in checks)
    warns = sum(c["status"] == "warn" for c in checks)
    score = round(100 * (passes + 0.5 * warns) / len(checks))
    return {"score": score, "checks": checks, "formula": ATS_FORMULA, "version": ATS_VERSION}
