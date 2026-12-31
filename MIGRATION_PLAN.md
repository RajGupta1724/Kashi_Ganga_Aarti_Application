# FastAPI Migration Plan

## Existing architecture
- Django 4.2 monolith with one `main` application.
- SQLite is the default development database; production supports `DATABASE_URL` or PostgreSQL environment variables.
- Public routes are server-rendered Django templates for bookings, reviews, gallery, services, legal and SEO pages.
- Data models: `Booking`, `Testimonial`, `ServiceReview`, `GalleryImage`.
- Administrative capabilities use Django Admin with booking, testimonial, review and gallery management.
- Static assets live in `static/`; media defaults to `media/`.

## Proposed architecture
- FastAPI monolith with Jinja2 templates and one SQLAlchemy database session.
- SQLAlchemy 2.x models and Alembic migrations.
- Pydantic settings and request validation.
- Starlette signed-cookie sessions for secure administrator authentication.
- A custom `/admin/` dashboard.
- Synchronous SQLAlchemy operations, matching the existing application.

## Route preservation
Preserve `/`, `/home/`, `/ratings/`, `/health/`, `/services/`, five service landing pages, `/gallery/`, `/about/`, `/booking/`, `/booking/success/`, three SEO pages, `/disclaimer/`, `/privacy-policy/`, `/robots.txt`, `/sitemap.xml`, and `/media/`/static behavior.

## Database migration
- Baseline the migrated SQLAlchemy schema against the Django table names and column shapes.
- Preserve Django's `main_booking`, `main_testimonial`, `main_servicereview`, and `main_galleryimage` table names.
- Use PostgreSQL in production and SQLite for local/testing when compatible.
- Require a separate backup and staging validation before production data transfer.
- Provide dry-run and count verification in `scripts/migrate_django_data.py`.

## Risks
- Existing production database metadata and passwords must be supplied through environment variables.
- Django password hashes belong to the Django auth user table and require a compatible migration or reset.
- Uploaded media may exist outside the repository and must be copied to persistent storage.
- Template tags and Django form widgets require a Jinja2 conversion.

## Implementation phases
1. Analyze and document the existing repository.
2. Add FastAPI, SQLAlchemy, Jinja2 and session foundations.
3. Convert models and data validation.
4. Convert templates and public routes.
5. Implement custom administrator authentication and CRUD.
6. Add migration, SEO and security behavior.
7. Run automated and live-application comparisons.
