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

Create or update tables with SQLAlchemy or Alembic:

```powershell
python -m alembic upgrade head
```

## Administrator

Set `ADMIN_USERNAME` and `ADMIN_PASSWORD_HASH`, then open `/admin/login/`.

Generate a password hash:

```powershell
python scripts/create_admin_hash.py
```

The generated hash is the value of `ADMIN_PASSWORD_HASH`.

## Tests

```powershell
python -m pytest -q
```

## Render deployment

Use the supplied `render.yaml`.

- Build: `pip install -r requirements.txt`
- Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health: `/health/`
- Set `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `ADMIN_USERNAME` and `ADMIN_PASSWORD_HASH`.

Run database migrations in a controlled Render shell or build step before traffic is switched. Do not execute the migration automatically against production.

## SEO and public routes

The application preserves the public page URLs, `/robots.txt`, `/sitemap.xml`, static assets and server-rendered templates.
