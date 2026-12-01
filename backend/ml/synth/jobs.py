"""M2 synthetic data: job-description lines labelled with
kind ∈ {required, preferred, responsibility, other, heading} and
category ∈ {skill, experience, education, soft, other}.
Each row carries the most recent heading as context ("" when none)."""

from __future__ import annotations

from . import common as C

REQ_HEADS = [
    "Requirements",
    "Qualifications",
    "What you'll need",
    "Must have",
    "Who you are",
    "What we're looking for",
    "Minimum qualifications",
    "You have",
    "Skills & experience",
    "Essential criteria",
    "About you",
    "You'll bring",
]
PREF_HEADS = [
    "Nice to have",
    "Preferred qualifications",
    "Bonus points",
    "Pluses",
    "Desirable",
    "Good to have",
    "Even better if",
    "It would be great if you have",
    "Extra credit",
]
RESP_HEADS = [
    "Responsibilities",
    "What you'll do",
    "The role",
    "Your day to day",
    "Key responsibilities",
    "In this role you will",
    "What you'll be doing",
    "Your impact",
]
OTHER_HEADS = ["About us", "Benefits", "Perks", "Why join us", "Our culture", "How to apply", "Compensation"]
SOFT = [
    "communication",
    "teamwork",
    "stakeholder management",
    "problem solving",
    "attention to detail",
    "time management",
    "ownership",
    "mentoring",
]


def req_line(cat: str, r, prefer: bool) -> str:
    b = r.choice(C.BULLETS)
    sk = C.skills(r, 2)
    if cat == "experience":
        t = r.choice(
            [
                "{n}+ years of experience with {a}",
                "At least {n} years in a {role} role",
                "{n}-{m} years of professional experience",
                "Minimum {n} years working with {a} and {b}",
                "{n}+ yrs building production systems",
            ]
        )
    elif cat == "education":
        t = r.choice(
            [
                "Bachelor's degree in Computer Science or a related field",
                "Degree in {field} or equivalent experience",
                "Master's degree preferred in {field}",
                "BSc/BEng in {field}",
                "Relevant diploma or degree",
                "Graduate degree in {field}",
            ]
        )
    elif cat == "soft":
        t = r.choice(
            [
                "Excellent {s} skills",
                "Strong {s} and {s2}",
                "Comfortable with {s} across teams",
                "A collaborative approach and good {s}",
                "Clear written and verbal communication",
            ]
        )
    else:
        t = r.choice(
            [
                "Experience with {a} and {b}",
                "Solid knowledge of {a}",
                "Hands-on experience using {a}",
                "Proficiency in {a}",
                "Familiarity with {a} or {b}",
                "Working knowledge of {a}",
                "Strong {a} skills",
                "Exposure to {a}",
            ]
        )
    text = t.format(
        n=r.randint(1, 8),
        m=r.randint(9, 12),
        a=sk[0],
        b=sk[1],
        role=r.choice(C.ROLES),
        field=r.choice(["Computer Science", "Statistics", "Engineering", "Finance", "Nursing", "Marketing"]),
        s=r.choice(SOFT),
        s2=r.choice(SOFT),
    )
    if prefer and r.random() < 0.35:
        text += r.choice([" is a plus", " (preferred)", " would be a bonus", ", ideally"])
    elif not prefer and r.random() < 0.2:
        text = r.choice(["Must have ", "Required: ", "You must have "]) + text[0].lower() + text[1:]
    return C.noisy(b + text, r)


def resp_line(r) -> tuple[str, str]:
    b = r.choice(C.BULLETS)
    sk = C.skills(r, 1)[0]
    t = r.choice(
        [
            ("Build and maintain {o}", "other"),
            ("Work closely with product and design to ship features", "soft"),
            ("Design APIs using {s}", "skill"),
            ("Own {o} end to end", "other"),
            ("Collaborate with stakeholders across the business", "soft"),
            ("Write clean, tested code in {s}", "skill"),
            ("Analyse data to identify trends", "other"),
            ("Mentor junior team members", "soft"),
            ("Deploy services on {s}", "skill"),
            ("Support customers and resolve issues", "other"),
            ("Prepare monthly reports for leadership", "other"),
        ]
    )
    return C.noisy(b + t[0].format(o=r.choice(C.OBJECTS), s=sk), r), t[1]


def other_line(r) -> str:
    return r.choice(
        [
            f"{r.choice(C.COMPANIES)} is a fast-growing company on a mission to simplify {r.choice(['payments', 'healthcare', 'logistics', 'learning'])}.",
            "Competitive salary and equity",
            "25 days holiday plus bank holidays",
            "Flexible hybrid working",
            "Private health insurance",
            "We are an equal opportunity employer.",
            "Apply with your CV and a short cover note.",
            f"Location: {r.choice(C.CITIES)}",
            f"Salary: £{r.randint(30, 90)}k - £{r.randint(91, 140)}k",
            "Learning budget of £1,000 per year",
            "Join a friendly, supportive team.",
        ]
    )


def generate(n_docs: int = 900, seed: int = 21) -> list[dict]:
    r = C.rng(seed)
    rows = []
    for _ in range(n_docs):
        start = len(rows)
        _generate_doc(r, rows)
        _contextualise(rows[start:])
    return rows


def _contextualise(doc_rows: list[dict]) -> None:
    """Sets each row's heading context exactly as ml.models.m2_requirement.decode will at runtime:
    the most recent heading line so far (headings themselves see the previous heading)."""
    current = ""
    for row in doc_rows:
        row["heading"] = current
        if row["kind"] == "heading":
            current = row["text"].strip().rstrip(":")


def _generate_doc(r, rows: list[dict]) -> None:
    heading = ""
    if r.random() < 0.7:
        rows.append(C.row(other_line(r), kind="other", category="other", heading=heading))
    blocks = ["resp", "req", "pref", "other"]
    r.shuffle(blocks)
    for blk in blocks:
        if blk == "pref" and r.random() < 0.3:
            continue
        explicit = r.random() < 0.85
        if blk == "resp":
            heading = C.casing(r.choice(RESP_HEADS), r) if explicit else ""
            if heading:
                rows.append(
                    C.row(
                        C.heading_punct(heading, r) if r.random() < 0.3 else heading,
                        kind="heading",
                        category="other",
                        heading="",
                    )
                )
            for _ in range(r.randint(2, 5)):
                t, cat = resp_line(r)
                rows.append(C.row(t, kind="responsibility", category=cat, heading=heading))
        elif blk in ("req", "pref"):
            heading = C.casing(r.choice(REQ_HEADS if blk == "req" else PREF_HEADS), r) if explicit else ""
            if heading:
                rows.append(
                    C.row(
                        C.heading_punct(heading, r) if r.random() < 0.3 else heading,
                        kind="heading",
                        category="other",
                        heading="",
                    )
                )
            for _ in range(r.randint(2, 6)):
                cat = r.choices(["skill", "experience", "education", "soft"], weights=[6, 2, 1, 2])[0]
                text = req_line(cat, r, prefer=blk == "pref")
                kind = "preferred" if blk == "pref" else "required"
                if (
                    not explicit
                    and blk == "pref"
                    and not any(w in text for w in ("plus", "preferred", "bonus", "ideally"))
                ):
                    kind = "required"  # without a heading or cue, readers treat it as a requirement
                rows.append(C.row(text, kind=kind, category=cat, heading=heading))
        else:
            heading = C.casing(r.choice(OTHER_HEADS), r) if explicit else ""
            if heading:
                rows.append(C.row(heading, kind="heading", category="other", heading=""))
            for _ in range(r.randint(1, 3)):
                rows.append(C.row(other_line(r), kind="other", category="other", heading=heading))
