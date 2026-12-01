"""How a resume and a job read in terms of role family and seniority, and whether the level fits.

Uses the in-house role/level model (M13) when it is enabled, loaded and confident for a head; otherwise — and for any
head the model is unsure about — the keyword rules. Informational only: it never changes a score, and the wording
says what it is (a reading of the text, not a verdict on the person)."""

from __future__ import annotations

from . import ml_runtime

LEVELS = ["intern", "junior", "mid", "senior", "lead"]
LEVEL_LABEL = {
    "intern": "an internship",
    "junior": "junior",
    "mid": "mid-level",
    "senior": "senior",
    "lead": "lead or management",
}


def read(text: str) -> dict:
    """{family, level, engine: 'model'|'rules'|'mixed'} for one headline/title string."""
    from ml.models.m13_role_level import rule_role

    rules = rule_role(text)
    pred = ml_runtime.predictor("m13")
    res = ml_runtime.safe_call("m13", lambda p: p.read(text)) if pred is not None else None
    if not res:
        return {**rules, "engine": "rules"}
    thr = ml_runtime.threshold("m13")
    out, used = {}, []
    for head in ("family", "level"):
        label, conf = res[head]
        if conf >= thr:
            out[head] = label
            used.append(head)
        else:
            out[head] = rules[head]
    engine = "rules" if not used else "model" if len(used) == 2 else "mixed"
    return {**out, "engine": engine}


def resume_text(content: dict) -> str:
    """Headline + summary + the most recent role title: the lines a reader uses to place someone."""
    from apps.resumes.content import item_heading

    parts = [(content.get("personal") or {}).get("headline", "")]
    for s in content.get("sections", []):
        if not s.get("visible", True):
            continue
        if s["type"] == "summary":
            parts.append((s["data"].get("text") or "")[:300])
        elif s["type"] == "experience" and s["data"].get("items"):
            primary, _secondary = item_heading("experience", s["data"]["items"][0])
            parts.append(primary)
    return ". ".join(p.strip() for p in parts if p and p.strip())


def job_text(jd: dict) -> str:
    """Role title plus any requirement that states years of experience."""
    parts = [jd.get("role_title", "")]
    for req in jd.get("requirements", []):
        if req.get("years"):
            parts.append(req["text"][:120])
            break
    return ". ".join(p.strip() for p in parts if p and p.strip())


def level_fit(content: dict, jd: dict) -> dict | None:
    r_text, j_text = resume_text(content), job_text(jd)
    if not r_text or not j_text:
        return None
    me, job = read(r_text), read(j_text)
    gap = LEVELS.index(job["level"]) - LEVELS.index(me["level"])
    if gap <= -2:
        fit, note = (
            "below",
            f"The job reads as {LEVEL_LABEL[job['level']]}; your resume reads as {LEVEL_LABEL[me['level']]}. It may be below your level.",
        )
    elif gap == 1:
        fit, note = (
            "stretch",
            f"The job reads as {LEVEL_LABEL[job['level']]}; your resume reads as {LEVEL_LABEL[me['level']]}. That is a step up, so lead with your strongest evidence.",
        )
    elif gap >= 2:
        fit, note = (
            "far",
            f"The job reads as {LEVEL_LABEL[job['level']]}; your resume reads as {LEVEL_LABEL[me['level']]}. That is a big step up — check the requirements closely before applying.",
        )
    else:
        fit, note = "aligned", f"Your resume and the job both read as {LEVEL_LABEL[job['level']]}."
    if me["family"] != job["family"]:
        note += f" The job looks like a {job['family']} role and your resume reads as {me['family']}; make the transferable parts obvious."
    uses_model = any(e != "rules" for e in (me["engine"], job["engine"]))
    return {"resume": me, "job": job, "fit": fit, "note": note, "uses_model": uses_model}
