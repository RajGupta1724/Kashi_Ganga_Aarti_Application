# Website and CMS Implementation Plan

**Status:** Local implementation completed through verification handoff on `website-cms-redesign`; production rollout is not approved or performed.
**Baseline:** See [PROJECT_AUDIT.md](./PROJECT_AUDIT.md). The active application is FastAPI/Jinja/SQLAlchemy; this plan does not replace it with Django or remove the retained legacy Django sources.

## Goals and boundaries

Deliver the responsive public redesign and an authenticated CMS for pages, services, gallery media, blog posts, metadata, and site settings while preserving existing public URLs, booking behavior, and data. Add durable media storage, admin roles, password lifecycle, SEO controls, and focused automated coverage. Produce an admin guide, deployment/configuration guide, SEO audit and keyword mapping, 90-day editorial calendar, and test report.

No production deployment, DNS change, live data migration, content publication, or destructive cleanup is included without explicit approval. Production database state is unknown. Unsupported business metrics/reviews and unapproved prices, contact details, service claims, or policies must not be invented.

## Current phase status

| Phase | Status |
|---|---|
| 0 — Baseline and safety | Completed; baseline audit and tests recorded. |
| 1 — Database lifecycle and schema foundation | Implemented; app import no longer creates tables. Fresh-database migration was tested; production schema/data compatibility remains unverified. |
| 2 — Admin identity, authorization, and recovery | Implemented and covered by local tests; SMTP delivery is not live-verified. |
| 3 — CMS and editorial workflow | Implemented for CMS page/service/blog entries, media, SEO, and review moderation. Existing hard-coded template copy remains owner-reviewable and does not all edit through the CMS. |
| 4 — Durable media | Cloudinary integration and validation implemented; live provider persistence is not verified without credentials. |
| 5 — SEO and discoverability | Canonical/robots/sitemap controls and owner-verified LocalBusiness profile implemented; production crawl and Search Console checks remain pending. |
| 6 — Responsive visual redesign and accessibility | Shared visual theme and template updates implemented; manual browser/viewport/accessibility review remains pending. |
| 7 — Verification and handover | Automated checks passed and operator/admin/SEO documentation added; provider and production checks remain pending. |

## Dependency order and gates

### Phase 0 — Baseline and safety

- Preserve the current public route inventory, template behavior, booking flow, and trusted-host behavior with focused tests.
- Keep any existing/untracked user files out of the changes unless they are explicitly in scope.
- Record environment variables and provider prerequisites without printing or committing secret values.

**Gate:** Existing four tests pass; public route contracts are captured; no production action is taken.

### Phase 1 — Database lifecycle and schema foundation

- Remove database DDL from application import/startup; make Alembic the schema-change mechanism.
- Add explicit models and reviewed migrations for persisted administrators/roles, content/pages, services, blog posts/taxonomies, SEO metadata, media references, and site settings as required by the existing behavior.
- Preserve the existing booking/gallery/review/testimonial tables and their identifiers/data. Avoid destructive renames or implicit drops.
- Make SQLite local development and the configured production database path both migration-testable.

**Gate:** Fresh-database upgrade, upgrade-from-current-schema, and data-preservation tests pass. Production migration remains an operator-run, backed-up step.

### Phase 2 — Admin identity, authorization, and recovery

- Replace environment-wide admin password login with persisted users and explicit roles (at minimum administrator/editor).
- Store one-way password hashes; enforce role checks server-side for every mutating route.
- Add secure session-cookie settings, CSRF protection for state-changing forms, login throttling, safe logout, and audit-relevant account status controls.
- Add password reset tokens with expiry and one-time use; send only through explicitly configured SMTP/provider settings. Make unconfigured delivery a visible setup error, not a fake success.

**Gate:** Tests prove unauthenticated access is denied, role boundaries hold, CSRF-invalid writes fail, and reset tokens expire/cannot be reused.

### Phase 3 — CMS and editorial workflow

- Provide admin CRUD for public pages, services, gallery entries, blog posts, categories/tags, SEO fields, and approved site settings.
- Support draft/published state, unique slugs, validation, safe HTML rendering, preview, and publication timestamps.
- Keep booking submissions and existing public routes compatible; ensure admin edits cannot silently rewrite unrelated legacy records.
- Supply initial content as factual, owner-reviewable drafts only. Do not invent customer testimonials, prices, statistics, or service guarantees.

**Gate:** Draft content is not public or indexed; published content is reachable at its canonical URL and correctly reflected in public listings.

### Phase 4 — Durable media

- Integrate one durable provider (Cloudinary is the proposed default) behind validated server-side configuration; keep local test/dev behavior explicit.
- Validate file size, detected MIME/type, image dimensions where applicable, and allowed video formats; generate safe names and store provider identifiers/URLs in the database.
- Define replacement/deletion behavior so content references are not orphaned and provider failures are reported.
- Do not claim production persistence until a configured provider has passed an upload/read/delete smoke test.

**Gate:** Unit tests cover invalid files and provider failures; configured integration test proves media remains retrievable outside the application process.

### Phase 5 — SEO and discoverability

- Make title, description, canonical, social metadata, indexability, and structured data editable with safe defaults and validation.
- Produce canonical URLs from one configured site origin; avoid duplicate root/home canonical variants and unintended redirect loops.
- Generate the sitemap from canonical public pages and published posts only, with genuine modification dates; retain a correct robots endpoint.
- Validate route status, canonical, metadata, structured data, internal links, and sitemap consistency. Remove unsubstantiated `LocalBusiness` fields/claims pending owner confirmation.
- Implement the initial keyword-to-page mapping and publish no unsupported claim or competitor-derived wording.

**Gate:** Automated checks assert sitemap URLs return canonical 200 pages, drafts are excluded, and metadata/schema agree with the rendered page.

### Phase 6 — Responsive visual redesign and accessibility

- Update shared templates and CSS to the requested saffron/maroon/gold/cream direction, responsive navigation, readable typography, accessible contrast, visible booking/contact actions, and mobile-first layouts.
- Keep page content server-rendered and preserve existing route names/redirect expectations.
- Test key widths and keyboard/focus behavior, image alt text, form labels/errors, and reduced-motion behavior.

**Gate:** Public templates render without regressions; responsive and accessibility checks are documented. Do not replace meaningful content with decorative placeholder claims.

### Phase 7 — Verification and handover

- Run focused tests after each phase, then the full repository test suite and compile/syntax checks.
- Add a test report that distinguishes automated results from blocked live integrations and manual checks.
- Deliver `ADMIN_USER_GUIDE.md`, `DEPLOYMENT_GUIDE.md`, `SEO_AUDIT.md`, `SEO_KEYWORD_MAPPING.md`, and `CONTENT_CALENDAR.md`.
- Document environment keys, backups/migrations, account bootstrap and recovery, provider setup, rollback, and post-deploy smoke checks.

**Gate:** Build/test evidence is green or explicitly itemized; no secret values are committed; production rollout instructions require an operator to approve the backup and migration.

## Acceptance criteria

1. Existing public URLs, booking behavior, host allowlist, and legacy data remain compatible.
2. No schema creation/migration is triggered by importing the app; schema changes are explicit and repeatable.
3. Admin pages and writes require authenticated, authorized users; password reset does not reveal account existence or claim success when delivery is unavailable.
4. CMS drafts remain private; published content controls public routes, metadata, and sitemap inclusion.
5. Uploaded media has a configured durable production path and invalid uploads/provider errors are surfaced.
6. Mobile layouts, accessible form/navigation behavior, canonical metadata, sitemap, robots, and structured data are covered by tests or clearly recorded manual evidence.
7. Unsupported business claims are removed or held for owner verification; reviews/testimonials and rates are never fabricated.
8. Deployment/data migration is documented but not run against production without explicit operator authorization.

## Decisions and operator inputs

- **Durable media:** Cloudinary proposed; provider account and API credentials are required for live verification.
- **Password recovery:** SMTP/provider configuration and verified sender are required for delivery tests.
- **Analytics:** No tracking identifier or consent policy was supplied. Add no active tracking by default; configure only after the owner supplies the approved property ID and consent requirements.
- **Business content:** Owner approval required for NAP, service area, ceremony details, pricing, availability, refund/cancellation terms, and any numerical proof.
- **Production data:** Operator must identify the active DB, arrange backup/restore verification, and approve migration timing.
