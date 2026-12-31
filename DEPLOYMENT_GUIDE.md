# Deployment Guide

This guide covers a controlled Render deployment of the FastAPI application. It does not authorize deployment, production migration, data changes, DNS changes, or traffic switching.

## Required configuration

Set secrets in the hosting provider's secret store, not in source control or committed `.env` files.

| Variable | Requirement |
|---|---|
| `SECRET_KEY` | Required. Use a unique, high-entropy value; never use the example/default value in production. |
| `DATABASE_URL` | Required. Point to the intended persistent database. Confirm the active production database before migration. |
| `ALLOWED_HOSTS` | Required. Comma-separated exact public and deployment hostnames. |
| `SITE_ORIGIN` | Set to the canonical HTTPS origin used for metadata, canonical URLs, and the sitemap. |
| `DEBUG` | Set to `False` in production. |
| `WHATSAPP_NUMBER` | Optional site contact destination; confirm ownership and format before use. |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Required for durable production uploads. Validate upload/read/delete behavior before announcing media support. |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_SENDER`, `SMTP_USE_TLS` | Required for password-reset email delivery. Verify sender and inbox delivery. |
| `GOOGLE_ANALYTICS_ID` | Optional. Analytics loads only after explicit visitor consent; configure only the owner-approved ID and consent policy. |

Use the supplied `render.yaml` for the application build/start commands. The application health endpoint is `/health/`.

## Safe release sequence

1. Confirm the target branch, deployment service, custom domains, environment variables, and active database with the operator.
2. Back up the production database and verify that the backup can be restored. Do not use the local SQLite database as a production backup.
3. Review the Alembic revisions and compare the expected schema with the actual production schema. Stop if the baseline is partial or unexpected.
4. Run `python -m alembic upgrade head` only in an explicitly approved maintenance step after the backup is verified. Do not configure migrations as an automatic startup side effect.
5. Create the first persisted administrator with `python -m app.bootstrap_admin` in a controlled shell after migrations complete.
6. Configure Cloudinary and SMTP, then verify each integration using the operator's approved test assets and mailboxes.
7. Populate and owner-verify the Local Business Profile before relying on its public contact details or LocalBusiness structured data.
8. Smoke-test public pages, booking inquiry flow, login/role boundaries, password reset, media, sitemap, robots, canonicals, and the health endpoint.
9. Confirm rollback readiness and only then let the operator approve traffic switching.

## Rollback and incident response

- Keep a verified database backup and a deployable prior application revision.
- Prefer a forward corrective migration over schema downgrade if new production data has been written.
- Do not delete media assets or database rows as part of rollback unless the operator has reviewed the affected references and approved the action.
- If login, mail, media, or database connectivity fails, report the failure explicitly and keep the affected feature unavailable rather than showing success-shaped fallbacks.

## Current verification limits

The repository tests and an isolated fresh SQLite migration do not verify production data compatibility, Render configuration, DNS, Cloudinary credentials, SMTP delivery, analytics consent behavior with a real property, or a production rollback. These require operator access and explicit approval.
