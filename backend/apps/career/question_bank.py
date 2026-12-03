"""Curated interview question bank used by the offline generator.

Questions are written the way a structured interviewer would ask them: one clear prompt,
a reason it is asked, and probing follow-ups. Every bank is plain data, so it can be reviewed
and extended without touching code. Categories match InterviewQuestion.category.
"""

from __future__ import annotations

import re

# (text, why, follow_ups)
Q = tuple[str, str, list[str]]

BEHAVIORAL: list[Q] = [
    (
        "Tell me about a time you had to learn something new quickly to deliver a piece of work.",
        "Tests learning agility.",
        ["How did you decide what to learn first?", "What would you do differently now?"],
    ),
    (
        "Describe a disagreement with a colleague. How did you handle it, and what was the result?",
        "Tests collaboration and conflict handling.",
        ["What did you understand about their view?", "Would you handle it the same way again?"],
    ),
    (
        "Tell me about a mistake you made at work. What did you change afterwards?",
        "Tests ownership and reflection.",
        ["How did you find out?", "What safeguard did you put in place?"],
    ),
    (
        "Describe a time you had to prioritise competing deadlines.",
        "Tests planning and judgement.",
        ["What did you decide not to do?", "How did you communicate the trade-off?"],
    ),
    (
        "Tell me about a piece of work you are proud of. What was your specific contribution?",
        "Tests impact and clarity about your own role.",
        ["What was the measurable outcome?", "What was the hardest part?"],
    ),
    (
        "Give an example of when you received critical feedback. How did you respond?",
        "Tests coachability.",
        ["What did you change as a result?", "How did you follow up with the person?"],
    ),
    (
        "Tell me about a time you led others without formal authority.",
        "Tests influence and leadership potential.",
        ["How did you get buy-in?", "What would you do if someone still resisted?"],
    ),
    (
        "Describe a time you worked with incomplete or ambiguous requirements.",
        "Tests comfort with ambiguity.",
        ["Which assumptions did you check first?", "How did you reduce the risk of being wrong?"],
    ),
    (
        "Tell me about a time you went beyond your job description to solve a problem.",
        "Tests initiative.",
        ["Why did you take it on?", "What was the outcome for the team?"],
    ),
    (
        "Describe a situation where you had to explain something complex to a non-expert.",
        "Tests communication.",
        ["How did you know they understood?", "What did you leave out, and why?"],
    ),
    (
        "Tell me about a time a project did not go to plan. How did you recover?",
        "Tests resilience and problem solving.",
        ["When did you first notice?", "What did you learn?"],
    ),
    (
        "Describe a time you had to influence a decision you disagreed with.",
        "Tests professional courage and respect for the outcome.",
        ["What evidence did you bring?", "How did you act once the decision was made?"],
    ),
]

SITUATIONAL: list[Q] = [
    (
        "Imagine you are asked to deliver a task by Friday and realise on Wednesday that it will take until Tuesday. What do you do?",
        "Tests early escalation and expectation setting.",
        ["Who do you tell first?", "What options would you bring with you?"],
    ),
    (
        "Suppose two senior colleagues give you conflicting instructions. How do you proceed?",
        "Tests judgement under competing priorities.",
        ["How do you avoid taking sides?", "When would you escalate?"],
    ),
    (
        "You discover a mistake in work that has already been delivered to a client or stakeholder. What are your first steps?",
        "Tests integrity and accountability.",
        ["How do you word the message?", "What do you do to prevent a repeat?"],
    ),
    (
        "You join a team and find processes you think are inefficient. How do you approach it?",
        "Tests change management and humility.",
        ["What would you do in your first month?", "How do you win trust first?"],
    ),
    (
        "A teammate is struggling and it is affecting the team's results. What would you do?",
        "Tests empathy and teamwork.",
        ["When would you involve the manager?", "How do you offer help without taking over?"],
    ),
]

MOTIVATION: list[Q] = [
    (
        "Why are you interested in this role, and why at this organisation?",
        "Tests motivation and research.",
        ["What do you hope to learn here?", "What would make you successful in your first six months?"],
    ),
    (
        "Where do you want your career to be in three to five years, and how does this role help?",
        "Tests direction and fit.",
        ["What skills do you want to build?", "What would make you stay?"],
    ),
    (
        "What kind of working environment helps you do your best work?",
        "Tests self-awareness and team fit.",
        ["Tell me about a time that environment was missing.", "How did you adapt?"],
    ),
]

CLOSING: list[Q] = [
    (
        "What questions do you have for us about the role, the team or how success is measured?",
        "Tests curiosity and preparation. Always have two or three ready.",
        [],
    ),
    (
        "Is there anything about your background we have not covered that you would like us to know?",
        "A chance to close with your strongest evidence.",
        [],
    ),
]

# Role families: keywords matched against the target role + required skills.
# Each family has technical/craft questions and role-specific scenario questions.
FAMILIES: dict[str, dict] = {
    "software": {
        "keywords": [
            "software",
            "developer",
            "engineer",
            "backend",
            "frontend",
            "full stack",
            "fullstack",
            "programmer",
            "devops",
            "sre",
            "mobile",
            "web",
        ],
        "technical": [
            (
                "Walk me through how you would design a service that must handle ten times today's traffic. Where does it break first?",
                "Tests system design and scaling judgement.",
                ["How would you find the bottleneck?", "What would you cache, and how would you invalidate it?"],
            ),
            (
                "How do you decide what to test, and what you are comfortable leaving untested?",
                "Tests engineering judgement on quality.",
                ["Tell me about a bug that slipped through. Why?", "How do you keep tests fast?"],
            ),
            (
                "Describe how you would debug a problem that only occurs in production.",
                "Tests diagnostic method.",
                ["What would you log or measure first?", "How do you avoid making it worse?"],
            ),
            (
                "What do you look for when reviewing someone else's code?",
                "Tests code quality standards and collaboration.",
                ["How do you give feedback on a design you dislike?", "When do you approve with comments?"],
            ),
            (
                "Explain a technical trade-off you made, such as speed against maintainability. What was your reasoning?",
                "Tests trade-off thinking.",
                ["Would you make the same choice today?", "How did you document the decision?"],
            ),
        ],
        "role": [
            (
                "You inherit a codebase with little documentation and no tests. How do you become productive and reduce risk?",
                "Tests approach to legacy systems.",
                ["What would you do in week one?", "How do you decide what to refactor?"],
            ),
            (
                "How do you keep a delivery pace while managing technical debt?",
                "Tests balance of speed and sustainability.",
                ["How do you make debt visible to non-engineers?"],
            ),
        ],
    },
    "data": {
        "keywords": [
            "data",
            "analyst",
            "analytics",
            "scientist",
            "machine learning",
            "ml ",
            "bi ",
            "business intelligence",
            "statistic",
        ],
        "technical": [
            (
                "A key metric dropped 15% overnight. How do you work out whether it is real?",
                "Tests analytical method and data scepticism.",
                ["Which data-quality checks come first?", "How do you segment to find the cause?"],
            ),
            (
                "Describe how you would explain a statistical result to a stakeholder who is not technical.",
                "Tests communication of uncertainty.",
                ["How do you present confidence or caveats?", "What would you leave out?"],
            ),
            (
                "Tell me about an analysis that changed a decision. How did you frame the question and the answer?",
                "Tests business impact.",
                ["How did you measure the effect afterwards?"],
            ),
            (
                "How do you decide whether a model or a simple rule is the right solution?",
                "Tests pragmatism and problem framing.",
                ["How would you evaluate it?", "What are the costs of being wrong?"],
            ),
            (
                "Walk me through cleaning a messy dataset. How do you decide what to drop, fix or flag?",
                "Tests data hygiene and documentation.",
                ["How do you keep the work reproducible?"],
            ),
        ],
        "role": [
            (
                "Stakeholders keep asking for ad-hoc reports. How would you manage demand and still add value?",
                "Tests prioritisation and self-serve thinking.",
                ["What would you automate first?"],
            ),
            (
                "How do you make sure a dashboard is used rather than admired?",
                "Tests product thinking for analytics.",
                ["How do you gather feedback on it?"],
            ),
        ],
    },
    "product": {
        "keywords": ["product manager", "product owner", "product", "program manager", "programme manager", "scrum"],
        "technical": [
            (
                "How do you decide what not to build?",
                "Tests prioritisation discipline.",
                ["Which framework or evidence do you use?", "How do you say no to a senior stakeholder?"],
            ),
            (
                "Walk me through taking a product idea from problem to launch.",
                "Tests end-to-end product thinking.",
                ["How did you validate demand?", "Which metrics defined success?"],
            ),
            (
                "Tell me about a launch that underperformed. What did you learn?",
                "Tests reflection and iteration.",
                ["What signal told you first?", "What did you change?"],
            ),
            (
                "How do you work with engineers when scope and timeline conflict?",
                "Tests partnership with delivery teams.",
                ["What do you offer up first?"],
            ),
        ],
        "role": [
            (
                "Two customers ask for contradictory features. How do you decide?",
                "Tests customer insight and judgement.",
                ["What data would settle it?"],
            ),
        ],
    },
    "design": {
        "keywords": ["designer", "design", "ux", "ui ", "user experience", "creative"],
        "technical": [
            (
                "Walk me through a project where research changed your design direction.",
                "Tests user-centred process.",
                ["How did you recruit participants?", "What did you stop doing?"],
            ),
            (
                "How do you handle feedback from stakeholders who have strong opinions about visual details?",
                "Tests rationale and collaboration.",
                ["How do you tie decisions back to user evidence?"],
            ),
            (
                "How do you measure whether a design is working after release?",
                "Tests outcome orientation.",
                ["Which metrics or signals do you use?"],
            ),
            (
                "How do you consider accessibility from the start of a project?",
                "Tests inclusive design practice.",
                ["Give an example of a fix you made."],
            ),
        ],
        "role": [
            (
                "How do you decide how much fidelity a design needs at each stage?",
                "Tests pragmatism and efficiency.",
                [],
            ),
        ],
    },
    "marketing": {
        "keywords": ["marketing", "seo", "content", "brand", "growth", "social media", "campaign", "communications"],
        "technical": [
            (
                "Describe a campaign you ran end to end. How did you define the audience, the message and the success metrics?",
                "Tests campaign planning and measurement.",
                ["What did you test first?", "What would you change?"],
            ),
            (
                "A channel's results have plateaued. How do you decide whether to optimise it or move budget?",
                "Tests analytical, budget-conscious thinking.",
                ["Which numbers drive that decision?"],
            ),
            (
                "How do you tell whether content is working beyond page views?",
                "Tests metric selection.",
                ["What would you report to leadership?"],
            ),
            (
                "How do you keep brand voice consistent across several writers or channels?",
                "Tests process and quality control.",
                [],
            ),
        ],
        "role": [
            (
                "You have a small budget and a launch in six weeks. How do you plan the activity?",
                "Tests prioritisation under constraints.",
                ["What would you drop first?"],
            ),
        ],
    },
    "sales": {
        "keywords": [
            "sales",
            "account executive",
            "business development",
            "account manager",
            "customer success",
            "partnership",
        ],
        "technical": [
            (
                "Walk me through your process from first contact to a closed deal.",
                "Tests structured selling.",
                ["Where do deals most often stall?", "How do you qualify?"],
            ),
            (
                "Tell me about a deal you lost. What would you do differently?",
                "Tests honesty and learning.",
                ["What did the customer say?"],
            ),
            (
                "How do you handle an objection about price?",
                "Tests value selling.",
                ["How do you protect the relationship?"],
            ),
            (
                "How do you plan and prioritise your pipeline in a typical week?",
                "Tests discipline and forecasting.",
                ["Which metrics do you check daily?"],
            ),
        ],
        "role": [
            (
                "A long-standing customer says they are considering a competitor. What do you do?",
                "Tests retention and consultative skills.",
                ["Who do you involve internally?"],
            ),
        ],
    },
    "finance": {
        "keywords": [
            "finance",
            "financial",
            "accountant",
            "accounting",
            "audit",
            "controller",
            "treasury",
            "banking",
            "investment",
            "fp&a",
            "tax",
        ],
        "technical": [
            (
                "Walk me through how you would build a forecast and how you test its assumptions.",
                "Tests modelling discipline.",
                ["Which assumptions are most sensitive?", "How do you present uncertainty?"],
            ),
            (
                "Describe a time you found an error or inconsistency in financial data. What did you do?",
                "Tests accuracy and integrity.",
                ["How did you report it?", "What control did you add?"],
            ),
            (
                "How do you explain a variance to a non-finance manager?",
                "Tests business partnering.",
                ["How do you decide what is material?"],
            ),
            ("How do you prioritise during a month-end or audit crunch?", "Tests planning under pressure.", []),
        ],
        "role": [
            (
                "A budget owner pushes back on a cut you recommend. How do you handle it?",
                "Tests influence with evidence.",
                [],
            ),
        ],
    },
    "hr": {
        "keywords": [
            "human resources",
            "hr ",
            "recruit",
            "talent",
            "people operations",
            "people partner",
            "learning and development",
        ],
        "technical": [
            (
                "Describe how you would run a fair, structured hiring process for a new role.",
                "Tests process fairness and rigour.",
                ["How do you reduce bias?", "How do you measure quality of hire?"],
            ),
            (
                "Tell me about a sensitive employee-relations matter you handled. What principles guided you?",
                "Tests judgement and confidentiality.",
                ["What did you document?"],
            ),
            (
                "How do you tell whether an engagement or retention initiative is working?",
                "Tests evidence-based people practice.",
                [],
            ),
        ],
        "role": [
            (
                "A manager wants to dismiss someone without proper documentation. What do you do?",
                "Tests compliance and coaching of managers.",
                [],
            ),
        ],
    },
    "operations": {
        "keywords": [
            "operations",
            "supply chain",
            "logistics",
            "procurement",
            "project manager",
            "project coordinator",
            "administrator",
            "coordinator",
            "manager",
        ],
        "technical": [
            (
                "Tell me about a process you improved. How did you find the problem and measure the result?",
                "Tests continuous-improvement thinking.",
                ["What was the baseline?", "How did you get people to adopt it?"],
            ),
            (
                "How do you plan a project with several dependencies and a fixed deadline?",
                "Tests planning and risk management.",
                ["How do you track risk?", "What do you do when a dependency slips?"],
            ),
            (
                "Describe how you manage a budget or resources that are tighter than you would like.",
                "Tests resourcefulness.",
                [],
            ),
            ("How do you keep stakeholders informed without overwhelming them?", "Tests communication cadence.", []),
        ],
        "role": [
            (
                "A supplier or partner misses a critical deadline. What do you do in the first 24 hours?",
                "Tests crisis response.",
                ["How do you protect the customer?"],
            ),
        ],
    },
    "healthcare": {
        "keywords": [
            "nurse",
            "nursing",
            "clinical",
            "healthcare",
            "health care",
            "medical",
            "patient",
            "pharmac",
            "therapist",
        ],
        "technical": [
            (
                "Tell me about a time you had to prioritise several patients or tasks at once. How did you decide?",
                "Tests clinical prioritisation.",
                ["What did you escalate?", "How did you communicate hand-over?"],
            ),
            (
                "Describe a time you noticed a safety concern. What did you do?",
                "Tests safety culture and speaking up.",
                ["Who did you tell, and when?"],
            ),
            (
                "How do you communicate difficult information to a patient or family?",
                "Tests empathy and clarity.",
                ["How do you check understanding?"],
            ),
        ],
        "role": [
            ("How do you stay current with guidelines and practice standards?", "Tests professional development.", []),
        ],
    },
    "support": {
        "keywords": [
            "customer support",
            "customer service",
            "support",
            "help desk",
            "service desk",
            "call centre",
            "call center",
        ],
        "technical": [
            (
                "Describe a difficult customer interaction. How did you de-escalate it?",
                "Tests composure and empathy.",
                ["What did you say first?", "What was the outcome?"],
            ),
            (
                "How do you decide when to escalate an issue and when to resolve it yourself?",
                "Tests ownership and judgement.",
                [],
            ),
            ("How do you turn repeated customer complaints into a fix?", "Tests feedback loops.", []),
        ],
        "role": [
            ("You are handling a queue with a long backlog. How do you prioritise?", "Tests triage.", []),
        ],
    },
    "education": {
        "keywords": ["teacher", "teaching", "lecturer", "tutor", "instructor", "education", "trainer"],
        "technical": [
            (
                "Describe how you plan a lesson or session for learners with mixed ability.",
                "Tests differentiation and planning.",
                ["How do you check learning during the session?"],
            ),
            (
                "Tell me about a learner who was struggling. What did you change?",
                "Tests responsiveness.",
                ["How did you measure progress?"],
            ),
            (
                "How do you manage a disruptive group while keeping the session productive?",
                "Tests classroom management.",
                [],
            ),
        ],
        "role": [],
    },
}

GENERIC_TECHNICAL: list[Q] = [
    (
        "Tell me about the most technically or professionally demanding problem you have solved. How did you approach it?",
        "Tests problem solving.",
        ["What options did you reject?", "How did you know it worked?"],
    ),
    (
        "How do you make sure your work is accurate before you hand it over?",
        "Tests quality habits.",
        ["Tell me about a time a check caught something."],
    ),
]

SKILL_QUESTIONS = [
    (
        "Walk me through a time you used {skill}. What problem were you solving and what trade-offs did you make?",
        "The job description lists {skill}.",
        ["What would you do differently with {skill} next time?"],
    ),
    (
        "How would you assess your depth in {skill}, and what is the hardest problem you have solved with it?",
        "Interviewers often probe the depth of a listed skill.",
        ["How did you learn it?", "What are its limits?"],
    ),
    (
        "If a colleague who is new to {skill} asked for advice, what would you tell them first?",
        "Tests understanding well enough to teach.",
        ["What mistakes do beginners make?"],
    ),
]

SENIOR = re.compile(r"\b(senior|lead|principal|staff|head|director|manager|architect)\b", re.I)
JUNIOR = re.compile(r"\b(junior|graduate|intern|trainee|entry|associate|apprentice)\b", re.I)

LEADERSHIP: list[Q] = [
    (
        "How do you develop and give feedback to people on your team?",
        "Tests people leadership.",
        ["Tell me about someone whose performance improved because of you."],
    ),
    (
        "Tell me about a decision you made that was unpopular. How did you carry the team with you?",
        "Tests leadership under disagreement.",
        [],
    ),
]
JUNIOR_EXTRA: list[Q] = [
    (
        "What have you learned from your studies or early experience that you expect to use in this role?",
        "Tests readiness and reflection for early-career candidates.",
        ["What would you like to learn next?"],
    ),
]


def detect_family(role: str, skills: list[str]) -> str | None:
    """Best-matching role family for a role title and skills; the title counts for more than skills."""
    title = f" {role.lower()} "
    blob = " ".join(skills).lower()
    best, best_score = None, 0
    for name, fam in FAMILIES.items():
        score = sum(3 for k in fam["keywords"] if k in title) + sum(1 for k in fam["keywords"] if k in blob)
        if score > best_score:
            best, best_score = name, score
    return best


def seniority(role: str) -> str:
    if SENIOR.search(role or ""):
        return "senior"
    if JUNIOR.search(role or ""):
        return "junior"
    return "mid"
