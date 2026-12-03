# Changelog

## 2.0.0

### Added
- **One-page resumes.** The preview, print view, PDF and Word export all shrink the text (down to 60%, then compact spacing)
  until the resume fits a single page, so what you see is what you export.
- **Spoken interview answers.** A *Record answer* button in interview practice records from the microphone and transcribes it
  with OpenAI's open-source Whisper model (faster-whisper), run on the server: no audio leaves it, none is stored, and the
  transcript lands in the editable answer box before feedback. Configure with `WHISPER_*` settings; the first use downloads the model.
- **18 resume templates** across Classic, Modern, Compact, Executive, Graduate, Corporate, Creative, Minimal, ATS-friendly,
  Tech, Finance, Consulting, Healthcare, Academic, Sales and Legal, with new style options (heading bands and underlines,
  a heavy header rule, upper-case names, dash and square bullets) supported in the preview, PDF and Word export.
- **In-house models M1–M13** (section, requirement, skill, bullet, STAR, spelling, entry, evidence, role and level, and more),
  trained from scratch with no third-party AI, each optional, gated by an evaluation against the rules and falling back
  to them. Results and limits: `backend/ml/RESULTS.md`.
- Opt-in "Contribute to model improvement" consent, with export and deletion support.
- One-command local start (`npm run dev`), CI for the API, the models and the web app.
- Social-preview metadata, `robots.txt` and an optional sitemap step for publishing.

### Changed
- New visual design and logo; fonts are self-hosted (no requests to Google).
- The AI provider is the built-in offline assistant only; the external provider and its package were removed.

### Fixed
- Wording and consent copy now describe what the product actually does.
