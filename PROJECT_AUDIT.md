# Project Audit

**Audit date:** 2026-12-31
**Repository state:** branch `website-cms-redesign`, based on `7d8d5ce`
**Scope:** local repository, local SQLite database schema/counts, existing tests, and unauthenticated public pages at `https://kashigangaaarti.in/`. No production credentials or database access were used.

## Post-implementation status

The evidence below in the original audit sections is a **pre-change baseline**. The redesign is still an uncommitted local worktree and has not been deployed or pushed. Changes since that baseline include:

- Removed import-time table creation and added Alembic revisions for persisted admin, CMS, SEO, media, and local-business profile records.
- Added persisted administrator/editor accounts, CSRF-protected admin forms, throttling, password-reset support, CMS publishing, Cloudinary-backed media handling, and editable SEO overrides.
- Added an owner-verification workflow for public business contact details and LocalBusiness structured data; the schema is not emitted until the profile is verified and required fields are present.
- Updated the active public copy to remove old fixed timing/pricing claims, unsupported response-time promises, unverified team biographies, and false “booking confirmed” language.
- Current local validation: `python -m pytest -q` → **14 passed**; `python -m compileall -q app tests`, `git diff --check`, and a fresh isolated SQLite Alembic upgrade passed. See [TEST_REPORT.md](./TEST_REPORT.md).
- Live provider setup, real business data approval, production database compatibility, deployment, DNS, and visual browser/accessibility verification remain unverified. See [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md).

## Executive summary

The deployed application and current repository are not the same framework state: the active entry point is FastAPI with server-rendered Jinja templates and SQLAlchemy, while the repository also retains the original Django application. The redesigned local application has an authenticated CMS foundation and explicit migrations; production database contents, provider configuration, email delivery, analytics, Search Console data, and business claim accuracy still require operator/owner verification.

The redesign is feasible without replacing the public application framework. The implementation should evolve the active FastAPI application, preserve existing public URLs and booking behavior, and avoid using the old Django code as an implicit source of current production records.

## Repository and runtime

| Area | Finding | Evidence |
|---|---|---|
| Active web app | FastAPI, Jinja2, SQLAlchemy; public templates are server-rendered. | `app/main.py`, `templates/`, `README.md` |
| Legacy code | Django project/app files remain in the repository alongside the FastAPI app. | `manage.py`, `main/`, `kashi_ganga_aarti/` |
| Database | Local default is SQLite; `DATABASE_URL` can select another database. No production database was accessed. | `app/config.py`, `README.md` |
| Startup/schema | `app/main.py` calls `Base.metadata.create_all(bind=engine)` during import. Alembic has head `0001_initial`; `alembic current` reported no applied revision for the configured local database. | `app/main.py`, `alembic/versions/0001_initial.py` |
| Deploy target | Render web service; its database URL is supplied out-of-band. No persistent media provider or mail/analytics integration is configured in the checked-in service definition. | `render.yaml` |
| Branch/worktree | Work is on `website-cms-redesign`; `.github/` is present as untracked content and was left untouched. | `git status --short --branch` |

## Data and persistence

- The local `db.sqlite3` contains the four legacy tables `main_booking`, `main_galleryimage`, `main_servicereview`, and `main_testimonial`; each had zero rows when table counts were checked.
- This local count does **not** establish whether the deployed database contains customer data. Production data remains unknown and must be preserved through a reviewed, backed-up migration.
- The repository has a local `media/` directory, but no configured durable media service was found. Local filesystem uploads must not be treated as persistent on Render.
- The current SQLAlchemy models cover the legacy booking/gallery/review/testimonial records; the CMS, blog, user/role, and SEO configuration data model is not present.

## Application functionality and admin

- The current automated suite covers public route availability, a booking-page session cookie, a custom 404, and the trusted-host allowlist.
- Admin sign-in checks environment-provided username/password values; the implementation has a PBKDF2 hash option and a plaintext fallback. It does not provide persisted user accounts, roles, password reset delivery, or documented account lifecycle.
- Existing routes include the public home, services, booking, ratings, gallery, about, health, robots, and sitemap endpoints. No blog/CMS publishing workflow is present.
- Baseline validation on this branch: `python -m pytest -q` → **4 passed**; `python -m compileall -q app tests` → completed successfully. Pytest emitted a Starlette/httpx deprecation warning.

## SEO and content audit

Observed on the public homepage and crawl endpoints on the audit date:

- The homepage returns a title, description, canonical URL, Open Graph/Twitter metadata, `robots=index, follow`, and `LocalBusiness` JSON-LD. It also emits geographic/contact metadata and a `meta keywords` field; keyword meta tags are not a useful modern ranking control and should not be treated as the SEO strategy.
- `/robots.txt` allows crawling and points to `/sitemap.xml`.
- `/sitemap.xml` contains 15 fixed URLs. Every URL in the fetched sitemap had the same request-time `lastmod` value; this is not a reliable per-page content modification date. Dynamic blog content is not represented.
- A `site:kashigangaaarti.in` search query returned no result groups. This single search is inconclusive, not proof of de-indexing. Search Console, sitemap processing, URL inspection, and server logs were not available.
- The public templates contain structured data on several pages, but correctness, duplication, and eligibility have not been independently tested against all live routes.
- The public homepage presents `500+` ceremonies, `15+` years, `1000+` families, and a `4.9` rating. No supporting evidence was supplied or found in this repository. These claims must be owner-verified or removed; do not carry them into redesigned content/schema by default.
- The public page includes contact/location assertions in metadata and JSON-LD. The business owner must confirm the currently accurate public NAP (name, address, phone) and service area before these are used as authoritative structured data.
- A live fetch rendered some emoji/symbol text as mojibake in the fetched representation. The cause was not established; verify actual browser rendering and response encoding during implementation rather than assuming it is a source-file defect.

## Competitor observations (patterns only)

Public pages inspected:

- [Varanasi Guru pricing](https://www.varanasiguru.com/prices/)
- [Varanasi Guru Ganga Aarti booking](https://www.varanasiguru.com/book-ganga-aarti-in-varanasi/)
- [Ganga Aarti Event booking page](https://gangaaartievent.com/booking.html)

Observed useful UX patterns include visibly itemized inclusions/exclusions, clear group-size/pricing units, booking steps, practical schedule/logistics, and a written cancellation/refund policy. These are observations only: do not copy their wording, rates, claims, images, brand elements, or policies. The Kashi Ganga owner must provide its own accurate prices, inclusions, availability, cancellation terms, and operational constraints.

## Main implementation risks and responses

| Risk | Required response |
|---|---|
| Unknown production data and unapplied local Alembic revision | Review migration SQL and data compatibility; take/verify a production backup; run migrations only with explicit operator approval. |
| Admin has no persisted users/roles or reset workflow | Add persisted accounts, hashed passwords, role checks, CSRF/session controls, throttling, and configured email-based recovery; do not leave a universal/default credential. |
| Render local filesystem may be ephemeral | Use a configured durable object/media provider for production uploads; make missing provider configuration explicit and document setup. |
| Unverified ratings, volume, tenure, and other business claims | Omit until documentary evidence is approved; never use fabricated testimonials, reviews, or metrics. |
| Dynamic content and canonical/indexing drift | Generate metadata and sitemap from published records; test canonical, robots, status codes, and redirects by route. |
| No access to external service credentials | Implement configuration-driven integrations, test with safe fakes/mocks, and mark live provider verification as blocked until credentials are supplied. |

## Evidence limits

This is a point-in-time audit of local files and publicly accessible pages. It does not include production DB inspection, private repository/cloud settings, Search Console/Analytics, real-user telemetry, Lighthouse/field performance data, inbox delivery, external upload verification, or proof of the advertised business statistics.
