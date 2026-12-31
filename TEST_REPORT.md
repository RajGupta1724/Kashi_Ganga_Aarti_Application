# Test Report

**Run date:** 2026-12-31
**Environment:** Local Windows development environment; Python 3.12 was present in the test runtime. Tests use an isolated temporary SQLite database.

## Automated checks

| Check | Result |
|---|---|
| `python -m pytest -q` | **14 passed** |
| `python -m compileall -q app tests` | Passed |
| `git diff --check` | Passed |
| `python -m alembic upgrade head` against a newly created temporary SQLite database | Passed |
| Isolated Uvicorn homepage probe | HTTP 200; no LocalBusiness schema was emitted without a verified profile. |

Coverage includes public routes, host allowlisting, persisted admin login and role boundaries, CSRF-protected admin operations, safe CMS publication/draft sitemap behavior, SEO overrides, verified LocalBusiness output, reset-token reuse, login throttling, media signature checks, and review moderation.

Two non-failing warnings remain in the test output: Starlette's TestClient reports an `httpx` deprecation, and SQLAlchemy warns about existing `datetime.utcnow()` model defaults.

## Not verified in this run

- Production database schema/data compatibility or a production backup restore.
- Render deployment, DNS, or external traffic switching.
- Live Cloudinary uploads/deletes, SMTP delivery, or GA4 behavior with an owner-approved property.
- Manual responsive/browser review or accessibility audit. A local HTTP probe returned 200, but the browser smoke test could not launch because the Playwright Chromium binary is not installed; no browser download was authorized.
- Owner confirmation of public NAP, staff, service inclusions, pricing, availability, cancellation terms, or public event schedules.

No production database, deployment, DNS, or third-party credentials were accessed or changed.
