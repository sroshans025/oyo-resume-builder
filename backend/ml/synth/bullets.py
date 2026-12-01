"""M5 synthetic data: resume bullets with a quality label and four flags.

Rubric (also in docs/ML_LABELLING.md):
  weak   – describes duties or is vague ("Responsible for…", "Helped with various tasks"), no result
  ok     – a clear action, but no outcome or only an unquantified one
  strong – a clear action AND a concrete, specific result (metric, scale or verifiable outcome)
Flags: has_result, has_metric, starts_with_verb, vague."""

from __future__ import annotations

from . import common as C

WEAK_OPENERS = [
    "Responsible for",
    "Worked on",
    "Helped with",
    "Assisted with",
    "Involved in",
    "Duties included",
    "Tasked with",
    "In charge of",
    "Participated in",
    "Was part of",
]
VAGUE_TAILS = [
    "various tasks",
    "different projects",
    "day to day work",
    "several things",
    "general admin",
    "stuff as needed",
    "multiple duties",
    "other responsibilities",
]
SOFT_RESULTS = [
    "improving efficiency",
    "making the process smoother",
    "which helped the team",
    "improving quality",
    "to support the business",
    "resulting in better outcomes",
]


def bullet(r) -> dict:
    b = r.choice(C.BULLETS)
    kind = r.choices(["weak_duty", "weak_vague", "ok_plain", "ok_soft", "strong"], weights=[3, 2, 3, 2, 4])[0]
    obj = r.choice(C.OBJECTS)
    if kind == "weak_duty":
        text = f"{r.choice(WEAK_OPENERS)} {obj}"
        flags = dict(has_result=False, has_metric=False, starts_with_verb=False, vague=r.random() < 0.3)
        label = "weak"
    elif kind == "weak_vague":
        text = f"{r.choice(['Did', 'Handled', 'Helped with', 'Worked on', 'Supported'])} {r.choice(VAGUE_TAILS)}"
        flags = dict(has_result=False, has_metric=False, starts_with_verb=text.startswith("Handled"), vague=True)
        label = "weak"
    elif kind == "ok_plain":
        text = f"{r.choice(C.VERBS)} {obj}" + r.choice(
            ["", f" using {C.skills(r, 1)[0]}", f" for the {r.choice(['sales', 'finance', 'ops', 'product'])} team"]
        )
        flags = dict(has_result=False, has_metric=False, starts_with_verb=True, vague=False)
        label = "ok"
    elif kind == "ok_soft":
        text = f"{r.choice(C.VERBS)} {obj}, {r.choice(SOFT_RESULTS)}"
        flags = dict(has_result=True, has_metric=False, starts_with_verb=True, vague=True)
        label = "ok"
    else:
        text = f"{r.choice(C.VERBS)} {obj}" + r.choice(["", f" in {C.skills(r, 1)[0]}"]) + f", {C.outcome(r)}"
        flags = dict(has_result=True, has_metric=True, starts_with_verb=True, vague=False)
        label = "strong"
    if r.random() < 0.15:
        text = "I " + text[0].lower() + text[1:]
        flags["starts_with_verb"] = False
    if r.random() < 0.3:
        text += "."
    return C.row(C.noisy(b + text, r), label=label, **{k: int(v) for k, v in flags.items()})


def generate(n: int = 6000, seed: int = 31) -> list[dict]:
    r = C.rng(seed)
    return [bullet(r) for _ in range(n)]
