"""M10 synthetic data: (job requirement, resume bullet) pairs labelled supports / does not support.

A small table of competencies, each with several ways a job description asks for it and several ways a resume
bullet shows it. Positives pair a requirement with a bullet from the same competency; negatives pair it with a
bullet from another competency — half chosen at random, half chosen because they share words with the requirement
(hard negatives), so surface overlap alone cannot separate the classes. The hand-written test set uses different
wording and different bullets."""

from __future__ import annotations

from . import common as C

CONCEPTS = {
    "team_lead": (
        [
            "Proven experience leading a team",
            "Line management of direct reports",
            "Able to supervise and motivate staff",
            "Experience running a small team day to day",
        ],
        [
            "Supervised a group of {n} analysts and set their weekly priorities",
            "Headed a department of {n} people, holding monthly reviews",
            "Managed {n} direct reports and handled their performance appraisals",
            "Took charge of the evening shift team, allocating tasks and covering absences",
        ],
    ),
    "mentoring": (
        [
            "Willingness to coach junior colleagues",
            "Experience mentoring graduates or apprentices",
            "Support the development of less experienced engineers",
        ],
        [
            "Coached {n} graduate hires through their first six months",
            "Paired with apprentices weekly and gave feedback on their work",
            "Guided new engineers through the codebase and reviewed their first changes",
            "Ran a buddy scheme that matched newcomers with experienced staff",
        ],
    ),
    "sql_data": (
        [
            "Strong SQL skills",
            "Comfortable querying large relational databases",
            "Experience extracting data with SQL for analysis",
        ],
        [
            "Wrote complex joins and window functions to extract monthly cohorts",
            "Queried a {n}-million row warehouse to answer ad hoc questions",
            "Built reusable SQL views that feed finance reports",
            "Tuned slow queries, cutting run time from minutes to seconds",
        ],
    ),
    "reporting": (
        [
            "Experience building dashboards and management reports",
            "Ability to turn data into clear reports for the business",
            "Familiar with BI tools such as Tableau or Power BI",
        ],
        [
            "Created a Power BI dashboard used by {n} regional managers",
            "Produced the monthly performance pack for the executive committee",
            "Automated the weekly KPI report that was previously compiled by hand",
            "Designed Tableau views showing revenue by product and region",
        ],
    ),
    "exec_comms": (
        [
            "Confident communicating with senior leadership",
            "Ability to brief executives clearly",
            "Strong stakeholder presentation skills",
        ],
        [
            "Briefed the leadership team each quarter on project risks and progress",
            "Gave a walkthrough of the strategy to the managing director and directors",
            "Summarised complex findings for non-technical executives in a one-page memo",
            "Spoke at the company all-hands about the roadmap",
        ],
    ),
    "process_improve": (
        [
            "Drive continuous improvement of processes",
            "Identify and remove inefficiencies",
            "Experience streamlining workflows to save time",
        ],
        [
            "Mapped the order-to-cash process and removed {n} redundant approval steps",
            "Introduced a checklist that cut rework on every release",
            "Simplified the booking workflow, saving the team {n} hours a week",
            "Replaced a manual spreadsheet routine with an automated check",
        ],
    ),
    "training": (
        [
            "Experience delivering training to staff",
            "Ability to run induction sessions for new employees",
            "Skilled at explaining systems to colleagues",
        ],
        [
            "Ran induction days for {n} new joiners every quarter",
            "Created and delivered a half-day course on the new CRM",
            "Showed colleagues how to use the booking system and answered their questions",
            "Held lunchtime sessions teaching spreadsheet shortcuts",
        ],
    ),
    "supplier_neg": (
        [
            "Experience dealing with vendors and negotiating prices",
            "Ability to manage supplier relationships and contracts",
            "Commercial awareness and negotiation skills",
        ],
        [
            "Renegotiated the packaging contract and secured a {n}% discount",
            "Compared quotes from four vendors and agreed better delivery terms",
            "Managed relationships with {n} key suppliers and reviewed their performance",
            "Agreed multi-year pricing with the main equipment provider",
        ],
    ),
    "project_mgmt": (
        [
            "Experience managing projects to deadlines and budgets",
            "Ability to plan and deliver projects on time",
            "Track record of project delivery",
        ],
        [
            "Planned and delivered the office relocation on schedule and under budget",
            "Ran a {n}-month implementation project with a team across three sites",
            "Tracked milestones, risks and spend for a programme worth £{n}k",
            "Delivered the new website on the agreed date with weekly status reports",
        ],
    ),
    "customer_service": (
        [
            "Excellent customer service skills",
            "Experience dealing with upset or difficult customers",
            "Comfortable answering customer queries",
        ],
        [
            "Calmly handled escalated complaints and turned unhappy guests into repeat visitors",
            "Answered up to {n} customer calls a day and logged each query",
            "Won praise in feedback surveys for patient, friendly service",
            "Resolved refund disputes face to face and by email",
        ],
    ),
    "tech_support": (
        [
            "Experience providing technical support",
            "First and second line IT support",
            "Troubleshooting hardware and software problems",
        ],
        [
            "Fixed laptop, software and account problems for {n} employees",
            "Set up new starters with computers, email and access",
            "Diagnosed network faults and restored connectivity",
            "Logged and solved helpdesk requests within agreed response times",
        ],
    ),
    "testing": (
        [
            "Experience writing automated tests",
            "Commitment to software quality and testing",
            "Familiar with test-driven development",
        ],
        [
            "Added regression tests to the CI pipeline, catching bugs before release",
            "Practised test-driven development on the payments service",
            "Raised test coverage across the API using pytest",
            "Built an end-to-end test suite that runs on every pull request",
        ],
    ),
    "software_build": (
        [
            "Experience developing web applications",
            "Ability to build and ship features end to end",
            "Proficiency in a modern programming language",
        ],
        [
            "Developed the customer portal front end in React and TypeScript",
            "Implemented a REST API in Django serving {n} thousand requests a day",
            "Shipped a new search feature from design through to production",
            "Built internal tools in Python that saved the team hours each week",
        ],
    ),
    "database_work": (
        [
            "Experience with database administration and migration",
            "Familiarity with ETL and data pipelines",
            "Comfortable moving and transforming large datasets",
        ],
        [
            "Moved the legacy customer database to PostgreSQL without losing records",
            "Built nightly ETL jobs loading {n} sources into the warehouse",
            "Administered backups, indexes and permissions for the production database",
            "Wrote scripts to transform and load historical records",
        ],
    ),
    "documentation": (
        [
            "Ability to write clear documentation",
            "Experience producing manuals and guides",
            "Strong written communication",
        ],
        [
            "Authored the API reference and how-to guides used by external developers",
            "Maintained the internal wiki and wrote step-by-step process notes",
            "Wrote the operating manual for the new equipment",
            "Produced clear changelogs and onboarding documents for each release",
        ],
    ),
    "user_research": (
        [
            "Experience carrying out user research",
            "Understand customer needs through interviews and surveys",
            "Ability to gather and synthesise user feedback",
        ],
        [
            "Ran {n} usability sessions and distilled the feedback into themes",
            "Surveyed {n} customers and presented their main frustrations",
            "Spoke with users about how they work and wrote up the insights",
            "Observed shoppers in store to learn why they abandoned baskets",
        ],
    ),
    "design": (
        [
            "Strong visual or interface design skills",
            "Experience designing user interfaces",
            "Portfolio of design work",
        ],
        [
            "Designed the app's navigation and screens in Sketch, then prototyped them",
            "Produced brand artwork and layouts for print and web",
            "Created wireframes and mock-ups for the new dashboard",
            "Redesigned the signup screens to be simpler and clearer",
        ],
    ),
    "marketing_content": (
        [
            "Experience creating marketing content",
            "Social media management skills",
            "Ability to grow an online audience",
        ],
        [
            "Wrote blog posts and newsletters that doubled monthly readers",
            "Managed the brand's Instagram and TikTok, posting {n} times a week",
            "Planned the content calendar and measured engagement",
            "Produced short videos that drew {n}k views",
        ],
    ),
    "sales_demo": (
        [
            "Experience demonstrating products to customers",
            "Strong consultative selling skills",
            "Ability to win new business",
        ],
        [
            "Showed the platform to prospects on live calls and closed {n} accounts",
            "Pitched our service to prospective buyers and handled objections",
            "Followed up leads, ran demos and signed new customers",
            "Built a pipeline of qualified opportunities from cold outreach",
        ],
    ),
    "events": (
        [
            "Experience organising events",
            "Ability to coordinate volunteers",
            "Strong logistics and planning for events",
        ],
        [
            "Planned a fundraising gala for {n} guests, from venue to catering",
            "Coordinated {n} volunteers across three stages at the festival",
            "Booked speakers, rooms and equipment for the annual conference",
            "Ran the school fair and managed the stalls and rota",
        ],
    ),
    "recruitment": (
        [
            "Experience recruiting and onboarding staff",
            "Ability to screen candidates and schedule interviews",
            "Familiar with applicant tracking systems",
        ],
        [
            "Screened CVs, interviewed candidates and made offers for {n} roles",
            "Posted adverts and arranged interview timetables",
            "Built the shift rota and found cover for sickness",
            "Hired seasonal staff and ran their induction",
        ],
    ),
    "finance_books": (
        [
            "Experience with bookkeeping and accounts",
            "Knowledge of VAT and tax returns",
            "Ability to prepare management accounts",
        ],
        [
            "Posted sales and purchase ledgers and reconciled the bank each month",
            "Filed VAT returns and corporation tax computations",
            "Prepared monthly management accounts for the directors",
            "Chased overdue invoices and updated the accounts system",
        ],
    ),
    "logistics": (
        [
            "Experience in warehouse or distribution operations",
            "Ability to coordinate shipments and deliveries",
            "Supply chain planning skills",
        ],
        [
            "Scheduled inbound and outbound loads for a distribution centre",
            "Tracked shipments from suppliers and chased delays",
            "Planned stock replenishment between depots",
            "Organised courier collections and customs paperwork",
        ],
    ),
    "teaching": (
        [
            "Experience teaching or tutoring",
            "Classroom teaching and lesson planning",
            "Ability to explain concepts to learners",
        ],
        [
            "Planned and taught science lessons to Year {n} classes",
            "Tutored students one to one and improved their exam grades",
            "Marked coursework and gave feedback to every pupil",
            "Led a reading intervention group for struggling learners",
        ],
    ),
    "healthcare": (
        [
            "Experience in a clinical or care setting",
            "Caring for patients and monitoring their condition",
            "Knowledge of personal care and safe handling",
        ],
        [
            "Cared for residents on a dementia unit, helping with meals and mobility",
            "Took patients' blood pressure and temperature and reported changes",
            "Assisted nurses with dressings and medication rounds",
            "Provided companionship and personal care to elderly clients",
        ],
    ),
    "hospitality": (
        [
            "Experience in a busy restaurant or bar",
            "Food preparation and kitchen hygiene",
            "Ability to work under pressure in hospitality",
        ],
        [
            "Prepared starters and desserts during the Friday dinner rush",
            "Served {n} tables a shift while keeping orders accurate",
            "Kept the kitchen clean and followed food safety checks",
            "Pulled pints and mixed cocktails at a high-volume bar",
        ],
    ),
    "admin_reception": (
        [
            "Reception and administrative experience",
            "Strong organisational and admin skills",
            "Ability to manage diaries and correspondence",
        ],
        [
            "Greeted guests, answered the phones and routed calls",
            "Kept the director's diary and arranged travel",
            "Filed paperwork, ordered supplies and sorted the post",
            "Booked rooms and refreshments for client meetings",
        ],
    ),
    "incident": (
        [
            "Experience handling production incidents",
            "Comfortable working on call",
            "Ability to stay calm and fix urgent outages",
        ],
        [
            "Was on call one week in {n} and resolved overnight alerts",
            "Coordinated engineers during a major outage and kept stakeholders updated",
            "Traced the cause of a service failure and restored it within the hour",
            "Wrote the incident timeline and follow-up actions",
        ],
    ),
    "data_cleaning": (
        [
            "Experience cleaning and validating data",
            "Attention to data quality",
            "Ability to deduplicate and standardise records",
        ],
        [
            "Removed {n} thousand duplicate contacts from the CRM",
            "Validated imports and corrected malformed dates and postcodes",
            "Wrote checks that flag missing or inconsistent fields",
            "Standardised product names across three systems",
        ],
    ),
    "experimentation": (
        [
            "Experience designing and analysing experiments",
            "Knowledge of A/B testing",
            "Data-driven approach to optimisation",
        ],
        [
            "Designed split tests on the landing page and read the results",
            "Compared two onboarding variants and chose the winner statistically",
            "Measured the effect of price changes with a controlled trial",
            "Reported uplift from each experiment to the product team",
        ],
    ),
    "analysis_insight": (
        [
            "Strong analytical skills",
            "Use data to understand trends and root causes",
            "Ability to derive insight from complex data",
        ],
        [
            "Examined sales by segment to find why revenue slipped in Q3",
            "Looked into the data behind rising returns and traced it to one supplier",
            "Built models of customer lifetime value to guide spending",
            "Explained a seasonal pattern that had puzzled finance",
        ],
    ),
    "inventory": (
        ["Experience with stock control", "Inventory management and counting", "Ability to reduce waste and shrinkage"],
        [
            "Counted and reconciled stock weekly, investigating variances",
            "Set reorder points that cut stock-outs by {n}%",
            "Rotated perishable goods to reduce spoilage",
            "Introduced barcode scanning to the stockroom",
        ],
    ),
    "grant_writing": (
        [
            "Experience writing funding applications",
            "Ability to write persuasive bids and proposals",
            "Knowledge of fundraising",
        ],
        [
            "Wrote the bid that won a £{n}k contract from the council",
            "Submitted applications to charitable trusts and tracked decisions",
            "Prepared tender responses with pricing and case studies",
            "Raised money through sponsorship letters and donor events",
        ],
    ),
    "agile": (
        [
            "Experience working in agile teams",
            "Scrum master or agile coaching experience",
            "Run sprint planning and retrospectives",
        ],
        [
            "Ran daily stand-ups, sprint planning and reviews for a team of {n}",
            "Kept the backlog groomed and prioritised with the product owner",
            "Led retrospectives and turned feedback into actions",
            "Coached the team on kanban boards and work-in-progress limits",
        ],
    ),
    "collaboration": (
        [
            "Collaborate with design and product teams",
            "Cross-functional working",
            "Work closely with engineers and stakeholders",
        ],
        [
            "Partnered with engineers and marketers on the product launch",
            "Joined planning sessions with design, sales and support",
            "Worked alongside the data team to define requirements",
            "Aligned several departments on a shared release plan",
        ],
    ),
}


def generate(n: int, seed: int = 83) -> list[dict]:
    r = C.rng(seed)
    names = sorted(CONCEPTS)
    all_bullets = [(k, b) for k in names for b in CONCEPTS[k][1]]

    def fill(text: str) -> str:
        return text.format(n=r.randint(3, 60), m=r.randint(2, 9))

    def words(t: str) -> set[str]:
        return {w for w in t.lower().replace(",", " ").split() if len(w) > 3}

    rows = []
    while len(rows) < n:
        k = r.choice(names)
        req = r.choice(CONCEPTS[k][0])
        if r.random() < 0.5:
            bullet_key, bullet = k, r.choice(CONCEPTS[k][1])
            label = "supports"
        else:
            if r.random() < 0.45:  # hard negative: another concept's bullet that shares words with the requirement
                scored = sorted(
                    ((len(words(req) & words(b)), j) for j, (kk, b) in enumerate(all_bullets) if kk != k), reverse=True
                )
                pick = all_bullets[scored[r.randrange(min(6, len(scored)))][1]]
            else:
                pick = r.choice([x for x in all_bullets if x[0] != k])
            bullet_key, bullet = pick
            label = "none"
        rows.append(
            C.row(req, bullet=fill(bullet), label=label, concept=k, bullet_concept=bullet_key, doc=f"ev-{len(rows)}")
        )
    return rows
