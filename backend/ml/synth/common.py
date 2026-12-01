"""Shared building blocks for synthetic data: seeded randomness, vocabulary drawn
from the skill lexicon, and realistic noise (typos, casing, bullets,
punctuation, multi-column artefacts). Every generated row is marked
source="synthetic", split="train" — synthetic rows never enter a test split."""

from __future__ import annotations

import random
import string

from apps.intelligence import lexicon

BULLETS = ["• ", "- ", "* ", "▪ ", "● ", "– ", "· ", "1. ", "2) ", ""]

COMPANIES = [
    "Northwind",
    "Acme Corp",
    "Globex",
    "Initech",
    "Umbrella Health",
    "Stark Logistics",
    "Wayne Analytics",
    "Hooli",
    "Vandelay Imports",
    "Soylent Foods",
    "Cyberdyne Systems",
    "Tyrell Labs",
    "Blue Harbor Bank",
    "Pinecrest Retail",
    "Riverstone Media",
    "Orbit Fintech",
    "Lumen Energy",
    "Kestrel Robotics",
    "Maple Grove School",
    "City Hospital",
    "Sunrise Pharma",
    "Atlas Consulting",
    "Greenfield Council",
    "Nimbus Cloud",
    "Quarry Games",
    "Helix Biotech",
]
SCHOOLS = [
    "University of Leeds",
    "State University",
    "Institute of Technology",
    "City College",
    "National University",
    "School of Engineering",
    "Polytechnic Institute",
    "Business School",
    "Community College",
    "Academy of Arts",
]
ROLES = [
    "Software Engineer",
    "Data Analyst",
    "Product Manager",
    "Marketing Associate",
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
]
CITIES = ["London", "Pune", "Austin, TX", "Toronto", "Remote", "Berlin", "Bengaluru", "Manchester", "Sydney", "Hybrid"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
FULL_MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]
VERBS = [
    "Built",
    "Led",
    "Designed",
    "Developed",
    "Reduced",
    "Increased",
    "Automated",
    "Launched",
    "Migrated",
    "Improved",
    "Analysed",
    "Created",
    "Delivered",
    "Implemented",
    "Managed",
    "Coordinated",
    "Streamlined",
    "Mentored",
    "Wrote",
    "Negotiated",
    "Optimised",
    "Introduced",
    "Shipped",
    "Redesigned",
    "Trained",
    "Organised",
    "Resolved",
    "Cut",
]
OBJECTS = [
    "a reporting dashboard",
    "the onboarding flow",
    "an internal API",
    "weekly sales reports",
    "the billing service",
    "a customer feedback survey",
    "the data pipeline",
    "a mobile app feature",
    "lesson plans for Year 9",
    "patient discharge checklists",
    "the supplier contract process",
    "a social media campaign",
    "test automation",
    "the hiring pipeline",
    "month-end close",
    "the inventory system",
    "a churn analysis",
    "the design system",
]
OUTCOMES = [
    "reducing load time by {n}%",
    "saving {n} hours a week",
    "increasing sign-ups by {n}%",
    "cutting costs by ${n}K",
    "serving {n}K users",
    "improving accuracy to {n}%",
    "lowering error rates by {n}%",
    "used by {n} teams",
    "raising satisfaction scores from 3.{d} to 4.{d}",
    "adopted across {n} sites",
    "within {n} weeks",
]


def rng(seed: int) -> random.Random:
    return random.Random(seed)


def skills(r: random.Random, k: int) -> list[str]:
    pool = [c for c, _cat, _p in lexicon.entries()]
    return r.sample(pool, k=min(k, len(pool)))


def date_str(r: random.Random) -> str:
    y = r.randint(2012, 2025)
    style = r.random()
    if style < 0.55:
        return f"{r.choice(MONTHS)} {y}"
    if style < 0.75:
        return f"{r.choice(FULL_MONTHS)} {y}"
    if style < 0.88:
        return f"{r.randint(1, 12):02d}/{y}"
    return str(y)


def date_range(r: random.Random) -> str:
    sep = r.choice([" - ", " – ", " to ", "–", " — "])
    end = r.choice(["Present", "Current", date_str(r), date_str(r)])
    return f"{date_str(r)}{sep}{end}"


def outcome(r: random.Random) -> str:
    return r.choice(OUTCOMES).format(n=r.randint(2, 95), d=r.randint(1, 9))


def typo(word: str, r: random.Random) -> str:
    if len(word) < 4:
        return word
    i = r.randint(1, len(word) - 2)
    op = r.random()
    if op < 0.33:
        return word[:i] + word[i + 1 :]  # drop
    if op < 0.66:
        return word[:i] + word[i + 1] + word[i] + word[i + 2 :]  # swap
    return word[:i] + r.choice(string.ascii_lowercase) + word[i + 1 :]  # replace


def noisy(text: str, r: random.Random, typo_p: float = 0.04) -> str:
    """Light noise: occasional typos and doubled spaces."""
    out = []
    for w in text.split(" "):
        out.append(typo(w, r) if r.random() < typo_p else w)
    s = " ".join(out)
    if r.random() < 0.05:
        s = s.replace(" ", "  ", 1)
    return s


def casing(text: str, r: random.Random) -> str:
    x = r.random()
    if x < 0.3:
        return text.upper()
    if x < 0.55:
        return text.title()
    if x < 0.65:
        return text.lower()
    return text


def heading_punct(text: str, r: random.Random) -> str:
    x = r.random()
    if x < 0.2:
        return text + ":"
    if x < 0.25:
        return f"— {text} —"
    if x < 0.3:
        return " ".join(text)  # letter-spaced "S K I L L S" (some PDF exports)
    return text


def column_artefact(line: str, r: random.Random) -> str:
    """Simulates two-column extraction: a fragment of the other column glued on with wide gaps."""
    other = r.choice(skills(r, 3) + [r.choice(CITIES), date_str(r), r.choice(COMPANIES)])
    return f"{line}{' ' * r.randint(4, 12)}{other}" if r.random() < 0.5 else f"{other}{' ' * r.randint(4, 12)}{line}"


def row(text: str, **fields) -> dict:
    return {"text": text, **fields, "source": "synthetic", "split": "train"}
