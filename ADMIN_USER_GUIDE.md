# Admin User Guide

## Sign in and account roles

Open `/admin/login/`. For local development, create the first administrator after database migrations with:

```powershell
python -m app.bootstrap_admin
```

The CLI prompts for a username, email, and password. Do not share administrator credentials or use a shared default password.

On Render, set `BOOTSTRAP_ADMIN_USERNAME`, `BOOTSTRAP_ADMIN_EMAIL`, and `BOOTSTRAP_ADMIN_PASSWORD` as dashboard secrets before restarting/deploying the app. Startup creates an administrator only if none exists. Use a unique password of at least 12 characters. Remove the three bootstrap secrets after creation; they are not printed to logs. If only some of the variables are set, startup stops with an explicit configuration error.

- **Administrator:** manage users and bookings, review submissions, and access CMS, media, and SEO settings.
- **Editor:** manage CMS content, media, SEO overrides, and the business profile; cannot manage accounts or booking administration.

Use the password-reset link on the sign-in page to request a reset. Reset delivery requires working SMTP settings. If mail delivery is not configured, ask the deployment administrator to configure it; do not assume a reset email was sent.

## Content and publishing

Use `/admin/content/` to create or edit CMS pages, service entries, and blog posts. Content bodies are plain text; HTML is escaped on display. Keep new entries in draft until a responsible reviewer approves factual claims, links, media, and metadata. Publishing makes an entry public and can add it to the sitemap. Unpublishing removes it from public listings.

The CMS does not edit every existing hard-coded template. Changes to static page sections and their service copy still require a reviewed code change.

## Media

Use `/admin/media/` to upload or review media. Production uploads require configured Cloudinary credentials. Gallery uploads start inactive; an administrator must review and activate them before public display. Add useful, accurate alt text and avoid uploading images or videos without publication rights.

If Cloudinary is unavailable, the application reports the upload error; it does not claim that a local upload is durable production storage.

## SEO controls

Use `/admin/seo/` to edit supported-page title, description, canonical path, and indexability. Canonical overrides must be local paths. Do not mark sensitive, private, incomplete, or draft content indexable.

Use `/admin/seo/local-business/` only after the owner confirms the business name, phone, email, address, region, country, and service area. Check **I have confirmed these details with the business owner** only after that review. The verified profile supplies the public contact display and LocalBusiness structured data. Leave it unverified until the information is confirmed; no LocalBusiness schema is published from an unverified profile.

## Reviews and inquiries

New visitor ratings require moderation before appearing publicly. Do not publish fabricated reviews or edit a visitor's words to change their meaning.

A booking form submission records an inquiry; it is not a confirmed booking, public event ticket, or seat reservation. Confirm the date, availability, meeting point, inclusions, price, cancellation terms, and provider directly with the visitor before confirming any arrangement.

## Before publishing

1. Check names, contact details, service claims, dates, locations, and prices with the owner or the responsible provider.
2. Verify all images, links, alt text, page title, description, canonical path, and indexability.
3. Preview the page on desktop and a narrow mobile viewport.
4. Publish only after review; check the rendered public URL and sitemap afterward.
