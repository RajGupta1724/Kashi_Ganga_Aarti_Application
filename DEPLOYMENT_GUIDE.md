# Deployment Guide

This guide covers a controlled Render deployment of the FastAPI application. It does not authorize DNS changes or traffic switching.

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
| `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD` | Optional one-time first-admin setup. Set all three as Render secrets before the initial start; use a 12+ character password and remove the secrets after account creation. |

Use the supplied `render.yaml` for the application build/start commands. The start command runs `python -m alembic upgrade head` before starting Uvicorn. The health endpoint is `/health/`.

## Safe release sequence

1. Confirm the target branch, deployment service, custom domains, environment variables, and active database with the operator.
2. Back up the production database and verify that the backup can be restored before deploying the automatic migration start command. Do not use the local SQLite database as a production backup.
3. Review the Alembic revisions and compare the expected schema with the actual production schema. The baseline migration stops if the existing schema is partial or missing required columns.
4. Deploy the reviewed revision. Render applies pending migrations at service start before Uvicorn. If a migration fails, startup exits; check Render logs and do not bypass the failure or point the app at an unverified schema.
5. To create the first persisted administrator automatically, configure all three `BOOTSTRAP_ADMIN_*` secrets before service startup. The start command creates an administrator only when one does not already exist. Remove these secrets after creation. If the variables are absent, the service starts without creating an account; if only some are present, startup exits with a configuration error.
6. Configure Cloudinary and SMTP, then verify each integration using the operator's approved test assets and mailboxes.
7. Populate and owner-verify the Local Business Profile before relying on its public contact details or LocalBusiness structured data.
8. Smoke-test public pages, booking inquiry flow, login/role boundaries, password reset, media, sitemap, robots, canonicals, and the health endpoint.
9. Confirm rollback readiness and only then let the operator approve traffic switching.

## Rollback and incident response

- Keep a verified database backup and a deployable prior application revision.
- The start command attempts any pending Alembic revisions on every service start; already-applied revisions are no-ops. Keep migrations reviewed and stop on migration errors.
- Prefer a forward corrective migration over schema downgrade if new production data has been written.
- Do not delete media assets or database rows as part of rollback unless the operator has reviewed the affected references and approved the action.
- If login, mail, media, or database connectivity fails, report the failure explicitly and keep the affected feature unavailable rather than showing success-shaped fallbacks.

## Current verification limits

The repository tests and an isolated fresh SQLite migration do not verify production data compatibility, Render configuration, DNS, Cloudinary credentials, SMTP delivery, analytics consent behavior with a real property, or a production rollback. These require operator access and explicit approval.
