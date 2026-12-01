# Security policy

## Reporting a vulnerability

Please report security problems **privately**. On GitHub use **Security → Report a vulnerability** on this repository;
do not open a public issue. Include what you found, how to reproduce it and the impact you expect. We aim to
acknowledge a report within three working days and to tell you what we will do about it within ten.

Please do not access other people's data, run denial-of-service tests, or test against a live deployment you do not
operate.

## What is in scope

The API (`backend/`), the web app (`frontend/`), the export and import code, and the deployment files. A vulnerable
dependency we have not updated is also a valid report.

## How the application protects users (summary)

Session cookies are HttpOnly, SameSite and Secure in production; CSRF protection is on for the API; uploads are
validated by type, size and content and stored privately behind short-lived links; share links are scoped, expiring and
revocable; passwords use Django's hashers with throttled login; responses carry a strict Content-Security-Policy; the
in-house models run locally and nothing is sent to third-party AI services. Details: `docs/ARCHITECTURE.md` and
`docs/DEPLOYMENT.md`.
