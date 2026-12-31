# Kashi Ganga Aarti Application

FastAPI, Jinja2 and SQLAlchemy application for Kashi Ganga's Ganga Aarti booking website.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Open `http://127.0.0.1:8000/`.

## Database

The default local database is SQLite. Set `DATABASE_URL` for PostgreSQL:

```text
DATABASE_URL=postgresql://user:password@host:5432/database
```

Apply schema migrations before starting the application:

```powershell
python -m alembic upgrade head
```

Application import does not create or alter database tables. The Render start command applies pending Alembic migrations before launching the web process. Back up the production database before the first deployment with this behavior enabled; a failed migration stops startup instead of serving against a partial schema.

## Administrator

For local development, create the first administrator interactively after migrations:

```powershell
python -m app.bootstrap_admin
```

The command prompts for credentials without echoing the password. On Render, set `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_EMAIL`, and `BOOTSTRAP_ADMIN_PASSWORD` as dashboard secrets. Startup creates that administrator only if no administrator exists; unset/remove those secrets after creation. If all three are absent, bootstrap is skipped. Additional editor/admin accounts can be managed at `/admin/users/`. Password reset email requires the `SMTP_*` settings.

Admin sessions use persisted users and scrypt password hashes. Do not configure a shared default password.

## CMS and media

- Admin content tools: `/admin/content/`, `/admin/media/`, and `/admin/seo/`.
- Owner-verified public contact and local structured-data settings: `/admin/seo/local-business/`.
- Content is plain text (HTML is escaped); drafts are not public or included in the sitemap.
- Production media upload requires `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, and `CLOUDINARY_API_SECRET`.
- Gallery images are uploaded as inactive and must be reviewed/published from the admin dashboard.
- Optional GA4 tracking requires `GOOGLE_ANALYTICS_ID` and loads only after visitor consent.

## Tests

```powershell
python -m pytest -q
```

## Render deployment

Use the supplied `render.yaml`.

- Build: `pip install -r requirements.txt`
- Start: `python -m alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health: `/health/`
- Set `SECRET_KEY`, `DATABASE_URL`, and `ALLOWED_HOSTS`; create a persisted administrator as described above.

Set the `SMTP_*` values for password recovery and `CLOUDINARY_*` values for persistent media. Optionally set `SITE_ORIGIN` and `GOOGLE_ANALYTICS_ID`.

The Render start command applies pending migrations and then runs the one-time administrator bootstrap from the configured `BOOTSTRAP_ADMIN_*` secrets before starting the web process. Back up and verify restore of the production database before deploying this behavior. Remove the bootstrap secrets after the administrator has been created; future starts skip account creation when an administrator already exists.

## SEO and public routes

The application preserves the public page URLs, `/robots.txt`, `/sitemap.xml`, static assets and server-rendered templates.
Public LocalBusiness structured data is emitted only after an administrator marks the stored business profile owner-verified. Public event schedules, public seating, and pricing are not guaranteed by this site; verify those details directly with local providers.

## Operational guides

- [Admin user guide](./ADMIN_USER_GUIDE.md)
- [Deployment guide](./DEPLOYMENT_GUIDE.md)
- [Test report](./TEST_REPORT.md)
- [SEO audit](./SEO_AUDIT.md)
- [SEO keyword mapping](./SEO_KEYWORD_MAPPING.md)
- [Content calendar](./CONTENT_CALENDAR.md)
