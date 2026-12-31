import re
import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from app.admin_security import hash_password, verify_password
from app.bootstrap_admin import main as bootstrap_admin_main
from app.config import get_settings
from app.database import SessionLocal
from app.main import app
from app.models import AdminUser, ContentEntry, LocalBusinessProfile, ServiceReview
from app.media_storage import detect_media_type


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def _csrf(response):
    match = re.search(r'name="csrf_token" value="([^"]+)"', response.text)
    assert match
    return match.group(1)


def _create_user(role="administrator", username="owner", email="owner@example.com", password="correct-horse-battery-staple"):
    with SessionLocal() as db:
        user = AdminUser(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        db.add(user)
        db.commit()
        return user.id


def _login(client, username="owner", password="correct-horse-battery-staple"):
    page = client.get("/admin/login/")
    return client.post(
        "/admin/login/",
        data={"csrf_token": _csrf(page), "username": username, "password": password},
        follow_redirects=False,
    )


def test_public_routes(client):
    for path in [
        "/", "/services/", "/booking/", "/ratings/", "/gallery/", "/about/",
        "/kashi-ganga-aarti-timing/", "/ganga-aarti-booking/",
        "/dashashwamedh-ghat-aarti/", "/health/", "/robots.txt", "/sitemap.xml", "/blog/",
    ]:
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
    homepage = client.get("/").text
    assert '"@type": "LocalBusiness"' not in homepage
    assert "All 7 days" not in homepage
    assert "5:00 AM" not in homepage
    home_alias = client.get("/home/", follow_redirects=False)
    assert home_alias.status_code == 301
    assert home_alias.headers["location"] == "/"
    booking_guide = client.get("/ganga-aarti-booking/").text
    assert "₹" not in booking_guide
    assert "VIP" not in booking_guide


def test_booking_page_has_session_and_custom_404(client):
    response = client.get("/booking/")
    assert response.status_code == 200
    assert client.cookies.get("session")
    assert client.get("/missing-page/").status_code == 404
    success_page = client.get("/booking/success/").text
    assert "not a confirmed booking" in success_page
    assert "within 24 hours" not in success_page


def test_host_allowlist_accepts_deployment_hosts_and_rejects_unknown_hosts(client):
    for host in ("kashi-ganga-aarti-app.onrender.com", "kashigangaaarti.in", "www.kashigangaaarti.in"):
        assert client.get("/", headers={"host": host}).status_code == 200
    assert client.get("/", headers={"host": "untrusted.example"}).status_code == 400


def test_persisted_admin_login_and_role_boundary(client):
    _create_user(role="editor")
    response = _login(client)
    assert response.status_code == 303
    assert client.get("/admin/").status_code == 200
    assert client.get("/admin/content/").status_code == 200
    assert client.get("/admin/media/").status_code == 200
    assert client.get("/admin/seo/").status_code == 200
    assert client.get("/admin/seo/local-business/").status_code == 200
    assert client.get("/admin/users/").status_code == 403
    assert verify_password("correct-horse-battery-staple", hash_password("correct-horse-battery-staple"))
    assert not verify_password("wrong-password", hash_password("correct-horse-battery-staple"))


def test_auto_admin_bootstrap_creates_only_one_account_from_secrets(monkeypatch, capsys):
    monkeypatch.setenv("BOOTSTRAP_ADMIN_USERNAME", "initial-owner")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", "initial-owner@example.com")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "long-test-admin-secret")
    get_settings.cache_clear()
    try:
        assert bootstrap_admin_main(["--from-env"]) == 0
        assert bootstrap_admin_main(["--from-env"]) == 0
        with SessionLocal() as db:
            admins = db.query(AdminUser).filter_by(role="administrator").all()
            assert len(admins) == 1
            assert admins[0].username == "initial-owner"
            assert verify_password("long-test-admin-secret", admins[0].password_hash)
        output = capsys.readouterr()
        assert "long-test-admin-secret" not in output.out + output.err
    finally:
        get_settings.cache_clear()


def test_auto_admin_bootstrap_skips_without_secrets(monkeypatch):
    for key in ("BOOTSTRAP_ADMIN_USERNAME", "BOOTSTRAP_ADMIN_EMAIL", "BOOTSTRAP_ADMIN_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    get_settings.cache_clear()
    try:
        assert bootstrap_admin_main(["--from-env"]) == 0
        with SessionLocal() as db:
            assert db.query(AdminUser).count() == 0
    finally:
        get_settings.cache_clear()


def test_auto_admin_bootstrap_rejects_partial_secrets(monkeypatch):
    monkeypatch.setenv("BOOTSTRAP_ADMIN_USERNAME", "initial-owner")
    monkeypatch.delenv("BOOTSTRAP_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("BOOTSTRAP_ADMIN_PASSWORD", raising=False)
    get_settings.cache_clear()
    try:
        assert bootstrap_admin_main(["--from-env"]) == 2
        with SessionLocal() as db:
            assert db.query(AdminUser).count() == 0
    finally:
        get_settings.cache_clear()


def test_editor_can_publish_safe_blog_content_and_sitemap_excludes_drafts(client):
    _create_user(role="editor")
    assert _login(client).status_code == 303
    form_page = client.get("/admin/content/new/")
    form = {
        "csrf_token": _csrf(form_page),
        "kind": "post",
        "slug": "visitor-guide",
        "title": "A Varanasi visitor guide",
        "summary": "A short guide for visitors.",
        "body": "<script>alert(1)</script>\nPlain text content.",
        "category": "Guide",
        "meta_title": "Visitor guide",
        "meta_description": "A useful Varanasi visitor guide.",
        "canonical_path": "",
        "cover_media_id": "",
    }
    draft_response = client.post("/admin/content/new/", data=form, follow_redirects=False)
    assert draft_response.status_code == 303
    assert client.get("/blog/visitor-guide/").status_code == 404
    draft_sitemap = ET.fromstring(client.get("/sitemap.xml").content)
    assert all(not loc.text.endswith("/blog/visitor-guide/") for loc in draft_sitemap.findall(".//{*}loc"))

    with SessionLocal() as db:
        entry = db.query(ContentEntry).filter_by(slug="visitor-guide").one()
        entry.is_published = True
        from datetime import datetime, timezone
        entry.published_at = datetime.now(timezone.utc)
        db.commit()
    article = client.get("/blog/visitor-guide/")
    assert article.status_code == 200
    assert "&lt;script&gt;" in article.text
    assert "A Varanasi visitor guide" in article.text
    sitemap = ET.fromstring(client.get("/sitemap.xml").content)
    assert any(loc.text.endswith("/blog/visitor-guide/") for loc in sitemap.findall(".//{*}loc"))


def test_seo_override_controls_title_canonical_and_indexability(client):
    _create_user(role="administrator")
    assert _login(client).status_code == 303
    csrf = _csrf(client.get("/admin/seo/"))
    response = client.post("/admin/seo/", data={
        "csrf_token": csrf,
        "path": "/",
        "title": "Owner-approved homepage title",
        "description": "A verified homepage description.",
        "canonical_path": "/",
        "is_indexable": "",
    }, follow_redirects=False)
    assert response.status_code == 303
    homepage = client.get("/")
    assert "<title>Owner-approved homepage title</title>" in homepage.text
    assert 'name="robots" content="noindex, nofollow"' in homepage.text
    assert '<link rel="canonical" href="https://kashigangaaarti.in/"' in homepage.text


def test_local_business_schema_uses_only_owner_verified_profile(client):
    _create_user(role="editor")
    assert _login(client).status_code == 303
    profile_page = client.get("/admin/seo/local-business/")
    csrf = _csrf(profile_page)
    form = {
        "csrf_token": csrf,
        "business_name": "Kashi Ganga",
        "phone": "+91 92350 54005",
        "email": "verified@example.com",
        "street_address": "",
        "city": "Varanasi",
        "region": "Uttar Pradesh",
        "postal_code": "",
        "country_code": "IN",
        "service_area": "Varanasi",
        "is_verified": "on",
    }
    assert client.post("/admin/seo/local-business/", data=form, follow_redirects=False).status_code == 303
    homepage = client.get("/")
    assert '"@type": "LocalBusiness"' in homepage.text
    assert '"telephone": "+91 92350 54005"' in homepage.text
    assert '"addressLocality": "Varanasi"' in homepage.text
    assert "verified@example.com" in homepage.text


def test_local_business_profile_update_requires_csrf(client):
    _create_user(role="editor")
    assert _login(client).status_code == 303
    response = client.post("/admin/seo/local-business/", data={"csrf_token": "invalid"})
    assert response.status_code == 403


def test_local_business_profile_rejects_unverified_required_fields(client):
    _create_user(role="administrator")
    assert _login(client).status_code == 303
    profile_page = client.get("/admin/seo/local-business/")
    response = client.post("/admin/seo/local-business/", data={
        "csrf_token": _csrf(profile_page),
        "business_name": "Kashi Ganga",
        "phone": "+91 92350 54005",
        "email": "",
        "street_address": "",
        "city": "",
        "region": "Uttar Pradesh",
        "postal_code": "",
        "country_code": "IN",
        "service_area": "",
        "is_verified": "on",
    })
    assert response.status_code == 400
    assert "Verified profiles require" in response.text
    with SessionLocal() as db:
        assert db.get(LocalBusinessProfile, 1) is None


def test_password_reset_uses_one_time_expiring_token(client, monkeypatch):
    _create_user()
    monkeypatch.setattr("app.main.settings.smtp_host", "mail.example.test")
    monkeypatch.setattr("app.main.settings.smtp_sender", "noreply@example.test")
    sent = []
    monkeypatch.setattr("app.main.send_password_reset_email", lambda email, url: sent.append((email, url)))
    page = client.get("/admin/password-reset/")
    response = client.post("/admin/password-reset/", data={
        "csrf_token": _csrf(page),
        "email": "owner@example.com",
    })
    assert response.status_code == 200
    assert "If an active account matches" in response.text
    assert len(sent) == 1
    token = parse_qs(urlparse(sent[0][1]).query)["token"][0]
    confirm_page = client.get(f"/admin/password-reset/confirm/?token={token}")
    assert confirm_page.status_code == 200
    reset = client.post("/admin/password-reset/confirm/", data={
        "csrf_token": _csrf(confirm_page),
        "token": token,
        "password": "a-new-secure-password",
        "password_confirmation": "a-new-secure-password",
    }, follow_redirects=False)
    assert reset.status_code == 303
    replay = client.get(f"/admin/password-reset/confirm/?token={token}")
    assert replay.status_code == 400


def test_failed_admin_login_is_throttled(client):
    _create_user()
    for _ in range(3):
        page = client.get("/admin/login/")
        response = client.post("/admin/login/", data={
            "csrf_token": _csrf(page),
            "username": "owner",
            "password": "wrong-password",
        })
        assert response.status_code == 401
    page = client.get("/admin/login/")
    response = client.post("/admin/login/", data={
        "csrf_token": _csrf(page),
        "username": "owner",
        "password": "wrong-password",
    })
    assert response.status_code == 429


def test_media_content_type_uses_file_signature():
    assert detect_media_type(b"\xff\xd8\xff" + b"\x00" * 8) == "image/jpeg"
    assert detect_media_type(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8) == "image/png"
    assert detect_media_type(b"not an image") is None


def test_submitted_reviews_require_admin_moderation(client):
    page = client.get("/ratings/")
    response = client.post("/ratings/", data={
        "csrf_token": _csrf(page),
        "name": "Visitor",
        "location": "Varanasi",
        "service_type": "wedding",
        "rating": "5",
        "review": "A sincere visitor review.",
    }, follow_redirects=False)
    assert response.status_code == 303
    with SessionLocal() as db:
        review = db.query(ServiceReview).one()
        assert review.is_active is False
    assert "A sincere visitor review." not in client.get("/ratings/").text


def test_media_upload_reports_missing_durable_storage(client):
    _create_user(role="administrator")
    assert _login(client).status_code == 303
    page = client.get("/admin/media/")
    response = client.post("/admin/media/upload/", data={
        "csrf_token": _csrf(page),
        "title": "Test upload",
        "alt_text": "Test image",
        "category": "ceremony",
    }, files={"file": ("test.jpg", b"\xff\xd8\xff" + b"\x00" * 20, "image/jpeg")})
    assert response.status_code == 503
    assert "Durable media storage is not configured" in response.text
