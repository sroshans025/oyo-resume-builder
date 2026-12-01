# Changelog

## 2.0.0

### Added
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
