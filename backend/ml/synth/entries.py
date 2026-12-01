"""M9 synthetic data: experience and education entry headers with token-level tags.

Headers appear in many layouts (role first or organisation first; separators | , — – - at @ ( ); one or two lines; with
or without a location; degree and field joined by "in", a space or a colon). Names are composed from pools that are
disjoint from the hand-written test set's names, so the model must learn structure rather than memorise entities."""

from __future__ import annotations

import re

from . import common as C

TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.'+#&/-]*[A-Za-z0-9.+#)]|[A-Za-z0-9]|[|,—–@()¶:;\-]")

TITLES = [
    "Software Engineer",
    "Data Analyst",
    "Product Manager",
    "Marketing Executive",
    "Registered Nurse",
    "Accountant",
    "UX Designer",
    "Sales Executive",
    "Teacher",
    "Operations Manager",
    "Business Analyst",
    "DevOps Engineer",
    "Research Assistant",
    "Customer Success Manager",
    "Graphic Designer",
    "HR Coordinator",
    "Mechanical Engineer",
    "Financial Analyst",
    "Project Coordinator",
    "Machine Learning Engineer",
    "Intern",
    "Teaching Assistant",
    "Chef",
    "Electrician",
    "Paralegal",
    "Pharmacist",
    "Receptionist",
    "Bookkeeper",
    "Copywriter",
    "Recruiter",
    "Waiter",
    "Care Assistant",
    "Social Worker",
    "Quantity Surveyor",
    "Warehouse Supervisor",
    "Web Developer",
    "Data Scientist",
    "Site Manager",
    "Account Executive",
    "Support Engineer",
    "Librarian",
    "Barista",
    "Mechanic",
    "Dental Nurse",
    "Network Administrator",
    "QA Tester",
    "Content Editor",
    "Buyer",
    "Planner",
    "Journalist",
    "Fundraiser",
    "Lecturer",
]
PREFIXES = ["", "", "", "Senior ", "Junior ", "Lead ", "Assistant ", "Associate ", "Principal ", "Trainee ", "Head of "]
SUFFIXES = ["", "", "", "", " II", " III", " (Contract)"]
STEMS = [
    "Alder",
    "Beacon",
    "Cobalt",
    "Dunmore",
    "Elmstead",
    "Fernhill",
    "Garnet",
    "Hawthorn",
    "Ivybridge",
    "Juniper",
    "Kingfisher",
    "Larkspur",
    "Mapleton",
    "Nettlebed",
    "Oakmere",
    "Pinecrest",
    "Quarry",
    "Rosewood",
    "Silverton",
    "Thistle",
    "Underhill",
    "Valley",
    "Willowbrook",
    "Yarrow",
    "Zenith",
    "Ambergate",
    "Birchwood",
    "Crestline",
    "Driftwood",
    "Evergreen",
    "Foxhall",
    "Granite",
    "Heron",
    "Iron Gate",
    "Jasper",
    "Kestrel Point",
    "Lantern",
    "Meridian",
    "Nova",
    "Orchard",
    "Pioneer",
    "Redwood",
    "Summit",
    "Tern",
    "Upland",
    "Vantage",
    "Wren",
    "Axiom",
    "Bluestone",
    "Cinder",
    "Dovetail",
    "Emberly",
    "Flint",
    "Glenmore",
    "Highfield",
    "Inlet",
    "Kiln",
    "Linden",
]
ORG_TAIL = [
    "Analytics",
    "Retail",
    "Media",
    "Systems",
    "Labs",
    "Logistics",
    "Partners",
    "Group",
    "Foods",
    "Digital",
    "Energy",
    "Health",
    "Studio",
    "Solutions",
    "Services",
    "Consulting",
    "Engineering",
    "Bank",
    "Insurance",
    "Council",
    "Hospital",
    "Primary School",
    "Academy",
    "Trust",
    "Software",
    "Construction",
    "Motors",
    "Telecom",
    "Pharma",
    "Hotels",
    "Capital",
]
ORG_SUFFIX = ["", "", "", "", " Ltd", " Inc", " LLC", " plc", " & Co", " LLP", " GmbH", " Limited"]
CITY_POOL = [
    "London",
    "Pune",
    "Toronto",
    "Berlin",
    "Bengaluru",
    "Manchester",
    "Sydney",
    "Leeds",
    "Glasgow",
    "Dublin",
    "Madrid",
    "Lisbon",
    "Amsterdam",
    "Chennai",
    "Mumbai",
    "Boston, MA",
    "Denver, CO",
    "Seattle, WA",
    "Austin, TX",
    "Portland, OR",
    "Bristol",
    "Sheffield",
    "Cardiff",
    "Belfast",
    "Nairobi",
    "Lagos",
    "Singapore",
    "Vancouver",
    "Melbourne",
    "Remote",
    "Hybrid",
    "New York, NY",
    "Hamburg",
    "Zurich",
    "Oxford",
    "York",
    "Leicester",
    "Plymouth",
    "Norwich",
    "Exeter",
]
DEGREES = [
    "BSc",
    "BA",
    "MSc",
    "MA",
    "MBA",
    "PhD",
    "BEng",
    "MEng",
    "LLB",
    "BTech",
    "MTech",
    "BCom",
    "BSc (Hons)",
    "BA (Hons)",
    "Bachelor of Science",
    "Bachelor of Arts",
    "Master of Science",
    "Master of Arts",
    "Bachelor of Engineering",
    "Master of Business Administration",
    "Diploma",
    "Certificate",
    "HND",
    "Foundation Degree",
    "A-Levels",
    "GCSEs",
    "Associate Degree",
    "Doctor of Philosophy",
    "MPhil",
    "MRes",
    "PGCE",
]
FIELDS = [
    "Computer Science",
    "Data Science",
    "Mechanical Engineering",
    "Business Studies",
    "English Literature",
    "History",
    "Economics",
    "Psychology",
    "Biology",
    "Chemistry",
    "Physics",
    "Mathematics",
    "Nursing",
    "Law",
    "Accounting and Finance",
    "Marketing",
    "Graphic Design",
    "Civil Engineering",
    "Electrical Engineering",
    "Statistics",
    "Sociology",
    "Politics",
    "Philosophy",
    "Architecture",
    "Journalism",
    "Public Health",
    "Education",
    "Geography",
    "Software Engineering",
    "Information Systems",
    "Artificial Intelligence",
    "Applied Mathematics",
    "International Relations",
    "Early Years",
    "Hospitality Management",
    "Supply Chain Management",
    "Human Resources",
    "Fine Art",
    "Music",
    "Physiotherapy",
]
A_LEVEL_FIELDS = [
    "Maths, Physics, Chemistry",
    "Biology, Chemistry, Maths",
    "English, History, Politics",
    "Art, Design, Media",
    "Maths, Further Maths, Economics",
]
INST_FORMS = [
    "University of {c}",
    "{s} University",
    "{s} College",
    "{c} Institute of Technology",
    "{s} Academy",
    "{s} Business School",
    "{s} Sixth Form College",
    "{c} Metropolitan University",
    "{s} School of Art",
]
GRADES = [
    "2:1",
    "2:2",
    "First Class Honours",
    "Distinction",
    "Merit",
    "GPA 3.8",
    "GPA 3.5/4.0",
    "First Class",
    "(First Class)",
    "Pass",
]


def _sep_pieces(parts: list[tuple[str, str | None]]) -> list[tuple[str, str | None]]:
    return parts


def _org(r) -> str:
    return r.choice(STEMS) + (" " + r.choice(ORG_TAIL) if r.random() < 0.85 else "") + r.choice(ORG_SUFFIX)


def _exp(r) -> list[tuple[str, str]]:
    role = r.choice(PREFIXES) + r.choice(TITLES) + r.choice(SUFFIXES)
    org = _org(r)
    loc = r.choice(CITY_POOL) if r.random() < 0.6 else None
    role_first = r.random() < 0.62
    two_lines = r.random() < 0.3
    parts: list[tuple[str, str | None]] = []
    if two_lines:
        first, second = ([(role, "ROLE")], [(org, "ORG")]) if role_first else ([(org, "ORG")], [(role, "ROLE")])
        if loc:
            target = second if r.random() < 0.5 else first
            sepc = r.choice([", ", " | ", " — ", " ("])
            target += [(sepc, None), (loc, "LOC")]
            if sepc == " (":
                target.append((")", None))
        parts = first + [(" ¶ ", None)] + second
    elif role_first:
        sep = r.choice([", ", " | ", " — ", " – ", " - ", " at ", " @ "])
        parts = [(role, "ROLE"), (sep, None), (org, "ORG")]
        if loc:
            lsep = r.choice([", ", " | ", " (", ", "])
            parts += [(lsep, None), (loc, "LOC")] + ([(")", None)] if lsep == " (" else [])
    else:
        sep = r.choice([", ", " | ", " — ", " – ", " - "])
        parts = [(org, "ORG")]
        if loc and r.random() < 0.5:
            parts += [(", ", None), (loc, "LOC")]
            loc = None
        parts += [(sep, None), (role, "ROLE")]
        if loc:
            parts += [(r.choice([", ", " | "]), None), (loc, "LOC")]
    return _sep_pieces(parts)


def _edu(r) -> list[tuple[str, str]]:
    deg = r.choice(DEGREES)
    city = r.choice(CITY_POOL[:30])
    inst = r.choice(INST_FORMS).format(c=city.split(",")[0], s=r.choice(STEMS))
    loc = r.choice(CITY_POOL[:30]) if r.random() < 0.4 else None
    a_level = deg == "A-Levels"
    field = (
        r.choice(A_LEVEL_FIELDS)
        if a_level
        else (
            r.choice(FIELDS)
            if deg not in ("MBA", "GCSEs", "Master of Business Administration") or r.random() < 0.2
            else None
        )
    )
    deg_parts: list[tuple[str, str | None]]
    if field is None:
        deg_parts = [(deg, "DEG")]
    elif a_level:
        deg_parts = [(deg, "DEG"), (": ", None), (field, "FIELD")]
    elif r.random() < 0.08:
        deg_parts = [(field, "FIELD"), (" ", None), (deg, "DEG")]
    else:
        deg_parts = [(deg, "DEG"), (r.choice([" ", " ", " in "]), None), (field, "FIELD")]
    grade = r.choice(GRADES) if r.random() < 0.25 else None
    inst_first = r.random() < 0.35
    two_lines = r.random() < 0.28
    sep = r.choice([", ", " | ", " — ", " – ", " - "])
    parts: list[tuple[str, str | None]]
    loc_parts = [(", ", None), (loc, "LOC")] if loc else []
    if two_lines:
        parts = (
            ([(inst, "INST")] + loc_parts + [(" ¶ ", None)] + deg_parts)
            if inst_first
            else (deg_parts + [(" ¶ ", None), (inst, "INST")] + loc_parts)
        )
    elif inst_first:
        parts = [(inst, "INST")] + loc_parts + [(sep, None)] + deg_parts
    else:
        parts = deg_parts + [(sep, None), (inst, "INST")] + loc_parts
    if grade:
        parts += [(", ", None), (grade, None)]
    return _sep_pieces(parts)


def generate(n: int, seed: int = 61) -> list[dict]:
    r = C.rng(seed)
    rows = []
    for i in range(n):
        kind = "exp" if r.random() < 0.58 else "edu"
        pieces = _exp(r) if kind == "exp" else _edu(r)
        text, spans, pos = "", [], 0
        for piece, tag in pieces:
            if tag:
                spans.append([pos, pos + len(piece), tag])
            text += piece
            pos += len(piece)
        rows.append(C.row(text, kind=kind, spans=spans, doc=f"entry-{i}"))
    return rows
