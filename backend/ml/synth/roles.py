"""M13 synthetic data: resume headline/summary lines with a role family and a seniority level.

Titles, tools and work phrases are composed from per-family vocabularies; seniority is signalled by a
prefix, a years-of-experience phrase, a placement/graduate phrase or a team-size phrase — and often by only one
of them, so the model must combine cues. The hand-written test set (ml/data/test/m13.jsonl) was written
independently; synthetic rows never enter a test split."""

from __future__ import annotations

from . import common as C

FAMILIES = {
    "software": {
        "titles": [
            "Backend Engineer",
            "Frontend Developer",
            "Software Engineer",
            "Mobile Developer",
            "DevOps Engineer",
            "Full Stack Developer",
            "QA Engineer",
            "Platform Engineer",
            "Embedded Developer",
            "Site Reliability Engineer",
        ],
        "area": ["Engineering", "Platform", "Software Development"],
        "work": [
            "building web services in Go and Postgres",
            "writing React interfaces and tests",
            "maintaining CI pipelines and Kubernetes clusters",
            "shipping Kotlin and Swift mobile features",
            "designing REST APIs in Python and Django",
            "automating regression tests with Selenium",
            "writing C firmware for sensors",
            "reducing build times and flaky tests",
        ],
    },
    "data": {
        "titles": [
            "Data Analyst",
            "Data Scientist",
            "Data Engineer",
            "Analytics Engineer",
            "Machine Learning Engineer",
            "BI Developer",
            "Research Analyst",
            "Statistician",
        ],
        "area": ["Data", "Analytics", "Data Science"],
        "work": [
            "writing SQL reports and Tableau dashboards",
            "training forecasting models in Python",
            "building Spark pipelines and warehouse schemas",
            "modelling data in dbt",
            "running A/B tests and reporting results",
            "cleaning survey data in R",
            "deploying recommendation models",
            "building Power BI reports",
        ],
    },
    "design": {
        "titles": [
            "Product Designer",
            "UX Designer",
            "Graphic Designer",
            "UI Designer",
            "UX Researcher",
            "Visual Designer",
            "Motion Designer",
            "Brand Designer",
        ],
        "area": ["Design", "Brand", "Experience Design"],
        "work": [
            "designing mobile interfaces in Figma",
            "running usability studies",
            "creating campaign artwork and packaging",
            "maintaining a design system",
            "producing animated explainers",
            "prototyping flows and testing them with users",
        ],
    },
    "product": {
        "titles": [
            "Product Manager",
            "Product Owner",
            "Technical Program Manager",
            "Business Analyst",
            "Product Analyst",
            "Growth Product Manager",
        ],
        "area": ["Product", "Program Management"],
        "work": [
            "owning the roadmap and backlog",
            "writing user stories and acceptance criteria",
            "running discovery interviews and prioritising features",
            "coordinating releases between engineering and support",
            "defining pricing and packaging",
            "running onboarding experiments",
        ],
    },
    "marketing": {
        "titles": [
            "Marketing Manager",
            "Content Writer",
            "SEO Specialist",
            "Social Media Manager",
            "Brand Strategist",
            "Communications Officer",
            "Email Marketer",
            "PR Executive",
        ],
        "area": ["Marketing", "Communications", "Growth"],
        "work": [
            "running paid search and email campaigns",
            "writing blog posts and newsletters",
            "improving organic traffic",
            "growing social communities",
            "writing press releases and managing media",
            "planning events and campaigns",
        ],
    },
    "sales": {
        "titles": [
            "Account Executive",
            "Sales Development Representative",
            "Account Manager",
            "Business Development Manager",
            "Inside Sales Executive",
            "Customer Success Manager",
            "Sales Associate",
            "Key Account Manager",
        ],
        "area": ["Sales", "Customer Success", "Business Development"],
        "work": [
            "closing enterprise deals",
            "booking meetings through outbound calls",
            "retaining customers and growing accounts",
            "hitting monthly targets",
            "managing wholesale clients",
            "handling renewals and onboarding",
        ],
    },
    "finance": {
        "titles": [
            "Financial Analyst",
            "Accountant",
            "Management Accountant",
            "Credit Analyst",
            "Auditor",
            "Bookkeeper",
            "Investment Analyst",
            "Payroll Accountant",
        ],
        "area": ["Finance", "Accounting", "Treasury"],
        "work": [
            "preparing forecasts and board reporting",
            "handling payables and bank reconciliations",
            "running month-end close and budgeting",
            "assessing loan applications",
            "leading statutory audits",
            "building valuation models",
        ],
    },
    "operations": {
        "titles": [
            "Operations Manager",
            "Logistics Coordinator",
            "Supply Chain Planner",
            "Project Manager",
            "Administrative Assistant",
            "Procurement Specialist",
            "Quality Inspector",
            "Facilities Coordinator",
        ],
        "area": ["Operations", "Logistics", "Supply Chain"],
        "work": [
            "improving warehouse throughput",
            "scheduling deliveries and tracking shipments",
            "managing inventory and suppliers",
            "delivering projects on time and on budget",
            "managing diaries, travel and supplies",
            "negotiating supplier contracts",
            "auditing production lines against ISO standards",
        ],
    },
    "people": {
        "titles": [
            "HR Business Partner",
            "Recruiter",
            "HR Assistant",
            "Talent Acquisition Specialist",
            "Learning and Development Coordinator",
            "Payroll Administrator",
            "HR Advisor",
        ],
        "area": ["People", "HR", "Talent"],
        "work": [
            "advising managers on policy",
            "running full-cycle hiring",
            "maintaining employee records",
            "designing onboarding programmes",
            "processing pay runs and benefits",
            "screening CVs and scheduling interviews",
        ],
    },
    "healthcare": {
        "titles": [
            "Staff Nurse",
            "Physiotherapist",
            "Pharmacist",
            "Healthcare Assistant",
            "Radiographer",
            "Dental Hygienist",
            "Occupational Therapist",
            "Midwife",
        ],
        "area": ["Nursing", "Clinical Services", "Pharmacy"],
        "work": [
            "caring for patients on a surgical ward",
            "treating outpatients",
            "dispensing and advising patients",
            "supporting daily care and observations",
            "reporting on scans",
            "delivering preventive treatment",
        ],
    },
    "education": {
        "titles": [
            "Teacher",
            "Science Teacher",
            "Primary Teacher",
            "Lecturer",
            "Teaching Assistant",
            "Private Tutor",
            "Maths Teacher",
            "SEN Coordinator",
        ],
        "area": ["Department", "Year", "Teaching and Learning"],
        "work": [
            "planning practical lessons",
            "teaching phonics and early reading",
            "teaching undergraduate modules",
            "supporting reading groups",
            "preparing students for exams",
        ],
    },
    "other": {
        "titles": [
            "Barista",
            "Chef de Partie",
            "Electrician",
            "Paralegal",
            "Warehouse Operative",
            "Delivery Driver",
            "Legal Counsel",
            "Receptionist",
            "Mechanic",
        ],
        "area": ["Kitchen", "Restaurant", "Site", "Workshop"],
        "work": [
            "preparing menus and training juniors",
            "working in commercial installations",
            "drafting contracts and managing case files",
            "picking and packing orders accurately",
            "serving customers in a busy cafe",
            "servicing vehicles and diagnosing faults",
        ],
    },
}

WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
    10: "ten",
    11: "eleven",
    12: "twelve",
}

LEVELS = ["intern", "junior", "mid", "senior", "lead"]
PREFIX = {
    "intern": ["Intern", "Summer Intern", "Placement Student", "Work Experience", "Trainee Intern"],
    "junior": ["Junior", "Associate", "Graduate", "Entry-level", "Trainee", "Newly qualified"],
    "mid": ["", "", "", "Mid-level"],
    "senior": ["Senior", "Senior", "Sr.", "Staff", "Principal", "Consultant"],
    "lead": ["Lead", "Head of", "Director of", "Manager of", "Chief"],
}


def _years(level: str, r) -> str:
    if level == "intern":
        return r.choice(
            [
                "summer placement",
                "ten-week internship",
                "student placement year",
                "work experience placement",
                "internship alongside my degree",
            ]
        )
    if level == "junior":
        return r.choice(
            [
                "first role after university",
                "recent graduate",
                "one year of experience",
                "entry level and keen to learn",
                "under two years in the field",
                "supported by senior colleagues",
            ]
        )
    if level == "mid":
        n = r.randint(3, 5)
        return r.choice(
            [
                f"{n} years of experience",
                f"{WORDS[n]} years in the role",
                f"around {WORDS[n]} years hands-on",
                "independent and reliable on my own projects",
            ]
        )
    if level == "senior":
        n = r.randint(8, 14)
        return r.choice(
            [
                f"{n}+ years of experience",
                f"{WORDS[min(n, 12)]} years in the field",
                "over a decade of experience",
                "mentors junior colleagues and owns the hardest problems",
                "trusted to make technical and process decisions",
            ]
        )
    n = r.choice([4, 5, 6, 8, 10, 12, 15, 30])
    return r.choice(
        [
            f"managing a team of {n}",
            f"leading {n} people",
            "accountable for budget, hiring and results",
            f"responsible for strategy and a team of {n}",
            "sets direction for several teams",
        ]
    )


def _title(fam: dict, level: str, r) -> str:
    base = r.choice(fam["titles"])
    if level == "lead":
        form = r.choice(["head", "director", "manager", "lead", "base"])
        area = r.choice(fam["area"])
        return {
            "head": f"Head of {area}",
            "director": f"{area} Director",
            "manager": f"{area} Manager",
            "lead": f"Lead {base}",
            "base": f"{base} Team Lead",
        }[form]
    prefix = r.choice(PREFIX[level])
    if prefix.endswith("."):
        prefix = prefix
    return f"{prefix} {base}".strip()


def generate(n: int, seed: int = 41) -> list[dict]:
    r = C.rng(seed)
    fams = sorted(FAMILIES)
    rows = []
    for _ in range(n):
        family = r.choice(fams)
        level = r.choices(LEVELS, weights=[1, 2.3, 2.3, 2.3, 1.4])[0]
        fam = FAMILIES[family]
        title = _title(fam, level, r)
        work = r.choice(fam["work"])
        cue = _years(level, r)
        form = r.randrange(6)
        if form == 0:
            text = f"{title}. {cue[0].upper() + cue[1:]} {work}."
        elif form == 1:
            text = f"{title} with {cue}, {work}."
        elif form == 2:
            text = f"{title} {work}; {cue}."
        elif form == 3:  # no explicit title: the function is only implied by the work
            text = f"{work[0].upper() + work[1:]}, {cue}."
        elif form == 4:
            text = f"{cue[0].upper() + cue[1:]} {work}. {title}."
        else:
            text = f"{title} — {work}"
        if r.random() < 0.15:
            text = C.casing(text, r)
        if r.random() < 0.06:
            text = C.noisy(text, r, 0.05)
        rows.append(C.row(text, family=family, level=level, doc=f"role-{len(rows)}"))
    return rows
