# SEO Audit

**Checked:** 2026-12-31
**Target:** `https://kashigangaaarti.in/` and its public robots/sitemap endpoints
**Limitations:** No Search Console, Analytics, production logs, authenticated crawl, or verified business records were available. This is a technical snapshot, not an indexing or ranking guarantee.

## Implementation status in this branch

The findings below were recorded from the pre-redesign public site. The code changes in `website-cms-redesign` are not deployed and do not establish current production behavior.

- Root `/` is the canonical homepage; `/home/` redirects to `/`, and shared navigation links directly to the root.
- The sitemap includes the fixed public route list plus published CMS content, uses content modification times for dynamic entries, and omits drafts and routes marked noindex.
- LocalBusiness structured data is emitted only from a saved profile explicitly marked owner-verified and containing required identity/contact/location fields. Unverified profiles emit no LocalBusiness schema.
- Unverified LocalBusiness and FAQPage structured-data blocks were removed from the templates. Visible service descriptions still require owner review.
- Public timing, public seating, and pricing copy now directs visitors to verify current details with the provider; old fixed schedule and sample pricing claims were removed.
- Booking form success now identifies a request as an inquiry, not a confirmed booking or public ticket.

## Findings

| Check | Observation | Action |
|---|---|---|
| Homepage title/description | Present; current public copy is rendered from the root page template. | Owner-review all claims before publishing; keep one concise, accurate title and description per canonical page. |
| Canonical | Root homepage is canonical; `/home/` redirects to `/`. | Recheck apex/www redirects and configured `SITE_ORIGIN` after deployment. |
| Robots | `/robots.txt` allows crawling and points to `/sitemap.xml`. | Preserve while checking staging/admin/private paths stay out of public indexing. |
| Sitemap | Fixed routes plus published CMS entries; dynamic entries use their updated/published date. | Crawl production sitemap URLs after deployment and verify every canonical returns the expected status. |
| Robots/index directives | Public route overrides can disable indexing; drafts are not public. | Test each important URL after deployment and keep admin/authenticated paths out of indexing. |
| Social metadata | Open Graph and Twitter title/description/image metadata are present on homepage. | Use per-page fields and verify social image URL, dimensions, and availability. |
| Structured data | The shared template emits `LocalBusiness` JSON-LD only for an owner-verified profile; template-level LocalBusiness/FAQPage blocks were removed. | Validate generated output with the owner-approved NAP and a live structured-data validator. |
| Business claims | Previously observed metrics, schedule, pricing, and team biographies were not independently substantiated. Numeric schedule/pricing and unverified team biographies were removed from active public templates. | Owner-review remaining service copy and NAP before deployment; never invent metrics, rates, guarantees, or staff biographies. |
| Search visibility | One `site:` search produced no result groups. | Treat as inconclusive. Use Search Console URL inspection, sitemap status, coverage, and server logs to diagnose actual indexing. |
| Dynamic content | CMS pages, service entries, and blog posts can be published; drafts are excluded from public listings and sitemap. | Review editorial workflow, canonical URLs, and indexing behavior with a populated staging database. |
| Content quality | No independently verified pricing, inclusions, availability, or cancellation terms were provided. | Keep all service terms subject to direct confirmation until the business supplies owner-approved policies. |

## Competitor UX review

The public [Varanasi Guru prices page](https://www.varanasiguru.com/prices/) and [booking page](https://www.varanasiguru.com/book-ganga-aarti-in-varanasi/) expose pricing units, inclusions, exclusions, booking logistics, and cancellation terms. [Ganga Aarti Event](https://gangaaartievent.com/booking.html) presents a focused booking page with service-oriented title/description metadata. These are broad UX observations. Do not copy their wording, policies, prices, images, or claims.

## Prioritized work

1. Verify and correct canonical/root-home behavior; ensure sitemap URLs match canonical URLs.
2. Replace static/request-time sitemap generation with content-aware sitemap timestamps.
3. Give every published page/post unique, editable title/description/canonical/social metadata.
4. Validate structured data and owner-approved NAP/service information; omit unsupported aggregate ratings and business metrics.
5. Connect Search Console and analytics only with owner-approved accounts/consent settings; monitor indexing after the operator deploys.

## Validation required after deployment

- Check Search Console property ownership, sitemap fetch status, URL inspection for representative URLs, manual actions, and coverage.
- Crawl every sitemap URL and record HTTP status, canonical target, robots directive, title, description, and structured-data validation.
- Confirm redirects for `/`, `/home/`, `www`, and apex domains do not create chains or loops.
- Re-test sitemap after draft/publish/unpublish operations.
- Compare real Core Web Vitals/field data when available; this audit made no performance score or ranking claim.
