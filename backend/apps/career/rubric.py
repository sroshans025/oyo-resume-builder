"""Transparent interview-answer rubric (deterministic).

Five criteria, each scored 1–5: relevance, structure, evidence, clarity,
completeness. Each score comes with the observable signals that produced it.
This is practice guidance only — not a prediction of any hiring decision."""

from __future__ import annotations

import re
from collections import Counter

STOP = set(
    "a an and or the of to in for with on at by from as is are was were be been i my me we our you your it this that "
    "what how why when where which who tell about time describe can could would do did".split()
)
SITUATION = re.compile(
    r"\b(when|while|during|at the time|in my|on a project|our team|there was|we had|i was working)\b", re.I
)
TASK = re.compile(
    r"\b(my (role|job|task|goal|responsibility)|i (needed|had) to|i was (asked|responsible)|the goal|deadline|objective)\b",
    re.I,
)
ACTION = re.compile(
    r"\bI\s+(?:then\s+|also\s+)?(?!(?:was|need|needed|had|have|wanted|used to)\b)"
    r"(\w+ed|built|wrote|rewrote|ran|led|made|took|set up|set|found|taught|drove|chose|spoke|began|gave|sent|won|kept|held|"
    r"met|brought|thought|did)\b"
)
RESULT = re.compile(
    r"\b(as a result|result(ed)?|outcome|which (led|meant)|so that|improv|reduc|increas|saved|achiev|feedback|learned|"
    r"delivered|launched|finished|completed)\b",
    re.I,
)
FILLER = re.compile(r"\b(um+|uh+|like,|you know|basically|actually|kind of|sort of|stuff|things)\b", re.I)


def _words(text):
    return [w.rstrip(".'-") for w in re.findall(r"[a-z][a-z+#.'-]*", text.lower())]


def _model_star(sentences: list[str]) -> tuple[dict, int, dict] | None:
    """Per-sentence STAR labels from the in-house detector (M6), falling back to the rubric
    regexes sentence by sentence when the model isn't confident. None when M6 is unavailable."""
    from apps.intelligence import ml_runtime

    pred = ml_runtime.predictor("m6")
    if pred is None or not sentences:
        return None
    from ml.models.m6_star import rule_label

    thr = ml_runtime.threshold("m6")
    star = {"situation": False, "task": False, "action": False, "result": False}
    i_actions, used_model, labelled = 0, 0, []
    for i, sentence in enumerate(sentences):
        res = ml_runtime.safe_call(
            "m6", lambda p, s=sentence, k=i: p.label(s, round(k / max(1, len(sentences) - 1), 3))
        )
        if res is not None and res[1] >= thr:
            label, engine = res[0], "model"
            used_model += 1
        else:
            label, engine = rule_label(sentence), "rules"
        labelled.append({"text": sentence[:200], "label": label, "engine": engine})
        if label in star:
            star[label] = True
        # One sentence can carry two STAR elements ("When I was an intern, my task was to…"), but the model gives it one
        # label. An explicit task or outcome phrase is strong evidence on its own, so it still counts.
        if TASK.search(sentence):
            star["task"] = True
        if RESULT.search(sentence):
            star["result"] = True
        if label == "action" and re.search(r"\bI\b", sentence):
            i_actions += max(1, len(ACTION.findall(sentence)))  # "I profiled…, I added… and I rewrote…" is three
    engine = ml_runtime.decision("m6", 1.0).as_dict() if used_model else {"engine": "rules"}
    if used_model:
        engine.pop("confidence", None)
        engine["sentences_by_model"] = used_model
    return star, i_actions, {**engine, "sentences": labelled}


def _model_specificity(sentences: list[str]) -> dict | None:
    """Per-sentence specific/vague/filler readings from the in-house model (M12), falling back to the rubric's own
    filler regex and a simple specificity rule sentence by sentence. None when M12 is unavailable or never confident."""
    from apps.intelligence import ml_runtime

    pred = ml_runtime.predictor("m12")
    if pred is None or not sentences:
        return None
    from ml.models.m12_specificity import rule_label

    thr = ml_runtime.threshold("m12")
    counts: Counter = Counter()
    used = 0
    for sentence in sentences:
        res = ml_runtime.safe_call("m12", lambda p, s=sentence: p.label(s))
        if res is not None and res[1] >= thr:
            counts[res[0]] += 1
            used += 1
        else:
            counts[rule_label(sentence)] += 1
    if not used:
        return None
    return {"counts": dict(counts), "used": used, "version": ml_runtime.versions().get("m12", "?")}


def score_answer(question: str, answer: str, focus_terms: list[str] | None = None) -> dict:
    words = _words(answer)
    n = len(words)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", answer.strip()) if s.strip()]
    q_terms = {w for w in _words(question) if w not in STOP and len(w) > 3} | {t.lower() for t in (focus_terms or [])}
    hits = {t for t in q_terms if t in answer.lower()}
    criteria = []

    rel = 1 if n < 15 else min(5, 2 + round(3 * len(hits) / max(1, min(len(q_terms), 6))))
    criteria.append(
        {
            "key": "relevance",
            "label": "Relevance",
            "score": rel,
            "note": f"Refers to {len(hits)} key term(s) from the question"
            + (f": {', '.join(sorted(hits)[:5])}" if hits else "")
            + ".",
            "tip": "Answer the exact question asked and connect your example back to it.",
        }
    )

    modelled = _model_star(sentences)
    if modelled is not None:
        star, model_i_actions, engine = modelled
    else:
        star = {
            "situation": bool(SITUATION.search(answer)),
            "task": bool(TASK.search(answer)),
            "action": bool(ACTION.search(answer)),
            "result": bool(RESULT.search(answer)),
        }
        engine = {"engine": "rules"}
    structure = 1 + sum(star.values())
    criteria.append(
        {
            "key": "structure",
            "label": "Structure",
            "score": min(5, structure),
            "note": "STAR elements detected: "
            + (", ".join(k.capitalize() for k, v in star.items() if v) or "none")
            + ".",
            "tip": "Use Situation → Task → Action → Result so the listener can follow.",
        }
    )

    numbers = len(re.findall(r"\d", answer))
    specifics = len(re.findall(r"\b[A-Z][a-zA-Z+#.]{2,}\b", answer)) + numbers
    i_actions = model_i_actions if modelled is not None else len(ACTION.findall(answer))
    ev = 1 + min(2, specifics // 3) + min(2, i_actions)
    criteria.append(
        {
            "key": "evidence",
            "label": "Evidence",
            "score": min(5, ev),
            "note": f"{i_actions} first-person action(s), {numbers} figure(s), {specifics} specific detail(s).",
            "tip": "Say what *you* did (“I…”) and include a concrete detail or real result.",
        }
    )

    avg = n / max(1, len(sentences))
    spec = _model_specificity(sentences)
    fillers = spec["counts"].get("filler", 0) if spec else len(FILLER.findall(answer))
    vague = spec["counts"].get("vague", 0) if spec else 0
    clarity = 5
    if avg > 30:
        clarity -= 2
    elif avg > 24:
        clarity -= 1
    clarity -= min(2, fillers)
    if vague >= max(2, len(sentences) // 2):
        clarity -= 1
    if n < 15:
        clarity = min(clarity, 2)
    criteria.append(
        {
            "key": "clarity",
            "label": "Clarity",
            "score": max(1, clarity),
            "note": f"Average sentence length {round(avg)} words; {fillers} filler "
            + ("sentence(s)" if spec else "phrase(s)")
            + (f"; {vague} sentence(s) read as vague." if spec else "."),
            "tip": "Use shorter sentences and remove filler words."
            + (" Swap general claims for one concrete detail." if vague else ""),
        }
    )

    if n < 40:
        comp = 1
    elif n < 90:
        comp = 2
    elif n <= 380:
        comp = 4 + (1 if star["result"] else 0)
    else:
        comp = 3
    criteria.append(
        {
            "key": "completeness",
            "label": "Completeness",
            "score": comp,
            "note": f"{n} words" + ("; includes an outcome." if star["result"] else "; no clear outcome."),
            "tip": "Aim for roughly 1–2 minutes spoken (150–350 words) and finish with the result.",
        }
    )

    needs_example = i_actions == 0 or not (star["situation"] or star["task"])
    follow_ups = []
    if not star["result"]:
        follow_ups.append("What was the result, and how did you know it worked?")
    if needs_example:
        follow_ups.append("Can you give a specific example of a time you did this?")
    if i_actions and "we" in words and words.count("we") > words.count("i"):
        follow_ups.append("What was your personal contribution, as opposed to the team's?")
    if vague >= 2:
        follow_ups.append("Which sentence could become a concrete example: what you did, with what, and what changed?")
    if spec:
        engine = {**engine, "also": {"m12": spec["version"]}}
    return {
        "criteria": criteria,
        "total": sum(c["score"] for c in criteria),
        "max": 25,
        "star_detected": star,
        "needs_concrete_example": needs_example,
        "follow_ups": follow_ups,
        "disclaimer": "Practice guidance based on observable features of your text — not a hiring prediction.",
        "engine": engine,
    }
