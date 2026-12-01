"""Example resumes for common professions.

These are illustrative, clearly-labelled starting points: when a user creates a
resume from one, their own name and email replace the example's and contact
details are cleared, so fictional details are never exported by accident.
Every example passes content.normalize_content (enforced by tests).
"""

from __future__ import annotations

import copy

from . import content as C


def _personal(name, headline, location, links=()):
    return {
        **C.default_personal(name, f"{name.split()[0].lower()}@example.com"),
        "headline": headline,
        "phone": "+1 555 010 0000",
        "location": location,
        "links": [{"label": label, "url": url} for label, url in links],
    }


def _summary(text):
    return {"type": "summary", "title": "Professional Summary", "data": {"text": text}}


def _skills(**groups):
    return {
        "type": "skills",
        "title": "Skills",
        "data": {
            "groups": [
                {"id": f"g{i}", "name": name.replace("_", " ").title(), "skills": skills}
                for i, (name, skills) in enumerate(groups.items())
            ]
        },
    }


def _jobs(*entries, title="Experience", stype="experience"):
    items = []
    for i, (role, org, loc, start, end, bullets) in enumerate(entries):
        items.append(
            {
                "id": f"{stype[:2]}{i}",
                "role": role,
                "organization": org,
                "location": loc,
                "start": start,
                "end": "" if end == "Present" else end,
                "current": end == "Present",
                "bullets": list(bullets),
            }
        )
    return {"type": stype, "title": title, "data": {"items": items}}


def _education(*entries):
    return {
        "type": "education",
        "title": "Education",
        "data": {
            "items": [
                {
                    "id": f"ed{i}",
                    "degree": degree,
                    "field": field,
                    "institution": inst,
                    "location": "",
                    "start": start,
                    "end": end,
                    "grade": grade,
                    "details": details,
                }
                for i, (degree, field, inst, start, end, grade, details) in enumerate(entries)
            ]
        },
    }


def _projects(*entries):
    return {
        "type": "projects",
        "title": "Projects",
        "data": {
            "items": [
                {
                    "id": f"pr{i}",
                    "name": name,
                    "role": role,
                    "tools": list(tools),
                    "link": "",
                    "start": "",
                    "end": "",
                    "current": False,
                    "bullets": list(bullets),
                }
                for i, (name, role, tools, bullets) in enumerate(entries)
            ]
        },
    }


def _certs(*entries):
    return {
        "type": "certifications",
        "title": "Certifications",
        "data": {
            "items": [
                {"id": f"c{i}", "name": n, "issuer": iss, "date": d, "credential_id": "", "link": ""}
                for i, (n, iss, d) in enumerate(entries)
            ]
        },
    }


def _languages(*pairs):
    return {
        "type": "languages",
        "title": "Languages",
        "data": {"items": [{"id": f"l{i}", "language": a, "proficiency": b} for i, (a, b) in enumerate(pairs)]},
    }


def _awards(*entries):
    return {
        "type": "awards",
        "title": "Awards",
        "data": {
            "items": [
                {"id": f"a{i}", "title": t, "organization": o, "date": d, "description": desc}
                for i, (t, o, d, desc) in enumerate(entries)
            ]
        },
    }


EXAMPLES = [
    {
        "slug": "software-engineer",
        "profession": "Software Engineer",
        "field": "Technology",
        "template": "meridian",
        "personal": _personal(
            "Maya Chen",
            "Backend Software Engineer",
            "Seattle, WA",
            [("GitHub", "https://github.com/example"), ("LinkedIn", "https://linkedin.com/in/example")],
        ),
        "sections": [
            _summary(
                "Backend engineer with five years building reliable APIs and data pipelines in Python and Go. "
                "Known for turning slow, fragile services into well-tested systems with clear ownership and "
                "measurable latency and cost improvements."
            ),
            _jobs(
                (
                    "Senior Software Engineer",
                    "Northwind Logistics",
                    "Seattle, WA",
                    "Mar 2022",
                    "Present",
                    [
                        "Led the redesign of the shipment-tracking API, cutting p95 latency from 820 ms to 140 ms",
                        "Introduced contract tests and canary releases, reducing production incidents by 40%",
                        "Mentored four engineers and ran the team's weekly design review",
                    ],
                ),
                (
                    "Software Engineer",
                    "Brightline Health",
                    "Remote",
                    "Jun 2019",
                    "Feb 2022",
                    [
                        "Built an event ingestion service in Go processing 30M events per day",
                        "Migrated batch reports from cron jobs to Airflow, saving 12 engineer-hours a week",
                    ],
                ),
            ),
            _skills(
                languages=["Python", "Go", "SQL", "TypeScript"],
                platforms=["PostgreSQL", "Kafka", "AWS", "Docker", "Kubernetes", "Terraform"],
            ),
            _education(("BSc", "Computer Science", "University of Washington", "2015", "2019", "", "")),
            _certs(("AWS Certified Developer – Associate", "Amazon Web Services", "Apr 2023")),
        ],
    },
    {
        "slug": "product-manager",
        "profession": "Product Manager",
        "field": "Technology",
        "template": "ledger",
        "personal": _personal(
            "Daniel Okafor",
            "Senior Product Manager · B2B SaaS",
            "London, UK",
            [("LinkedIn", "https://linkedin.com/in/example")],
        ),
        "sections": [
            _summary(
                "Product manager with seven years in B2B SaaS, owning roadmaps from discovery to launch. "
                "Combines customer research with experimentation to ship features that move retention and revenue."
            ),
            _jobs(
                (
                    "Senior Product Manager",
                    "Ledgerly",
                    "London, UK",
                    "Jan 2021",
                    "Present",
                    [
                        "Owned the invoicing roadmap for 9,000 SMB customers; grew paid conversion from 3.1% to 4.6%",
                        "Ran 30+ A/B tests with design and data partners, shipping 11 winning variants",
                        "Defined a self-serve onboarding flow that cut time-to-first-invoice from 4 days to 1",
                    ],
                ),
                (
                    "Product Manager",
                    "Fieldwise",
                    "London, UK",
                    "Aug 2017",
                    "Dec 2020",
                    [
                        "Launched a mobile scheduling app adopted by 1,200 field teams in its first year",
                        "Introduced quarterly customer advisory boards that shaped the annual roadmap",
                    ],
                ),
            ),
            _skills(
                product=["Roadmapping", "User research", "A/B testing", "Pricing", "PRDs"],
                tools=["Amplitude", "SQL", "Figma", "Jira"],
            ),
            _education(("MSc", "Management", "London School of Economics", "2016", "2017", "Merit", "")),
        ],
    },
    {
        "slug": "data-analyst",
        "profession": "Data Analyst",
        "field": "Data",
        "template": "clarity",
        "personal": _personal(
            "Priya Raman",
            "Data Analyst",
            "Bengaluru, India",
            [("Portfolio", "https://example.com/portfolio")],
        ),
        "sections": [
            _summary(
                "Data analyst who turns messy operational data into dashboards and decisions. Experienced with SQL, "
                "Python and Power BI across retail and fintech, with a focus on clear definitions and trustworthy metrics."
            ),
            _jobs(
                (
                    "Data Analyst",
                    "Kirana Mart",
                    "Bengaluru, India",
                    "Jul 2022",
                    "Present",
                    [
                        "Built a demand dashboard used by 40 store managers, reducing stock-outs by 18%",
                        "Automated weekly sales reporting in Python, saving 6 hours of manual work per week",
                        "Defined a single 'active customer' metric adopted across marketing and finance",
                    ],
                ),
            ),
            _projects(
                (
                    "Loan Default Risk Model",
                    "Solo project",
                    ["Python", "scikit-learn", "pandas"],
                    ["Trained a gradient-boosted model on 120k records; documented features and fairness checks"],
                ),
            ),
            _skills(
                analysis=["SQL", "Python", "pandas", "Statistics", "A/B testing"],
                visualisation=["Power BI", "Tableau", "Excel"],
            ),
            _education(("BTech", "Information Technology", "PES University", "2018", "2022", "8.6 CGPA", "")),
            _certs(("Google Data Analytics Certificate", "Google", "Jan 2022")),
        ],
    },
    {
        "slug": "registered-nurse",
        "profession": "Registered Nurse",
        "field": "Healthcare",
        "template": "plainview",
        "personal": _personal("Grace Mitchell", "Registered Nurse (RN), BSN", "Austin, TX"),
        "sections": [
            _summary(
                "Compassionate registered nurse with six years of acute-care experience in medical-surgical and "
                "telemetry units. Trusted for calm patient education, accurate charting and mentoring new graduates."
            ),
            _jobs(
                (
                    "Registered Nurse – Telemetry",
                    "St. Agnes Medical Center",
                    "Austin, TX",
                    "May 2021",
                    "Present",
                    [
                        "Care for 4–5 cardiac telemetry patients per shift, monitoring rhythms and escalating changes",
                        "Precepted 9 new-graduate nurses through their 12-week orientation",
                        "Co-led a falls-prevention initiative that reduced unit falls by 25% in one year",
                    ],
                ),
                (
                    "Registered Nurse – Med-Surg",
                    "Hill Country Hospital",
                    "Austin, TX",
                    "Jun 2018",
                    "Apr 2021",
                    [
                        "Delivered post-operative care and discharge teaching for a 32-bed surgical unit",
                        "Served on the shared-governance council for documentation quality",
                    ],
                ),
            ),
            _education(("Bachelor of Science in Nursing", "", "University of Texas at Austin", "2014", "2018", "", "")),
            _certs(
                ("Registered Nurse License – Texas", "Texas Board of Nursing", "Jun 2018"),
                ("Basic Life Support (BLS)", "American Heart Association", "Jan 2025"),
                ("Advanced Cardiac Life Support (ACLS)", "American Heart Association", "Jan 2025"),
            ),
            _skills(clinical=["Telemetry monitoring", "IV therapy", "Wound care", "Patient education", "Epic EHR"]),
        ],
    },
    {
        "slug": "marketing-manager",
        "profession": "Marketing Manager",
        "field": "Marketing",
        "template": "canvas",
        "personal": _personal(
            "Lucas Moreau",
            "Growth Marketing Manager",
            "Toronto, Canada",
            [("LinkedIn", "https://linkedin.com/in/example")],
        ),
        "sections": [
            _summary(
                "Growth marketer with eight years leading paid, lifecycle and content programmes for consumer brands. "
                "Builds lean, test-driven teams and reports on revenue, not vanity metrics."
            ),
            _jobs(
                (
                    "Growth Marketing Manager",
                    "Maple & Oak",
                    "Toronto, Canada",
                    "Feb 2021",
                    "Present",
                    [
                        "Grew e-commerce revenue 62% year over year while holding blended CAC flat",
                        "Rebuilt email lifecycle flows, lifting repeat-purchase rate from 21% to 29%",
                        "Managed a $1.8M annual paid-media budget across Meta, Google and TikTok",
                    ],
                ),
                (
                    "Digital Marketing Specialist",
                    "Northbound Outfitters",
                    "Toronto, Canada",
                    "Jun 2017",
                    "Jan 2021",
                    ["Launched the brand's first influencer programme, generating 4,000 tracked sales in year one"],
                ),
            ),
            _skills(
                channels=["Paid social", "SEM", "Lifecycle email", "SEO", "Content strategy"],
                tools=["GA4", "Klaviyo", "HubSpot", "Looker Studio"],
            ),
            _education(("BCom", "Marketing", "Toronto Metropolitan University", "2013", "2017", "", "")),
            _awards(("Marketing Team of the Year", "Canadian Retail Awards", "2023", "")),
        ],
    },
    {
        "slug": "graphic-designer",
        "profession": "Graphic Designer",
        "field": "Design",
        "template": "folio",
        "personal": _personal(
            "Sofia Alvarez",
            "Brand & Visual Designer",
            "Barcelona, Spain",
            [("Portfolio", "https://example.com/work"), ("Behance", "https://behance.net/example")],
        ),
        "sections": [
            _summary(
                "Visual designer with six years creating brand identities, campaigns and packaging for food, "
                "hospitality and cultural clients. Strong in typography and in presenting ideas clearly to clients."
            ),
            _jobs(
                (
                    "Senior Designer",
                    "Estudio Norte",
                    "Barcelona, Spain",
                    "Sep 2021",
                    "Present",
                    [
                        "Led identity projects for 14 clients, from research and concepts to brand guidelines",
                        "Designed a packaging range that helped a client enter 300 new retail stores",
                        "Set up a shared component library that halved production time for social assets",
                    ],
                ),
            ),
            _projects(
                (
                    "Festival Identity – Sónar Off",
                    "Lead designer",
                    ["Illustrator", "After Effects"],
                    ["Created a modular type-driven identity applied across 120 posters and motion pieces"],
                ),
            ),
            _skills(
                design=["Brand identity", "Typography", "Packaging", "Art direction"],
                tools=["Figma", "Illustrator", "InDesign", "After Effects"],
            ),
            _education(("BA", "Graphic Design", "Elisava School of Design", "2014", "2018", "", "")),
            _languages(("Spanish", "Native"), ("English", "Fluent"), ("Catalan", "Native")),
        ],
    },
    {
        "slug": "teacher",
        "profession": "Teacher",
        "field": "Education",
        "template": "summit",
        "personal": _personal("Ethan Brooks", "Secondary Mathematics Teacher", "Manchester, UK"),
        "sections": [
            _summary(
                "Qualified mathematics teacher with seven years at secondary level. Raises attainment through clear "
                "explanations, frequent low-stakes assessment and strong relationships with students and families."
            ),
            _jobs(
                (
                    "Teacher of Mathematics & KS4 Coordinator",
                    "Oakfield Academy",
                    "Manchester, UK",
                    "Sep 2020",
                    "Present",
                    [
                        "Raised the share of students achieving grade 5+ in GCSE Maths from 48% to 61% over three years",
                        "Coordinate the Year 10–11 curriculum and intervention programme for 240 students",
                        "Lead CPD sessions on retrieval practice for the department",
                    ],
                ),
                (
                    "Teacher of Mathematics",
                    "Riverside High School",
                    "Salford, UK",
                    "Sep 2017",
                    "Aug 2020",
                    ["Taught KS3–KS5, including A-level Further Maths, and ran the school's maths challenge club"],
                ),
            ),
            _education(
                ("PGCE", "Secondary Mathematics", "University of Manchester", "2016", "2017", "QTS", ""),
                ("BSc", "Mathematics", "University of Leeds", "2013", "2016", "2:1", ""),
            ),
            _skills(
                teaching=["Curriculum design", "Assessment", "Differentiation", "Behaviour management", "Data tracking"]
            ),
        ],
    },
    {
        "slug": "sales-executive",
        "profession": "Account Executive",
        "field": "Sales",
        "template": "atlas",
        "personal": _personal(
            "Olivia Bennett",
            "Enterprise Account Executive",
            "Chicago, IL",
            [("LinkedIn", "https://linkedin.com/in/example")],
        ),
        "sections": [
            _summary(
                "Quota-carrying account executive with a record of closing six-figure SaaS deals in manufacturing "
                "and logistics. Consultative, process-driven and comfortable with long, multi-stakeholder cycles."
            ),
            _jobs(
                (
                    "Enterprise Account Executive",
                    "Assembly Cloud",
                    "Chicago, IL",
                    "Apr 2021",
                    "Present",
                    [
                        "Closed $3.2M in new ARR in 2024, finishing at 128% of quota",
                        "Landed the company's largest customer to date, a $540K multi-year agreement",
                        "Built a MEDDICC-based qualification template adopted by the regional team",
                    ],
                ),
                (
                    "Account Executive",
                    "Routewise",
                    "Chicago, IL",
                    "Jan 2018",
                    "Mar 2021",
                    ["Exceeded quota for 11 of 13 quarters selling to mid-market logistics firms"],
                ),
            ),
            _skills(sales=["Enterprise sales", "MEDDICC", "Negotiation", "Forecasting", "Salesforce"]),
            _education(("BA", "Economics", "University of Illinois", "2013", "2017", "", "")),
            _awards(("President's Club", "Assembly Cloud", "2024", "Top 5% of global sales team")),
        ],
    },
    {
        "slug": "graduate",
        "profession": "Graduate / Intern",
        "field": "Early career",
        "template": "launch",
        "personal": _personal(
            "Arjun Mehta",
            "Computer Science Graduate",
            "Pune, India",
            [("GitHub", "https://github.com/example")],
        ),
        "sections": [
            _summary(
                "Recent computer science graduate with internship experience in web development and a strong record "
                "of shipping projects. Looking for a junior full-stack role where I can learn from an experienced team."
            ),
            _education(
                (
                    "BE",
                    "Computer Engineering",
                    "Savitribai Phule Pune University",
                    "2021",
                    "2025",
                    "8.9 CGPA",
                    "Coursework: Data Structures, Databases, Operating Systems, Computer Networks",
                )
            ),
            _skills(
                languages=["JavaScript", "Python", "Java", "SQL"], frameworks=["React", "Node.js", "Django", "Git"]
            ),
            _projects(
                (
                    "Campus Events App",
                    "Team lead (4 people)",
                    ["React", "Node.js", "MongoDB"],
                    [
                        "Built an events platform used by 1,500 students across 30 clubs",
                        "Designed the REST API and set up CI with GitHub Actions",
                    ],
                ),
            ),
            _jobs(
                (
                    "Software Development Intern",
                    "Finch Labs",
                    "Pune, India",
                    "Jun 2024",
                    "Aug 2024",
                    ["Added search and filters to an internal admin tool, used daily by 20 support staff"],
                ),
                title="Internships",
            ),
            _awards(("Smart India Hackathon – Finalist", "Government of India", "2023", "")),
        ],
    },
]
EXAMPLES_BY_SLUG = {e["slug"]: e for e in EXAMPLES}


def example_content(slug: str) -> dict | None:
    spec = EXAMPLES_BY_SLUG.get(slug)
    if spec is None:
        return None
    sections = [{"key": f"{slug[:8]}-{i}", "visible": True, **copy.deepcopy(s)} for i, s in enumerate(spec["sections"])]
    return C.normalize_content({"personal": copy.deepcopy(spec["personal"]), "sections": sections})


def public_examples() -> list[dict]:
    return [
        {
            "slug": e["slug"],
            "profession": e["profession"],
            "field": e["field"],
            "template": e["template"],
            "content": example_content(e["slug"]),
        }
        for e in EXAMPLES
    ]
