# Security Policy

## Supported Scope

AQVERA is in active development. Security reports are accepted for the current `main` branch.

## Reporting a Vulnerability

Please **do not disclose vulnerabilities in public issues, discussions, or pull requests.**

Report privately by contacting the repository maintainer through the GitHub account that owns this repository. Include:

- A description of the issue and its impact.
- Steps to reproduce, or a minimal proof of concept.
- Affected files, endpoints, or components.
- Any suggested remediation.

You will receive an acknowledgement as soon as reasonably possible. Please allow time for a fix before public disclosure.

## Security Model (Summary)

- **Secrets are environment-only.** Provider keys, database URLs, SMTP credentials, and JWT signing keys are read from environment variables. `.env` files are git-ignored; only `backend/.env.example` with placeholders is tracked.
- **Authentication is mandatory.** Protected endpoints require a valid JWT bearer token. There is no development-user fallback.
- **Ownership isolation.** Courses, materials, conversations, notes, decks, assessments, and mastery records are scoped to their authenticated owner.
- **Uploaded documents are untrusted.** Instructions found inside user materials must never override system policy. Extracted content is treated as data.
- **AI output is validated** against structured contracts before it is used.
- **Credentials never leave the server.** The credential manager reports configuration state and masked identifiers, never secret values.
- **Least data to providers.** PII sent to external AI providers should be minimized.

## Before Any Deployment

1. Generate a unique `SECRET_KEY` (`python -c "import secrets; print(secrets.token_hex(32))"`).
2. Set `DEBUG=false` and an explicit `APP_ENV`.
3. Restrict `CORS_ORIGINS` to trusted origins.
4. Use PostgreSQL instead of SQLite and a managed secrets store.
5. Configure provider spending ceilings in the provider dashboards.
6. Serve the API over HTTPS only.

## Secret Handling Rules for Contributors

- Never commit `.env` files, databases, dumps, uploads, keys, certificates, logs, or service-account JSON.
- Never paste real credentials into issues, pull requests, screenshots, or documentation.
- Do not add provider keys to frontend code or `NEXT_PUBLIC_*` variables.
- If a secret is accidentally committed, rotate it immediately — removing the file is not sufficient.
