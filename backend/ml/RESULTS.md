# Evaluation results

Measured with `python -m ml.evaluate` on the held-out test sets in `ml/data/test/`. Every number here was
produced by that command; nothing is estimated. **Test sets are hand-written by the same author who wrote the
synthetic generators** (source `hand`), so they share that author's phrasing and likely overstate accuracy on
real resumes — re-run on opted-in real data as it accumulates.

Latency and memory figures were re-measured after fixing an evaluator bug (it timed predictions while
`tracemalloc` was tracing, inflating latency ~10×); accuracy figures were unaffected.

*rules* = current rule-based code · *model* = model on every row · *deployed* = model when confidence ≥
threshold, rules otherwise (what users get). Gates apply to *deployed*.

## M1 — section classifier · v1.0.0 · threshold 0.80 · GATE PASSED

Test set: 254 lines from 13 hand-written resumes (175 `none`, 4–13 headings per class).
Training: 36,722 synthetic lines, 0 real.

| | rules | model | deployed |
|---|---|---|---|
| macro-F1 | 73.0% | 81.4% | **84.5%** |
| accuracy | 87.4% | 90.9% | 91.7% |

Per class (F1, deployed vs rules): experience 76.2 vs 63.2 · skills 88.9 vs 75.0 · projects 90.9 vs 66.7 ·
awards 88.9 vs 33.3 · languages 100 vs 75.0 · volunteering 100 vs 90.9 · references 83.3 vs 88.9 ·
publications 40.0 vs 40.0 · summary 76.9 vs 76.9 · education 85.7 vs 85.7 · certifications 88.9 vs 88.9 ·
none 94.3 vs 91.6. The model decided 75% of lines.

Latency 0.22 ms mean / 0.49 ms p95 · peak memory 56 MB · deterministic.

Known weaknesses: the model alone is poor on `summary` (20% F1 — the rules cover it in the deployed setup);
informal phrasings absent from the synthetic generator ("Where I've worked") get low confidence and fall back
to the rules; 2 body lines mentioning "available on request" were mislabelled `references`. With 4–13 examples
per class, one miss moves a class's F1 by 3–8 points.

## M2 — requirement classifier · v1.1.0 · threshold 0.75 · GATE PASSED

Test set: 206 lines from 16 hand-written job descriptions (kind: 62 required, 35 preferred, 53 responsibility,
56 other). Both engines detect headings themselves from the raw text. Training: 14,186 synthetic lines, 0 real.
Gate metric = mean of the kind and category macro-F1.

| | rules | model | deployed |
|---|---|---|---|
| gate metric (mean macro-F1) | 57.7% | 69.4% | **64.0%** |
| kind macro-F1 | 56.9% | 76.0% | 65.4% |
| category macro-F1 | 58.5% | 62.7% | 62.5% |
| kind accuracy | 56.3% | 76.2% | 65.0% |

Kind F1 (deployed vs rules): required 68.5 vs 59.1 · preferred 65.5 vs 63.3 · responsibility 65.1 vs 50.0 ·
other 62.6 vs 55.3. Category: education 74 vs 48, skill 62 vs 72 (worse), soft 28 vs 27.
Latency 0.31 ms mean / 0.61 ms p95 · peak memory 9 MB · deterministic. The model decided 58% of lines.

History: v1.0.0 scored deployed 65.7% / model-only 64.1%. An integration test then showed a train/serve
skew (synthetic heading rows had no heading context, unlike runtime decoding); v1.1.0 fixes the generator.
v1.1.0 ships because it fixes that bug — it was not selected by test score, and the test set was not changed.

**Open issue:** the model alone (69.4%) beats the deployed system (64.0%), i.e. at 0.75 the weak rules
still decide 42% of lines. Lowering the threshold would likely help, but choosing it on this test set would be
tuning to the test. Write a separate hand-labelled dev set (≈100 lines) and tune the threshold there.

Known weaknesses: unusual headings written as sentences ("You'll thrive here if you", "Bonus if you") are not
recognised as headings; short unheaded requirement lines ("Experience with Terraform.") are often called
`other`; the `skill` category got worse than the rules (72 → 62 F1).

## M6 — STAR detector · v1.0.0 · threshold 0.60 · GATE PASSED

Test set: 203 sentences from 49 hand-written interview answers (40 situation, 25 task, 63 action, 46 result,
29 none), including partial answers, "we" answers, hypotheticals and filler. Training: 6,001 synthetic
sentences in whole synthetic answers, 0 real. Rules baseline = the rubric's regexes per sentence, checked in a
fixed order declared before evaluation (task, result, action, situation).

| | rules | model | deployed |
|---|---|---|---|
| macro-F1 | 47.7% | 67.7% | **68.2%** |
| accuracy | 52.7% | 70.9% | 70.4% |

Per class (deployed vs rules F1): situation 77.3 vs 28.6 · task 73.2 vs 71.8 · action 85.9 vs 87.5 ·
result 47.1 vs 11.3 · none 57.5 vs 39.4. The model decided 81% of sentences.
Latency 0.29 ms mean / 0.60 ms p95 · peak memory 1 MB · deterministic.

Known weaknesses: results without cue words ("Attendance tripled after the move.") are often called `none`
(recall 35%); `none` precision is 43% because of that. Action detection is no better than the regex.

## M5 — bullet quality scorer · v1.0.0 · threshold 0.70 · GATE FAILED — stays off

Test set: 206 hand-written bullets across professions (56 weak, 82 ok, 68 strong). Training: 6,000 synthetic
bullets, 0 real. Rules baseline (declared before evaluation): weak opener → weak; else any digit → strong; else ok.

| | rules | model | deployed |
|---|---|---|---|
| accuracy | 81.1% | 80.6% | **85.9%** ✅ (gate: ≥ rules) |
| macro-F1 | 81.2% | 80.7% | 86.3% |
| false "strong" rate | 6.5% | 3.6% | **5.8%** ❌ (gate: < 5%) |

Deployed: 8 of 138 non-strong bullets were called "strong". The model alone stays under 5% false-strong but
loses to the rules on accuracy, so neither configuration passes. Flag F1 (deployed): has_metric 92%,
starts_with_verb 94%, vague 66%, has_result **36%** (the synthetic generator rarely produces non-numeric results).
Latency 0.32 ms mean / 0.69 ms p95 · peak memory 1 MB · deterministic.

**Not shipped.** Its artefact records `gate.passed = false`, so `ML_MODELS=gated` never loads it; the health
check keeps using the rules. The integration code is in place and tested so a version that passes ships without
code changes. Next steps (decided now, to be evaluated on new data — not tuned on this test set): a
hand-labelled dev set to choose a stricter "strong" policy, and synthetic results without numbers.

## M4 — skill embeddings · v1.0.0 · threshold 0.55 · GATE PASSED (with a caveat — see below)

Held-out list: 72 query skills with 256 hand-written "related" judgements (fewer than 200 rows; each row is a
query with 3–8 judgements). Training: 30,000 synthetic skill lists from hand-authored role profiles
(`ml/synth/stacks.py`), 0 real. PPMI (α=0.75) + truncated SVD, 48 dimensions, 219 skills.
Metric (declared before training): per query, correct ÷ returned among the top 5; nothing returned = 0.

| | rules (`lexicon.related`) | model | deployed (curated first, then model ≥ 0.55) |
|---|---|---|---|
| precision of returned top-5 | 21.5% | 35.8% | **41.5%** |
| strict P@5 (÷ 5) | 12.8% | 35.8% | 41.1% |
| coverage of queries | 25% | 100% | 100% |

**Caveat:** on the 18 queries the curated list covers, curated precision is **86.0%**; deployed drops to
**52.2%** (model-only 31.1%) because model neighbours dilute good curated lists. The gate passes through
coverage, not precision. Sample noise: PostgreSQL → JavaScript, Tableau → Accounting, Figma → Vercel;
similarities saturate near 1.0 (low-rank collapse), so the 0.55 threshold filters little.
Impact is bounded: model relations only ever produce "verify" (30% credit) with a note naming them as model
suggestions. A conservative policy (model only for skills with no curated list) is the obvious v1.1, but it was
not adopted here because it would be chosen after seeing these results. Decide whether to enable M4.
Latency 0.02 ms mean / 0.02 ms p95 · memory < 1 MB · deterministic.

## M3 — skill tagger · v1.0.0 · threshold 0.60 · GATE PASSED

Test set: 202 hand-written lines (resume bullets and JD lines) with 263 gold skill spans, **112 of them not in the
lexicon** (HubSpot, AutoCAD, Zendesk…), plus 26 skill-free lines with traps ("go live", "excel at", employers such
as "Joined Stripe as…"). Training: 9,000 synthetic sentences; non-lexicon tools used in training are asserted
disjoint from the test set's, so every unknown test tool is unseen. Metric: exact-match span F1 (declared up front;
proposed gate = lexicon + 3 points).

| | rules (lexicon) | model | deployed (lexicon + non-overlapping model spans ≥ 0.6) |
|---|---|---|---|
| span F1 | 67.7% | 85.9% | **86.9%** |
| precision | 86.0% | 80.9% | 82.3% |
| recall | 55.9% | 91.6% | 92.0% |
| recall on non-lexicon skills | 0.0% | 89.3% | 83.9% |

Latency 0.90 ms mean / 1.56 ms p95 · memory < 1 MB · deterministic. (First run reported 20.4 ms p95 and failed
the latency check — that was the evaluator bug above, not the model.)
Used only to add skills the lexicon misses in job descriptions; `enforce_facts` stays lexicon-only (tested).
Precision drops ~4 points versus the lexicon: some extra spans are generic phrases, which can add a requirement
skill the resume can't match (it then shows as "not found", never as a false "demonstrated").
