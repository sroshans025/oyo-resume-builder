# In-house models — AI Resume Builder (Infyro)

AI Resume Builder's models are built entirely by Infyro: no third-party AI services, no pretrained or downloaded
weights, no vendor embeddings. (The one exception outside these models is local Whisper speech-to-text for spoken
interview answers; see `docs/ARCHITECTURE.md`.) Every model is trained from scratch on our own data, is optional at runtime, and is
used only where it measurably beats the existing rules on held-out data.

Measured results: [backend/ml/RESULTS.md](../backend/ml/RESULTS.md). Labelling: [ML_LABELLING.md](ML_LABELLING.md).

## Models

| | Model | Replaces / augments | Technique | Status |
|---|---|---|---|---|
| M1 | Section classifier | `parsing.heading_type` synonym lookup | TF-IDF word + char n-grams, layout & context features, logistic regression | gate passed |
| M2 | Requirement classifier | heading lists / cue regexes in `jobmatch.parse_job_description` | n-grams + current-heading context, two heads (kind, category), sequential decoding | gate passed |
| M3 | Skill tagger | adds skills the lexicon misses in job descriptions | token BIO tagger (word, shape, affix, ±2 window, lexicon as a feature) | gate passed |
| M4 | Skill embeddings | adds related-skill candidates in `match_resume` (only ever "verify") | document co-occurrence → PPMI → truncated SVD (LSA) | gate passed — see curated-subset caveat in RESULTS.md |
| M5 | Bullet quality scorer | `health.check_clarity` weak-bullet / outcome checks | n-grams + layout, five heads (quality + 4 flags) | gate passed after hand-written rows were added to training (failed before) |
| M6 | STAR detector | rubric Structure & Evidence regexes | sentence n-grams + position in answer | gate passed |
| M7 | Parse confidence (entry level) | adds a "check this entry" note to the import review | shape n-grams + what the fixed split produced, logistic regression | gate passed — entry level only, see RESULTS.md |
| M8 | Spelling checker | the fixed `COMMON_MISSPELLINGS` list in the health check and proofreader | in-house vocabulary, edit-distance candidates, character trigram model, logistic classifier | gate passed |
| M9 | Entry tagger | the import parser's split on the first separator | token tagger with segment-aware features (as M3) | gate passed |
| M10 | Evidence matcher | the word-overlap fallback for requirements that name no skill | overlap, tf-idf, character and learned-embedding similarity, logistic regression | gate passed — weak at saying "no evidence" |
| M11 | Rewrite pattern picker | the writing assistant's keyword hints for which verb family to try first | n-grams, logistic regression | gate passed — threshold needs a dev set |
| M12 | Answer specificity | the rubric's single filler-word regex | n-grams + dense cues, logistic regression | gate passed |
| M13 | Role and level reader | (new) keyword rules for the level-fit note | two-head n-gram classifier (family, seniority) | gate passed |

No model generates text. M11 only chooses which verb family the assistant's templates try first. Summaries, bullet rewrites and cover letters come from the offline rule/template
assistant (`apps/intelligence/ai/offline.py`); all of its output passes the Pydantic schemas and `enforce_facts`.

## Architecture

```
backend/ml/
  config.py          paths, seeds, model catalogue, default thresholds
  features/          shared featuriser + TF-IDF vectoriser + NumPy linear model (train == serve)
  models/            one module per model: train() (scikit-learn), Predictor (NumPy), baseline, evaluate
  synth/             synthetic data generators (training split only)
  data_io.py         JSONL I/O, test-split rules, train/test leakage filter
  data/              schemas, hand-written test sets, tiny fixtures (everything else lives in ML_DATA_DIR)
  train.py           python -m ml.train m1 | all
  evaluate.py        python -m ml.evaluate  — rules vs model vs deployed, gates, exit code
  registry.py        artefacts: arrays.npz + meta.json, SHA-256 verified on load, allow_pickle=False
  label.py           labelling CLI
  artefacts/         trained artefacts (git-ignored)
backend/apps/intelligence/ml_runtime.py   cached, thread-safe, fail-closed loader used by the apps
backend/apps/intelligence/ml_data.py      opted-in, de-identified training data export/removal
```

**Runtime contract** (`ml_runtime`): a model is used only if `ML_ENABLED` is on, the model is selected by
`ML_MODELS`, its artefact exists, verifies its checksum, loads and constructs, and — with `ML_MODELS=gated` — its
recorded evaluation gate passed. Each prediction must clear the model's threshold; otherwise the rule-based code
decides, with identical behaviour to before. Runtime needs only NumPy; scikit-learn never loads in the app (tested).
No network access happens at runtime.

**Visibility:** parsing adds a `parse_engine` note; requirements carry `engine` (and `skills_by_model`); health
findings carry `engine`; the interview rubric carries `engine` with per-sentence labels; `AnalysisReport.model_versions`
records which models contributed. The UI shows "Scored by: Infyro models … / rules" on reports and feedback.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `ML_ENABLED` | `0` | master switch |
| `ML_MODELS` | `gated` | `gated` (models whose recorded gate passed), `all`, or a list such as `m1,m6` |
| `ML_ARTEFACT_DIR` | `backend/ml/artefacts` | where trained artefacts live |
| `ML_DATA_DIR` | `~/.infyro-ml/data` | training data — outside the repository |
| `ML_THRESHOLD_M1`…`M13` | 0.80, 0.35, 0.60, 0.55, 0.70, 0.60, 0.50, 0.70, 0.60, 0.50, 0.25, 0.60, 0.60 | per-model confidence thresholds |

## Data

- **Synthetic** (`ml/synth/`): generated from the skill lexicon, compositional templates and noise (typos, casing,
  bullets, punctuation, letter-spaced headings, multi-column artefacts). Always `source: synthetic, split: train`.
- **Hand-written test sets** (`ml/data/test/`): written before training and frozen, ≥ 200 rows per model except M4
  (72 query skills, 256 judgements). They are written by the same author as the generators, so they likely overstate
  real-world accuracy.
- **Opted-in real data**: only from users who turned on *Contribute to model improvement* (default off).
  `python manage.py export_training_data` writes de-identified rows (no personal block; e-mails, phones and links
  scrubbed) to `ML_DATA_DIR/contributed/<HMAC pseudonym>.jsonl`. Withdrawing consent or deleting the account removes
  the file; the data export reports status. Training data is never committed and never logged.
- Leakage guard: any training row whose normalised text appears in a test set is dropped; M3 additionally asserts
  that unknown tools used in training are disjoint from the test set's.

## Training and evaluation

```bash
cd backend
pip install -r requirements-ml.txt
python -m ml.train all              # deterministic (fixed seeds); prints each artefact's SHA-256
python -m ml.evaluate               # table per model; exits 1 if any gate fails; records gates in meta.json
python -m ml.tune m11               # pick a threshold on the DEV set (hand-written, separate from the test set)
python -m ml.crossval m6            # does adding hand-labelled rows to training help? (held-out folds; never the test set)
python -m ml.evaluate --smoke       # CI: pipeline check, never fatal
python -m ml.label stats            # test-set counts
```

Gates (applied to the *deployed* configuration: model when confident, rules otherwise):

| Model | Quality gate | All models |
|---|---|---|
| M1, M2, M6 | macro-F1 ≥ rules + 3 points (M2: mean of kind and category heads) | p95 latency < 20 ms per call |
| M3 | span F1 ≥ lexicon + 3 points | total peak memory < 200 MB |
| M4 | top-5 precision ≥ `lexicon.related()` | deterministic outputs; checksummed artefacts |
| M5 | accuracy ≥ rules and false-"strong" rate < 5 % | |

Thresholds were set before evaluation and were not tuned on the test sets.

## Limits and next steps

- All models are trained on synthetic data only. Real accuracy will differ; re-evaluate as opted-in data and an
  independently labelled test set become available (ideally labelled by someone other than the generator's author).
- M2: the model alone beats the deployed system — tune its threshold on a separate hand-labelled dev set.
- M4: dilutes curated related-skill lists (86 % → 52 % precision on that subset); consider using it only where no
  curated list exists, validated on fresh data.
- M5: failed its false-"strong" gate; needs non-numeric result examples and a dev set for its "strong" policy.
- M7 is entry-level, not whole-document: whole-document parse confidence needs opted-in real resumes and what users change in the import review.
- M10 proposes a bullet for half the requirements that have none, and its threshold could not be validated (the dev set is too small). Thresholds are chosen on the dev sets in `ml/data/dev/` with `python -m ml.tune <model>` — never on the test set; M2 and M11 were set this way. M5 now passes, but only after hand-written rows were added to its training; it is the least proven passing model.
- M8's vocabulary is small (about 6,000 words): rarer misspellings of rarer words are missed (recall 69%).
- A model that fails to improve on the rules at a later evaluation is switched off by the gate (`ML_MODELS=gated`); M5 already is.
