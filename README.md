# AI Resume Builder

Build resumes with a page-accurate live preview, check them against clear ATS and quality rules, tailor them to job
descriptions, and export text-selectable PDF and Word files. Around the resume sits the rest of a job search:
cover letters, an application tracker, interview practice, a skill planner and a document vault.

No third-party AI: writing help comes from a built-in assistant that works only from the user's own facts, and
parsing, matching and interview scoring can use optional models Infyro trains in-house from scratch.

| | |
|---|---|
| **Web app** | React 18, TypeScript, Vite 6, Tailwind CSS 4, Radix UI, TanStack Query, dnd-kit, Framer Motion |
| **API** | Python, Django 6, Django REST Framework, drf-spectacular (OpenAPI) |
| **Database** | SQLite locally (zero setup) · PostgreSQL in production |
| **Documents** | ReportLab (PDF) and python-docx (Word) export; pypdf / python-docx import |
| **Assistant & models** | Built-in offline assistant · optional in-house models (NumPy inference, scikit-learn training) |
| **Background jobs** | In-process by default · Celery + Redis when configured |

---

## Quick start

**You need:** [Node.js 18+](https://nodejs.org/) and [Python 3.10+](https://www.python.org/downloads/)
(on Windows, tick “Add python.exe to PATH”). Nothing else — no database server, Redis or API key.

```bash
npm run dev
```

That's it. Or, if you prefer: `./startdev.sh` (macOS/Linux) · `startdev.cmd` (Windows).

The first run takes a minute or two. The command:

1. Checks your Node.js and Python versions, with clear instructions if one is missing.
2. Creates `backend/.venv` and installs the Python packages; installs the web app's packages. These steps are
   skipped on later runs unless `requirements*.txt` or `package-lock.json` changed.
3. Creates `backend/.env` from `.env.example` with a freshly generated secret key (never overwrites an existing one)
   and checks the settings.
4. Applies database migrations and, on the very first run, creates a demo account with sample data.
5. Picks free ports (8000 / 5173 by default), starts the API and the web app together — plus a Celery worker if you
   configured a Redis broker — waits until both are healthy, and prints:

```
──────────────────────────────────────────────────────────
  AI Resume Builder is running  (development, hot reload)
──────────────────────────────────────────────────────────
  App        http://localhost:5173
  API        http://127.0.0.1:8000/api/
  API docs   http://127.0.0.1:8000/api/docs/
  Demo login demo@infyro.local  ·  Demo-Account-2026
```

Press **Ctrl+C** to stop everything. Emails (password resets, reminders) are printed in the `api` log.

### All commands

Run from the project root:

| Command | What it does |
|---|---|
| `npm run dev` | Set up anything missing, then start API + web app with hot reload |
| `npm run setup` | Only install/verify dependencies, `.env` and the database |
| `npm start` | Production build of the web app served with the API (no hot reload) |
| `npm run build` | Type-check and build the web app into `frontend/dist` |
| `npm run lint` | ESLint + TypeScript (web) and Ruff lint + format check (API) |
| `npm test` | Vitest (web) and pytest (API) |
| `npm run check` | Lint, migration check, all tests and the production build — run before committing |
| `npm run seed:demo` | Re-create the demo account (`python manage.py seed_demo --remove` deletes it) |

Flags for `npm run dev -- …`: `--seed` (re-create the demo account), `--no-seed`, `--skip-install`.
Ports can be preferred with `API_PORT=9000 WEB_PORT=3000 npm run dev`.

---

## Configuration

All settings live in `backend/.env` (created for you; documented in [backend/.env.example](backend/.env.example)).
Secrets stay on the server — nothing in `.env` is exposed to the browser. Restart `npm run dev` after editing it.

### Optional: in-house models

```bash
cd backend
pip install -r requirements-ml.txt   # training only
python -m ml.train all               # train M1–M13 from scratch (deterministic, synthetic data)
python -m ml.evaluate                # compare with the rules on hand-written test sets; records gates
```

Then set `ML_ENABLED=1` in `backend/.env`. With `ML_MODELS=gated` (default) only models that beat the rules are
loaded; anything missing or failing falls back to the rules. Users' content is used for training only if they turn
on **Contribute to model improvement** (off by default). Details: [docs/ML.md](docs/ML.md), results:
[backend/ml/RESULTS.md](backend/ml/RESULTS.md).

### Optional: PostgreSQL and Redis

```ini
DATABASE_URL=postgres://USER:PASSWORD@localhost:5432/infyro
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_TASK_ALWAYS_EAGER=0       # npm run dev then also starts a Celery worker
```

For real email delivery set the `EMAIL_*` SMTP variables.

---

## Features

**Resume builder**
- Guided sections: personal details (with per-resume privacy toggles), summary, experience, education, skills,
  projects, certifications, languages, awards, volunteering, publications, references and custom sections.
- Drag-and-drop (and keyboard) section ordering; show/hide sections; add, remove and reorder entries.
- Live, page-accurate preview that keeps the resume to **one page** (the text shrinks to fit; preview, print, PDF
  and Word all match), with page-break markers if it still spills; debounced autosave with conflict detection
  between tabs, plus Ctrl/⌘+S; edits are flushed if you leave the editor mid-debounce.
- Start blank, from **9 profession-specific examples**, or by **importing** a PDF, Word file or **LinkedIn profile
  PDF** (More → Save to PDF), reviewed before anything is saved.
- Create, rename, duplicate for a role, archive, delete; search, filter by status/template, sort; grid or list view.
- Immutable **version history** of content *and* design, with side-by-side diffs and restore.

**Design**
- 9 single-column, ATS-safe templates: Clarity (classic), Meridian (modern), Atlas (compact), Summit (executive),
  Launch (graduate), Ledger (corporate), Canvas (creative), Folio (minimal), Plainview (strict ATS).
- Per-resume customisation: accent colour, typeface, text size, spacing, header layout (stacked / split / banner),
  heading style, date alignment, **A4 or US Letter**.

**Checks and tailoring**
- Live **Review** panel: quality score, **ATS compatibility checks**, completeness, and prioritised suggestions that
  jump to the right section — refreshed on every save.
- **Tailor** panel: paste a job description to see which keywords your resume proves, only lists, or misses.
- Full health reports and job-match reports with evidence, a tailoring checklist and a documented formula.

**Export and sharing**
- Text-selectable **PDF** and editable **Word** export (saved to the document vault), and a **print** view with the
  right page size and margins.
- Private share links: view or comment, optional single recipient, expiry from 1 day to 1 year, contact details
  hidden by default, optional **PDF download**, revocable any time.

**Workspace**
- Dashboard with quick actions, stats, recent resumes with completion, next steps, pipeline and deadlines.
- ⌘K / Ctrl+K command palette for pages, resumes and actions; light, dark and system themes.
- Cover letters, application tracker (board/list, reminders), interview practice (role-aware questions,
  14 sample roles, spoken answers, STAR builder, rubric), skill planner, portfolio, document vault, account settings, data export and account deletion.

---

## Tests and quality

```bash
npm run check
```

- **API:** 91 pytest tests — auth and per-user isolation, resumes, versions, design validation, every template and
  layout rendered to PDF/DOCX with text extraction, ATS checks, live scoring, keyword matching, examples, references,
  share-link downloads and privacy, uploads incl. LinkedIn layout parsing, AI guardrails, privacy export/deletion.
- **Web:** Vitest unit tests for the API client, forms, preview layouts and command palette; ESLint; strict TypeScript.
- **End-to-end:** `e2e/smoke_test.py` drives a real browser through the main journeys (see the file for options).

---

## Troubleshooting

| Problem | Fix |
|---|---|
| “Python 3.10 or newer was not found” | Install Python and make sure it's on PATH, or set `PYTHON=/path/to/python`. On Windows, disable the Microsoft Store “App execution alias” for python if it intercepts the command. |
| A Python package fails to compile | The script installs with `--prefer-binary`; if it still fails, upgrade Python to a version with wheels for your platform, then delete `backend/.venv` and run again. |
| Port already in use | The script picks the next free port automatically and prints the URL it used. |
| Database errors after pulling changes | `npm run setup` applies new migrations. |
| “This resume changed in another tab” | Two tabs edited the same resume. Choose *Reload latest* or *Keep mine & overwrite*. |
| PDF banner colour missing when printing | Enable “Background graphics” in the print dialog (the exported PDF always includes it). |

---

## Production

```bash
cp backend/.env.example backend/.env   # set DJANGO_SECRET_KEY, DJANGO_DEBUG=0, SECURE_COOKIES=1, AI settings
docker compose up --build              # http://localhost:8080 — PostgreSQL, Redis, API, worker, beat, nginx
```

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for HTTPS, object storage, backups and the production checklist, and
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) / [docs/API.md](docs/API.md) for internals. Live API docs are at
`/api/docs/`.


Before going live, work through the launch checklist in [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) (domain and HTTPS, database, backups, email, monitoring, legal). See also [SECURITY.md](SECURITY.md) and [CHANGELOG.md](CHANGELOG.md).

## Known limitations

- **Not security-audited.** No penetration test, legal or privacy review, or load test has been done; the privacy and
  terms pages are drafts.
- **Scores are prototypes.** Quality, ATS and match formulas are documented and tested for consistency but not
  calibrated against hiring outcomes, and don't reproduce any specific applicant tracking system.
- **Parsing is heuristic.** Common single-column layouts and LinkedIn's PDF export are handled; complex multi-column
  designs and scanned PDFs are flagged rather than solved (no OCR). Users review every import.
- **Models are trained on synthetic data** and evaluated on author-written test sets; real-world accuracy will
  differ. all thirteen currently pass their gates, M10 and M5 with known weaknesses (see backend/ml/RESULTS.md).
- **Preview vs. PDF:** both use the same type sizes and metric-compatible fonts (Arial/Times or Liberation), so line
  breaks normally match; the browser preview is a close rendition, not a byte-identical one.
- **Docker stack not run here** (Docker isn't installed on the development machine); tests ran on SQLite.
- **Billing** is presentation only — no payments or plan enforcement.

## Project structure

```
package.json         one-command scripts (dev, setup, start, build, lint, test, check)
scripts/             dev.mjs (startup orchestration), tasks.mjs (lint/test/check), lib.mjs
backend/
  infyro/            settings, urls, celery
  apps/resumes/      content schema, design options, templates, examples, PDF/DOCX renderers, versions
  apps/documents/    uploads, validation, parsing, LinkedIn import, private storage, vault
  apps/intelligence/ AI adapter & guardrails, health check, ATS checks, job matching
  apps/workspace/    cover letters, applications, reminders, notifications, dashboard
  apps/career/       interview practice, learning plans, portfolio
  apps/governance/   sharing, comments, cohorts, admin console, privacy export/delete
  apps/accounts/     users, profiles, sessions, auth
  tests/             pytest suite
frontend/src/
  components/ui/     design system (buttons, forms, overlays, feedback, layout)
  components/layout/ app shell, public layout, command palette
  components/resume/ preview renderer, section editors, design / review / tailor panels, Writing Studio
  pages/             public/ and app/ routes
  lib/               API client, auth & theme, types, utilities
```
