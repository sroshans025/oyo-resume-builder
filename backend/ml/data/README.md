# ml/data

Only three things live in the repository here:

| Folder | Contents |
|---|---|
| `schemas/` | JSON Schemas for every dataset row type |
| `test/` | **Hand-written** held-out test sets, one `mN.jsonl` per model (`source: "hand"`, `split: "test"`) |
| `fixtures/` | Tiny training fixtures used by CI to prove the pipeline runs |

Everything else — synthetic data and opted-in real data — lives **outside the repository** in `ML_DATA_DIR`
(default `~/.infyro-ml/data`):

```
ML_DATA_DIR/
  synthetic/mN.jsonl     python -m ml.synth all
  train/mN.jsonl         extra hand-labelled training rows (python -m ml.label … --train)
  contributed/*.jsonl    python manage.py export_training_data (opted-in users only, de-identified)
```

## Row format (JSONL, one object per line)

Common fields: `text`, `source` (`synthetic` | `hand` | `opted_in`), `split` (`train` | `dev` | `test`).

| Model | Label fields | Context fields |
|---|---|---|
| m1 section classifier | `label` ∈ none, summary, experience, education, skills, projects, certifications, awards, volunteering, publications, languages, references | `pos` (0–1), `prev`, `next`, `doc` |
| m2 requirement classifier | `kind` ∈ required, preferred, responsibility, other; `category` ∈ skill, experience, education, soft, other | `heading` (last heading seen, `""` if none), `doc` |
| m3 skill tagger | `spans`: `[[start, end], …]` character offsets of each skill mention | — |
| m4 related skills | `skill`, `related` (list of skills a reviewer considers related) | — |
| m5 bullet scorer | `label` ∈ weak, ok, strong; `has_result`, `has_metric`, `starts_with_verb`, `vague` ∈ 0/1 | — |
| m6 STAR detector | `label` ∈ situation, task, action, result, none | `answer` (id of the answer it came from) |

## Rules (enforced in `ml/data_io.py`)

- Test rows must be `source: hand` or `opted_in` and `split: test`. Synthetic rows never enter a test split.
- Any training row whose normalised text equals a test row is dropped before training.
- No real user content is ever committed; opted-in rows are de-identified and stay in `ML_DATA_DIR`.

How to label: [docs/ML_LABELLING.md](../../../docs/ML_LABELLING.md).
