"""M1 synthetic data: whole resumes, one labelled row per line.

Label = section type when the line is a section heading, else "none".
Rows carry document context (relative position, previous and next line) so
the classifier can tell a heading from a body line that happens to share words.
"""

from __future__ import annotations

from . import common as C

# Compositional heading vocabulary: (prefixes, heads, suffixes). Combined at random so the
# model sees many phrasings rather than a memorised list.
HEADINGS = {
    "summary": (
        ["", "Professional", "Career", "Personal", "Executive", "Short"],
        ["Summary", "Profile", "Objective", "Overview", "Statement", "About Me", "Introduction", "Snapshot"],
        ["", "", "Summary"],
    ),
    "experience": (
        ["", "Work", "Professional", "Relevant", "Employment", "Career", "Industry", "Selected"],
        ["Experience", "History", "Background", "Employment", "Roles", "Positions", "Internships"],
        ["", "", "& Internships", "History"],
    ),
    "education": (
        ["", "Academic", "Educational", "Formal"],
        ["Education", "Background", "Qualifications", "Training", "Studies", "Credentials"],
        ["", "", "& Training", "& Qualifications"],
    ),
    "skills": (
        ["", "Technical", "Key", "Core", "Professional", "Relevant", "Tools &"],
        ["Skills", "Competencies", "Expertise", "Technologies", "Toolkit", "Tech Stack", "Strengths", "Abilities"],
        ["", "", "& Tools", "Summary"],
    ),
    "projects": (
        ["", "Selected", "Personal", "Academic", "Key", "Side", "Notable"],
        ["Projects", "Project Work", "Portfolio", "Builds", "Case Studies"],
        ["", "", "& Research"],
    ),
    "certifications": (
        ["", "Professional", "Licenses &", "Courses &"],
        ["Certifications", "Certificates", "Licences", "Licenses", "Courses", "Accreditations", "Credentials"],
        ["", "", "& Courses", "& Training"],
    ),
    "awards": (
        ["", "Honours &", "Honors &", "Awards &", "Key"],
        ["Awards", "Achievements", "Honours", "Honors", "Recognition", "Accomplishments", "Distinctions"],
        ["", ""],
    ),
    "volunteering": (
        ["", "Volunteer", "Community", "Leadership &", "Extracurricular"],
        ["Volunteering", "Experience", "Involvement", "Activities", "Service", "Work"],
        ["", ""],
    ),
    "publications": (
        ["", "Selected", "Research &"],
        ["Publications", "Papers", "Research", "Articles", "Talks"],
        ["", "", "& Presentations"],
    ),
    "languages": (["", "Spoken", "Foreign"], ["Languages", "Language Skills", "Language Proficiency"], ["", ""]),
    "references": (["", "Professional", "Character"], ["References", "Referees"], ["", "", "Available on Request"]),
}
# Headings for content we don't model as its own section — they stay "none".
OTHER_HEADINGS = [
    "Interests",
    "Hobbies",
    "Personal Details",
    "Declaration",
    "Contact",
    "Additional Information",
    "Links",
    "Hobbies & Interests",
]


def heading(kind: str, r) -> str:
    pre, heads, suf = HEADINGS[kind]
    for _ in range(10):
        parts = [r.choice(pre), r.choice(heads), r.choice(suf)]
        text = " ".join(p for p in parts if p)
        if kind == "volunteering" and text in ("Experience", "Work"):
            continue  # ambiguous with experience on its own
        if 1 <= len(text.split()) <= 5:
            break
    return C.heading_punct(C.casing(text, r), r)


def body(kind: str, r) -> list[str]:
    b = r.choice(C.BULLETS)
    if kind == "summary":
        return [
            C.noisy(
                f"{r.choice(C.ROLES)} with {r.randint(1, 12)} years of experience in {', '.join(C.skills(r, 3))}. {r.choice(C.VERBS)} {r.choice(C.OBJECTS)}.",
                r,
            )
        ]
    if kind in ("experience", "volunteering"):
        out = []
        for _ in range(r.randint(1, 3)):
            role, org = r.choice(C.ROLES), r.choice(C.COMPANIES)
            style = r.random()
            if style < 0.4:
                out.append(f"{role} | {org} | {C.date_range(r)}")
            elif style < 0.7:
                out += [f"{role}, {org}", C.date_range(r)]
            else:
                out += [org, f"{role}    {C.date_range(r)}"]
            for _ in range(r.randint(1, 4)):
                out.append(C.noisy(f"{b}{r.choice(C.VERBS)} {r.choice(C.OBJECTS)}, {C.outcome(r)}", r))
        return out
    if kind == "education":
        return [
            f"{r.choice(['BSc', 'BA', 'MSc', 'B.Tech', 'MBA', 'Diploma', 'PhD'])} {r.choice(['Computer Science', 'Economics', 'Nursing', 'Mechanical Engineering', 'Marketing', 'Mathematics'])}",
            f"{r.choice(C.SCHOOLS)}, {C.date_range(r)}",
            r.choice(["", f"GPA {r.randint(30, 40) / 10}", "First Class Honours", f"{r.randint(70, 95)}%"]),
        ]
    if kind == "skills":
        out = []
        for g in r.sample(
            ["Languages", "Frameworks", "Tools", "Cloud", "Databases", "Soft skills", ""], k=r.randint(1, 3)
        ):
            items = ", ".join(C.skills(r, r.randint(3, 7)))
            out.append(f"{b}{g}: {items}" if g else f"{b}{items}")
        return out
    if kind == "projects":
        out = []
        for _ in range(r.randint(1, 3)):
            out.append(
                f"{r.choice(['Expense Tracker', 'Weather App', 'Chatbot', 'Portfolio Site', 'Inventory System', 'Recipe Finder'])} | {', '.join(C.skills(r, 3))}"
            )
            out.append(C.noisy(f"{b}{r.choice(C.VERBS)} {r.choice(C.OBJECTS)} using {C.skills(r, 1)[0]}", r))
        return out
    if kind == "certifications":
        return [
            f"{b}{r.choice(['AWS Certified Cloud Practitioner', 'PMP', 'Google Data Analytics', 'CPA', 'Scrum Master (CSM)', 'BLS Certification', 'CompTIA Security+'])} — {C.date_str(r)}"
            for _ in range(r.randint(1, 3))
        ]
    if kind == "awards":
        return [
            f"{b}{r.choice(['Employee of the Month', 'Dean’s List', 'Hackathon Winner', 'Best Paper Award', 'Scholarship recipient'])}, {r.choice(C.COMPANIES + C.SCHOOLS)} ({C.date_str(r)})"
            for _ in range(r.randint(1, 3))
        ]
    if kind == "publications":
        return [
            f"{b}“{r.choice(['A Study of', 'Towards', 'On the Use of', 'Evaluating'])} {r.choice(['Graph Methods', 'Patient Outcomes', 'Retail Demand', 'Model Robustness'])}”, {r.choice(['IEEE', 'ACM', 'Journal of Nursing', 'arXiv'])}, {r.randint(2015, 2025)}"
        ]
    if kind == "languages":
        return [
            f"{r.choice(['English', 'Hindi', 'Spanish', 'French', 'German', 'Mandarin', 'Arabic'])} ({r.choice(['Native', 'Fluent', 'Professional', 'Conversational', 'Basic'])})"
            for _ in range(r.randint(1, 3))
        ]
    if kind == "references":
        return r.choice(
            [
                ["Available on request."],
                [
                    f"{r.choice(['Dr. Jane Smith', 'Mark Lee', 'Priya Nair'])}, {r.choice(C.ROLES)}, {r.choice(C.COMPANIES)}",
                    "jane@example.com",
                ],
            ]
        )
    return []


def document(r) -> list[tuple[str, str]]:
    name = r.choice(
        ["Alex Morgan", "PRIYA SHARMA", "Jordan Lee", "Sam Okafor", "Maria Garcia", "Chen Wei", "Liam O'Brien"]
    )
    lines: list[tuple[str, str]] = [(name, "none")]
    if r.random() < 0.6:
        lines.append((r.choice(C.ROLES), "none"))
    lines.append(
        (f"{name.split()[0].lower()}@example.com | +44 7000 {r.randint(100000, 999999)} | {r.choice(C.CITIES)}", "none")
    )
    order = ["summary", "experience", "education", "skills", "projects"]
    r.shuffle(order)
    order = order[: r.randint(3, 5)] + r.sample(
        ["certifications", "awards", "volunteering", "publications", "languages", "references"], k=r.randint(1, 4)
    )
    for kind in order:
        lines.append((heading(kind, r), kind))
        lines += [(t, "none") for t in body(kind, r) if t]
        if r.random() < 0.08:
            lines.append((r.choice(OTHER_HEADINGS), "none"))
            lines.append((", ".join(r.sample(["Chess", "Running", "Photography", "Cooking", "Travel"], k=3)), "none"))
    if r.random() < 0.15:  # multi-column artefacts
        lines = [(C.column_artefact(t, r) if lab == "none" and r.random() < 0.2 else t, lab) for t, lab in lines]
    return lines


def generate(n_docs: int = 1200, seed: int = 11) -> list[dict]:
    r = C.rng(seed)
    rows = []
    for d in range(n_docs):
        lines = document(r)
        n = len(lines)
        for i, (text, label) in enumerate(lines):
            rows.append(
                C.row(
                    text,
                    label=label,
                    pos=round(i / max(1, n - 1), 3),
                    prev=lines[i - 1][0] if i else "",
                    next=lines[i + 1][0] if i + 1 < n else "",
                    doc=f"syn-{d}",
                )
            )
    return rows
