"""M6 synthetic data: interview-answer sentences labelled
situation | task | action | result | none."""

from __future__ import annotations

from . import common as C

CONTEXTS = [
    "a payments startup",
    "the hospital ward",
    "my final-year project",
    "a retail chain",
    "our support team",
    "the marketing agency",
    "a school in Leeds",
    "my internship",
    "a logistics company",
    "the student society",
]
PROBLEMS = [
    "releases kept slipping",
    "customers were churning",
    "the report took hours to build",
    "two teams disagreed on priorities",
    "a key client was unhappy",
    "our test suite was flaky",
    "patient handovers were missing details",
    "the budget was cut by a third",
    "the event had no volunteers",
]
TEMPLATES = {
    "situation": [
        "When I was working at {ctx}, {prob}.",
        "At {ctx}, {prob}.",
        "In my previous role at {ctx}, {prob}.",
        "A few years ago at {ctx} we noticed that {prob}.",
        "During my time at {ctx}, {prob}.",
        "Our team at {ctx} was struggling because {prob}.",
        "Last year {prob} at {ctx}.",
        "The context was {ctx}, where {prob}.",
    ],
    "task": [
        "My job was to {goal}.",
        "I was asked to {goal}.",
        "I was responsible for making sure we could {goal}.",
        "The goal was to {goal} before the deadline.",
        "I needed to {goal} within {n} weeks.",
        "My manager asked me to {goal}.",
        "I had to {goal} without extra budget.",
        "It was my responsibility to {goal}.",
    ],
    "action": [
        "I {verb} {obj}.",
        "First, I {verb} {obj}.",
        "Then I {verb} {obj} and {verb2} {obj2}.",
        "I personally {verb} {obj}.",
        "So I {verb} {obj} with the team.",
        "I set up a weekly check-in and {verb} {obj}.",
        "I spoke to each stakeholder and {verb} {obj}.",
        "Next, I {verb} {obj}.",
    ],
    "result": [
        "As a result, {outcome}.",
        "In the end, {outcome}.",
        "This meant {outcome}.",
        "The outcome was that {outcome}.",
        "Within a month, {outcome}.",
        "We {outcome2}, and the client renewed.",
        "{Outcome}, and my manager asked me to share the approach.",
        "It worked: {outcome}.",
    ],
    "none": [
        "That's a great question.",
        "I think communication is really important in any team.",
        "I'd say I'm a hard-working person.",
        "Let me think about that for a second.",
        "I enjoy working with people.",
        "Overall I think it went fine.",
        "Teamwork makes the dream work.",
        "I'm very passionate about this field.",
        "Hope that answers your question.",
        "Yes, definitely.",
    ],
}
GOALS = [
    "fix the release process",
    "win the client back",
    "automate the weekly report",
    "align both teams on one roadmap",
    "reduce churn",
    "stabilise the test suite",
    "standardise handovers",
    "deliver the event on budget",
]
VERBS = [
    "rebuilt",
    "automated",
    "introduced",
    "analysed",
    "redesigned",
    "organised",
    "wrote",
    "led",
    "negotiated",
    "mapped",
    "tested",
    "trained",
]
OBJECTS = [
    "the deployment pipeline",
    "a shared checklist",
    "the SQL queries behind the report",
    "a prioritisation workshop",
    "interviews with ten customers",
    "a volunteer rota",
    "the flaky tests",
    "a handover template",
]


def sentence(label: str, r) -> str:
    out_pct = C.outcome(r)
    text = r.choice(TEMPLATES[label]).format(
        ctx=r.choice(CONTEXTS),
        prob=r.choice(PROBLEMS),
        goal=r.choice(GOALS),
        n=r.randint(2, 8),
        verb=r.choice(VERBS),
        verb2=r.choice(VERBS),
        obj=r.choice(OBJECTS),
        obj2=r.choice(OBJECTS),
        outcome=f"we ended up {out_pct}" if r.random() < 0.5 else f"the team was {out_pct}",
        outcome2=r.choice(["hit the deadline", "cut the backlog in half", "kept every client", "shipped on time"]),
        Outcome=f"We finished early, {out_pct}",
    )
    return C.noisy(text, r, typo_p=0.02)


def answer(r) -> list[str]:
    """One synthetic answer in roughly STAR order; parts are randomly missing or repeated."""
    labels = []
    if r.random() < 0.25:
        labels.append("none")
    if r.random() < 0.85:
        labels.append("situation")
    if r.random() < 0.6:
        labels.append("task")
    labels += ["action"] * r.choice([0, 1, 1, 2, 2, 3])
    if r.random() < 0.7:
        labels.append("result")
    if r.random() < 0.2:
        labels.insert(r.randint(0, len(labels)), "result" if r.random() < 0.3 else "action")
    if r.random() < 0.3:
        labels.append("none")
    if not labels or r.random() < 0.08:  # answers that are all filler
        labels = ["none"] * r.randint(2, 4)
    return labels


def generate(n: int = 6000, seed: int = 41) -> list[dict]:
    """About n sentences, grouped into whole answers so each row knows its position."""
    r = C.rng(seed)
    rows: list[dict] = []
    a = 0
    while len(rows) < n:
        labels = answer(r)
        for i, lab in enumerate(labels):
            rows.append(
                C.row(sentence(lab, r), label=lab, answer=f"syn-{a}", pos=round(i / max(1, len(labels) - 1), 3))
            )
        a += 1
    return rows
