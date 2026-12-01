# Labelling guide for Infyro's in-house models

Labels define what "correct" means for each model, and the held-out test sets decide whether a model ships.
Label what a careful human reader would conclude — **not** what the current rules output.

**Tool:** `python -m ml.label <model> <file.txt>` (run from `backend/`). It shows the rule-based suggestion in
brackets; press Enter only if you agree. `python -m ml.label stats` prints counts. Rows go to
`backend/ml/data/test/<model>.jsonl` as `source: hand, split: test` (add `--train` for training rows, which go to
`ML_DATA_DIR`).

**Never** paste real people's resumes, job posts with personal details, or customer content into test files.
Write examples yourself, or use content from users who opted in to model improvement (already de-identified).

**Coverage:** at least 200 rows per model, every label represented, and a deliberate share of hard cases
(listed under each model). Keep a note in the commit of who wrote and who labelled the rows.

---

## M1 — section headings (resume lines)

Label every line of a resume. A line is a **heading** only if it introduces a block of content. Labels:
`summary, experience, education, skills, projects, certifications, awards, volunteering, publications, languages,
references`, or `none`.

| Line | Label | Why |
|---|---|---|
| `WORK HISTORY` | experience | standard heading |
| `Where I've worked` | experience | informal heading still introduces jobs |
| `Experiance` | experience | typo, still a heading |
| `E X P E R I E N C E` | experience | letter-spaced PDF export |
| `Volunteer Experience` | volunteering | volunteering wins over "experience" |
| `Leadership & Activities` | volunteering | extracurricular block |
| `Tech Stack` | skills | |
| `Licenses & Certifications` | certifications | |
| `Interests` / `Hobbies` / `Declaration` | none | not a section we model |
| `Software Engineer — Acme, 2021–2023` | none | a role line, not a heading |
| `Python, SQL, Docker` | none | body content |
| `Skills: Python, SQL` | none | inline label + content on one line is body text |
| `Experience with AWS and Docker` (a bullet) | none | a sentence that merely contains a heading word |

Edge cases: if a heading and its first item share a line because of column extraction (`EDUCATION    Python, SQL`),
label by the heading. Name and contact lines are `none`.

## M2 — job-description lines

Two labels per non-heading line.

**kind**
- `required` — a qualification the candidate must have, including requirements listed **without** any
  required/preferred cue (readers treat an unqualified requirement as required).
- `preferred` — explicitly optional: under a "Nice to have"/"Bonus" heading or marked "a plus", "ideally",
  "preferred".
- `responsibility` — something the person will **do** in the role ("Build APIs…", "Own the roadmap").
- `other` — company blurb, benefits, salary, location, how to apply, equal-opportunity statements.

**category**: `experience` (states years or seniority of experience), `education` (degree, diploma,
certification as an entry requirement), `soft` (communication, teamwork, leadership… with no tool),
`skill` (names a tool, language, method or domain skill), `other`.

| Line (heading) | kind | category |
|---|---|---|
| `3+ years with Python` (Requirements) | required | experience |
| `Experience with Kubernetes is a plus` (none) | preferred | skill |
| `Familiarity with Figma` (Nice to have) | preferred | skill |
| `Ship features with our design team` (What you'll do) | responsibility | soft |
| `Write tested Django code` (The role) | responsibility | skill |
| `Bachelor's degree or equivalent` (Requirements) | required | education |
| `Private health cover` (Benefits) | other | other |

Edge cases: a responsibility that names a tool is still `responsibility` (category `skill`). "Strong SQL skills"
is `skill`, not `soft`. Years + a tool → `experience`.

## M3 — skill spans

Mark every mention of a concrete, learnable skill: tools, languages, frameworks, platforms, methods
(`A/B testing`, `financial modelling`, `phlebotomy`), and named certifications used as skills. Do **not** mark
generic words (`software`, `data`, `teamwork` alone), company names, or job titles. Mark the shortest span that
names the skill (`React Native`, not `React Native apps`). Aliases count (`k8s`, `JS`).

## M4 — related skills

For each query skill, list skills a hiring manager would accept as **related evidence that needs checking** —
e.g. PostgreSQL → MySQL, SQL Server; React → Vue, Next.js. Not synonyms (those are aliases), not merely
co-occurring tools (Python → Docker is not "related"). 3–8 per skill. Do not copy `lexicon.RELATED`.

## M5 — bullet quality

| Label | Definition |
|---|---|
| `weak` | describes a duty or is vague, with no outcome: "Responsible for reports", "Helped with various tasks" |
| `ok` | a clear action, but no outcome, or only an unquantified/generic one: "Built a dashboard for the sales team", "Redesigned onboarding, improving the experience" |
| `strong` | a clear action **and** a specific, checkable result — a number, scale, or concrete consequence: "Cut report time from 9s to 2s", "Adopted by all 12 regional offices" |

Flags (0/1): `has_result` (states any effect, quantified or not), `has_metric` (a number, %, money, or count that
measures scale or effect — years in a date range don't count), `starts_with_verb` (first word is an action verb; weak duty openers —
Helped, Assisted, Worked on, Supported, Did, Involved, Responsible, Tasked, Participated, Was — and pronouns don't count), `vague` (relies on vague words: various, several, things, stuff, helped with, assisted, etc.).

Edge cases: "Managed a team of 6" → `ok`, has_metric 1, has_result 0 (scale, not an effect). A strong result with a
weak opener ("Responsible for migration that cut costs 30%") → `ok`. **When unsure between ok and strong, choose
ok** — a false "strong" misleads users more than a missed one.

## M6 — STAR sentences

Label each sentence of an interview answer:
- `situation` — context: where/when, what was going on, the problem.
- `task` — the speaker's goal, responsibility or what was asked of them.
- `action` — what the speaker (or the speaker personally within a team) **did**.
- `result` — outcome, consequence, measured change, what was learned, feedback received.
- `none` — filler, opinions, generalities, restating the question.

Edge cases: "We fixed the bug" → `action` (team action still counts as action; the rubric separately notes
"we vs I"). A sentence with both action and result ("I rewrote the query, which cut load time to 2s") → label the
**main clause** (`action`) unless the sentence is mostly about the outcome. Hypotheticals ("I would…") → `none`.

---

# Dev sets (thresholds and policies)

`backend/ml/data/dev/<model>.jsonl` holds extra hand-written rows (`split: dev`) used to choose confidence
thresholds and policies with `python -m ml.tune` and, where cross-validation (`python -m ml.crossval`) shows it helps,
as extra training rows (`HAND_WEIGHT` in `ml/config.py`). Write them after the test set, in the same format, and never copy a
test row (the loader rejects overlaps). Include the failure cases you want the tuning to see — the first M5 dev set
lacked "a number but no result" bullets and so could not show the very problem it was meant to fix. Dev sets exist
for M2, M5, M6, M9, M10, M11, M12 and M13 (M7 reuses M9's). Choosing a value after looking at the test result is tuning on the test set: do not.

---

# Second wave (M7–M13)

Same rules: write the examples yourself, label what a careful reader would conclude, and write the test set
before training. The test-set file formats are the ones the `conv_*` helpers produced; each row is `source: hand`.

## M13 — role family and seniority

One headline or summary line per row: a family (`software, data, design, product, marketing, sales, finance,
operations, people, healthcare, education, other`) and a level. Levels: `intern` (placement, internship, work
experience), `junior` (graduate, entry level, first role, under about two years), `mid` (about three to six years or
independent ownership), `senior` (seven-plus years, staff/principal-style ownership, mentoring), `lead` (manages
people or a function: manager, head of, director, team lead). Decide from the whole line, not the title alone.

## M12 — answer specificity (interview-answer sentences)

`specific` = names what was done, used, changed or measured (an action plus an object, a tool, a person, a duration
or a result). `vague` = a generic claim, self-description or opinion with nothing checkable — even if it contains a
number or a company name ("I worked at Amazon for 3 years and it was a great experience"). `filler` = hesitation or
hedging with little or no content ("um, so basically, like, stuff"). A specific sentence with one filler word is still
`specific`. Include hard cases: specific answers with hedges, vague answers with names or numbers.

## M8 — spelling

Per bullet, list every misspelled word (lower-case) or write `ok`. Include bullets full of *valid* unusual words
(tool names, people and place names, British spellings, hyphenated compounds) — they are what a spelling checker
falsely flags. Do not count deliberate abbreviations or product names as typos.

## M9 — entry headers

One entry header per row, dates removed, two lines separated by `¶`. Gold values must be substrings of the text.
Experience: `role`, `org`, `loc`. Education: `inst`, `deg` (the qualification, including "(Hons)"), `field` (the
subject), `loc`. Grades such as "2:1" are not labelled. Include company-first, two-line and location-bearing layouts.

## M11 — rewrite verb family

A duty-style phrase ("Responsible for the monthly sales report"). Label the family that best describes the *work*:
`build` (creating something), `improve` (making something better, faster or cheaper), `analyze` (data, reports,
metrics, audits), `lead` (managing, coordinating, mentoring people or projects), `communicate` (presenting, writing,
training, negotiating), `support` (helping users or customers, maintenance, administration), `research` (experiments,
studies, testing options), `operate` (routine processing and handling).

## M10 — requirement evidence

Write a pool of resume bullets once. For each requirement list five candidate bullets and mark which (if any)
genuinely demonstrate it. Include requirements with **no** supporting bullet — the model must say so — and
distractors that share words with the requirement without proving it.

## M7 — parse confidence (entry level)

Reuses the M9 test headers. The label is computed, not hand-assigned: the fixed splitter's role/organisation (or
school/degree) either equals the gold answer or does not. Whole-document parse confidence needs opted-in real resumes.

