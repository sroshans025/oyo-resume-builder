"""M12 synthetic data: interview-answer sentences labelled specific | vague | filler.

Rubric (also in docs/ML_LABELLING.md):
  specific – names what was done, used, changed or measured (concrete action + object, tool, person, duration or result)
  vague    – a generic claim, self-description or opinion with no checkable detail (may still contain a number or a name)
  filler   – hesitation or hedging with little or no content ("um, so basically, like, stuff")
The hand-written test set was authored independently of these templates."""

from __future__ import annotations

from . import common as C

PAST = [
    "rebuilt",
    "wrote",
    "moved",
    "mapped",
    "replaced",
    "split",
    "negotiated",
    "trained",
    "checked",
    "booked",
    "drafted",
    "reorganised",
    "measured",
    "tested",
    "proposed",
    "scheduled",
    "automated",
    "documented",
    "renamed",
    "audited",
    "interviewed",
    "priced",
    "sorted",
    "labelled",
]
THINGS = [
    "the rota",
    "the nightly backup",
    "the returns process",
    "the stockroom layout",
    "the monthly forecast",
    "the onboarding email",
    "the support queue",
    "the pricing sheet",
    "the client list",
    "the release checklist",
    "the stock count",
    "the training deck",
    "the dispatch schedule",
    "the audit trail",
    "the weekly report",
    "the intake form",
    "the invoice template",
    "the patient handover notes",
]
TOOLS = [
    "in Excel",
    "in Python",
    "in SQL",
    "with a shared spreadsheet",
    "using Trello",
    "in Figma",
    "with a short script",
    "in Google Sheets",
    "using the existing CRM",
    "with a laminated checklist",
]
DETAILS = [
    "so that each of the {n} staff had fixed days off",
    "which cut the wait from {a} days to {b}",
    "and {n} people were using it by the end of the week",
    "after the audit flagged {issue}",
    "and caught {n} errors in the first month",
    "over {n} sprints",
    "with the help of the {place} manager",
    "and told the director what we could not cover",
    "then ran it against last quarter's data",
    "and checked it with {n} customers before launch",
    "so the {place} team no longer had to search the old file",
]
ISSUES = [
    "duplicate invoices",
    "missing signatures",
    "late deliveries",
    "two conflicting price lists",
    "an untracked refund",
    "a broken export",
]
PLACES = ["Leeds", "Manchester", "warehouse", "finance", "front desk", "night shift", "support", "regional"]
SPECIFIC_FORMS = [
    "I {v} {thing} {tool} {detail}.",
    "I {v} {thing} {detail}.",
    "First I {v} {thing} {tool}, then {v2} {thing2}.",
    "We found {issue}, so I {v} {thing} {tool}.",
    "I {v} {thing} {tool} and {v2} {thing2} {detail}.",
    "After the review I {v} {thing}, {detail}.",
]
VAGUE_ADJ = [
    "hard",
    "reliable",
    "organised",
    "flexible",
    "motivated",
    "positive",
    "detail-oriented",
    "friendly",
    "dedicated",
    "adaptable",
]
VAGUE_FORMS = [
    "I am a {adj} worker and a quick learner.",
    "It went {adv} in the end.",
    "We worked together as a team to get it done.",
    "That experience taught me a lot.",
    "I always try to give one hundred percent.",
    "I have strong {skill} skills and get on with everyone.",
    "The project was a big success for the company.",
    "I am passionate about {topic}.",
    "Everyone was happy with the result.",
    "I think {skill} is very important in any role.",
    "We had some challenges but we overcame them.",
    "I like to take initiative and think outside the box.",
    "My manager said I did a great job.",
    "I worked at {company} for {n} years and enjoyed it.",
    "Things got better after that.",
    "I tend to stay {adj2} under pressure.",
    "I make a real difference wherever I work.",
    "There were a few problems, but we sorted them out.",
    "I am always looking for ways to improve.",
    "The {people} really appreciated my help.",
]
ADV = ["really well", "very well", "pretty smoothly", "great", "fine", "better than expected"]
SKILLS = ["communication", "leadership", "teamwork", "organisational", "interpersonal", "problem-solving"]
TOPICS = ["customer service", "helping people", "quality", "learning", "making things better", "working with others"]
COMPANIES = ["Tesco", "Barclays", "a local firm", "the council", "Deloitte", "a small agency", "the NHS"]
PEOPLE = ["customers", "team", "clients", "students", "colleagues"]
FILLERS = [
    "um",
    "uh",
    "so",
    "basically",
    "like",
    "you know",
    "kind of",
    "sort of",
    "I mean",
    "well",
    "actually",
    "yeah",
    "I guess",
    "honestly",
    "right",
    "anyway",
    "er",
    "hmm",
    "to be honest",
]
BLAND = [
    "it was",
    "we did",
    "stuff",
    "things",
    "a lot of",
    "just",
    "that",
    "the thing",
    "going on",
    "happened",
    "normal",
    "fine",
    "whatever",
    "a bit",
]


def _specific(r) -> str:
    v, v2 = r.choice(PAST), r.choice(PAST)
    return (
        r.choice(SPECIFIC_FORMS)
        .format(
            v=v,
            v2=v2,
            thing=r.choice(THINGS),
            thing2=r.choice(THINGS),
            tool=r.choice(TOOLS),
            issue=r.choice(ISSUES),
            detail=r.choice(DETAILS).format(
                n=r.randint(3, 90), a=r.randint(3, 9), b=r.randint(1, 2), issue=r.choice(ISSUES), place=r.choice(PLACES)
            ),
        )
        .replace("  ", " ")
        .replace(" ,", ",")
    )


def _vague(r) -> str:
    return r.choice(VAGUE_FORMS).format(
        adj=r.choice(VAGUE_ADJ),
        adj2=r.choice(["calm", "positive", "focused"]),
        adv=r.choice(ADV),
        skill=r.choice(SKILLS),
        topic=r.choice(TOPICS),
        company=r.choice(COMPANIES),
        n=r.randint(2, 9),
        people=r.choice(PEOPLE),
    )


def _filler(r) -> str:
    parts = []
    for _ in range(r.randint(6, 13)):
        parts.append(r.choice(FILLERS) if r.random() < 0.62 else r.choice(BLAND))
    s = ", ".join(parts) if r.random() < 0.7 else " ".join(parts)
    return s[0].upper() + s[1:] + r.choice([".", ".", "?", "..."])


def generate(n: int, seed: int = 53) -> list[dict]:
    r = C.rng(seed)
    makers = {"specific": _specific, "vague": _vague, "filler": _filler}
    rows = []
    for i in range(n):
        label = r.choices(list(makers), weights=[1.2, 1, 1])[0]
        text = makers[label](r)
        if r.random() < 0.08:
            text = C.casing(text, r)
        rows.append(C.row(text, label=label, doc=f"spec-{i}"))
    return rows
