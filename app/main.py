import hmac
import logging
import re
import secrets
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile as StarletteUploadFile
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import FileResponse
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.config import BASE_DIR, get_settings
from app.database import SessionLocal, get_db
from app.admin_security import hash_password, verify_password
from app.mailer import MailDeliveryError, send_password_reset_email
from app.media_storage import (
    ALLOWED_MEDIA_TYPES,
    MAX_UPLOAD_BYTES,
    MediaStorageError,
    delete_from_cloudinary,
    detect_media_type,
    upload_to_cloudinary,
)
from app.models import (
    Booking,
    AdminLoginAttempt,
    AdminUser,
    ContentEntry,
    GalleryImage,
    GALLERY_CATEGORIES,
    LocalBusinessProfile,
    MediaAsset,
    SEOOverride,
    ServiceReview,
    SERVICE_TYPES,
    Testimonial,
)
from app.schemas import BookingCreate, ServiceReviewCreate


settings = get_settings()
logger = logging.getLogger(__name__)
DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))

app = FastAPI(title="Kashi Ganga Aarti", docs_url=None, redoc_url=None)

allowed_hosts = [host.strip() for host in settings.allowed_hosts.split(",") if host.strip()]
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    https_only=not settings.debug,
    same_site="lax",
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
MEDIA_DIR = BASE_DIR / "media"
MEDIA_DIR.mkdir(exist_ok=True)
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

SERVICE_PAGE_DATA = {
    "wedding": {
        "page_title": "Wedding Ganga Aarti Booking in Varanasi | Kashi Ganga",
        "meta_description": "Book a private Wedding Ganga Aarti in Varanasi with Vedic rituals, floral arrangements, priest guidance, and sacred blessings at Assi Ghat or Dashashwamedh Ghat.",
        "meta_keywords": "Wedding Ganga Aarti Varanasi, Wedding Ganga Aarti Booking, Private Wedding Aarti",
        "hero_badge": "💍 Wedding Special",
        "hero_title": "Wedding Ganga Aarti in Varanasi",
        "hero_subtitle": "A sacred ceremony for couples who want to begin married life with blessings from Maa Ganga.",
        "hero_image": "images/wedding.jpeg",
        "hero_image_alt": "Wedding Ganga Aarti ceremony in Varanasi",
        "service_name": "Wedding Ganga Aarti",
        "service_summary": "A complete wedding ceremony package with Vedic chanting, floral offerings, and priest-led arrangements.",
        "overview_paragraphs": [
            "A Wedding Ganga Aarti adds spiritual depth to the wedding day and creates a memorable blessing ceremony.",
            "Families choose this service for pre-wedding or post-ceremony blessings at a sacred ghat.",
            "We arrange the ritual at Assi Ghat, Dashashwamedh Ghat, or another location in Varanasi.",
        ],
        "highlights": ["Full Vedic rituals", "Floral and diya arrangements", "Priest-led guidance", "Photography-friendly flow", "Private and public options", "Custom timing"],
        "service_areas": ["Assi Ghat", "Dashashwamedh Ghat", "Private venues", "Pre/post-wedding blessings"],
        "process_steps": ["Share your date and guest count", "Confirm ritual format and priest", "Prepare flowers and lamps", "Attend the guided ceremony"],
        "faqs": [
            {"question": "Can it be arranged for a small gathering?", "answer": "Yes. Intimate and larger wedding ceremonies are both supported."},
            {"question": "Do you arrange both major ghats?", "answer": "Yes, subject to timing and availability."},
        ],
        "related_pages": [{"label": "Birthday Ganga Aarti", "url_name": "birthday_ganga_aarti"}, {"label": "Anniversary Ganga Aarti", "url_name": "anniversary_ganga_aarti"}],
        "whatsapp_message": "Namaste! I would like to book Wedding Ganga Aarti in Varanasi.",
    },
    "birthday": {
        "page_title": "Birthday Ganga Aarti in Varanasi | Kashi Ganga",
        "meta_description": "Celebrate with a Birthday Ganga Aarti in Varanasi with blessings, prasad and priest guidance.",
        "meta_keywords": "Birthday Ganga Aarti Varanasi, Birthday Aarti Booking",
        "hero_badge": "🎂 Birthday Blessing", "hero_title": "Birthday Ganga Aarti in Varanasi",
        "hero_subtitle": "Celebrate life with gratitude and peace.", "hero_image": "images/aarti.jpeg",
        "hero_image_alt": "Birthday Ganga Aarti ceremony", "service_name": "Birthday Ganga Aarti",
        "service_summary": "A meaningful birthday ceremony with prayers, diya offerings and family participation.",
        "overview_paragraphs": ["A Birthday Ganga Aarti starts a new year with gratitude.", "The ritual can suit children, adults or elders.", "It combines celebration and pilgrimage in Varanasi."],
        "highlights": ["Personal sankalp", "Family-friendly ritual", "Prasad offerings", "Flexible timing", "Ideal for all ages"],
        "service_areas": ["Assi Ghat", "Dashashwamedh Ghat", "Private birthday puja", "Travel arrangements"],
        "process_steps": ["Tell us the date and preferred ghat", "Choose the ritual format", "Our team prepares the setup", "Join the birthday blessing"],
        "faqs": [{"question": "Can it be short and simple?", "answer": "Yes, we offer compact complete rituals."}, {"question": "Is it suitable for children?", "answer": "Yes."}],
        "related_pages": [{"label": "Wedding Ganga Aarti", "url_name": "wedding_ganga_aarti"}, {"label": "Anniversary Ganga Aarti", "url_name": "anniversary_ganga_aarti"}],
        "whatsapp_message": "Namaste! I would like to book Birthday Ganga Aarti in Varanasi.",
    },
    "anniversary": {
        "page_title": "Anniversary Ganga Aarti in Varanasi | Kashi Ganga",
        "meta_description": "Book an Anniversary Ganga Aarti in Varanasi for a devotional and memorable couple celebration.",
        "meta_keywords": "Anniversary Ganga Aarti Varanasi, Anniversary Aarti Booking",
        "hero_badge": "💑 Anniversary Special", "hero_title": "Anniversary Ganga Aarti in Varanasi",
        "hero_subtitle": "Renew your bond with a sacred ceremony.", "hero_image": "images/wedd.jpeg",
        "hero_image_alt": "Anniversary Ganga Aarti ceremony", "service_name": "Anniversary Ganga Aarti",
        "service_summary": "A couple-focused ceremony with priest guidance and offerings.",
        "overview_paragraphs": ["Mark another year together with devotion.", "We arrange couple sankalp and flower offerings.", "The ghats provide a meaningful spiritual setting."],
        "highlights": ["Couple planning", "Private blessings", "Flower and diya arrangements", "Flexible timing", "Photography-friendly flow"],
        "service_areas": ["Assi Ghat", "Dashashwamedh Ghat", "Couple rituals", "Family gatherings"],
        "process_steps": ["Share the date", "Confirm the ghat and priest", "Prepare the setup", "Enjoy the blessing"],
        "faqs": [{"question": "Can it include a vow renewal?", "answer": "Yes."}, {"question": "Is it private?", "answer": "Yes, private formats are available."}],
        "related_pages": [{"label": "Wedding Ganga Aarti", "url_name": "wedding_ganga_aarti"}, {"label": "Private Ganga Aarti", "url_name": "private_ganga_aarti"}],
        "whatsapp_message": "Namaste! I would like to book Anniversary Ganga Aarti in Varanasi.",
    },
    "private": {
        "page_title": "Private Ganga Aarti in Varanasi | Kashi Ganga",
        "meta_description": "Arrange a private Ganga Aarti in Varanasi for family functions and special blessings.",
        "meta_keywords": "Private Ganga Aarti Varanasi, Private Aarti Booking",
        "hero_badge": "🪔 Private Ceremony", "hero_title": "Private Ganga Aarti in Varanasi",
        "hero_subtitle": "Custom ceremonies for your family and occasion.", "hero_image": "images/hero-aarti.jpg",
        "hero_image_alt": "Private Ganga Aarti ceremony", "service_name": "Private Ganga Aarti",
        "service_summary": "Flexible private arrangements for a personalized ritual experience.",
        "overview_paragraphs": ["Private Ganga Aarti offers an intimate sacred ritual.", "It suits family blessings, pilgrimages and memorial services.", "We coordinate the location, priest and timing."],
        "highlights": ["Private or semi-private", "Custom format", "Family participation", "Ghat or venue planning", "VIP guest support"],
        "service_areas": ["Assi Ghat", "Dashashwamedh Ghat", "Family ceremonies", "Custom venues"],
        "process_steps": ["Describe the preferred privacy", "We suggest location and timing", "Prepare the materials", "Attend a guided ceremony"],
        "faqs": [{"question": "Can it be only for family?", "answer": "Yes."}, {"question": "Can ritual length be customized?", "answer": "Yes."}],
        "related_pages": [{"label": "Wedding Ganga Aarti", "url_name": "wedding_ganga_aarti"}, {"label": "Corporate Ganga Aarti", "url_name": "corporate_ganga_aarti"}],
        "whatsapp_message": "Namaste! I would like to book a private Ganga Aarti in Varanasi.",
    },
    "corporate": {
        "page_title": "Corporate Ganga Aarti in Varanasi | Kashi Ganga",
        "meta_description": "Book a Corporate Ganga Aarti in Varanasi for team and client ceremonies.",
        "meta_keywords": "Corporate Ganga Aarti Varanasi, Corporate Ceremony Booking",
        "hero_badge": "🏢 Corporate Event", "hero_title": "Corporate Ganga Aarti in Varanasi",
        "hero_subtitle": "A professional devotional ceremony for teams and clients.", "hero_image": "images/aarti2.jpeg",
        "hero_image_alt": "Corporate Ganga Aarti ceremony", "service_name": "Corporate Ganga Aarti",
        "service_summary": "A polished ceremony format for business milestones and team blessings.",
        "overview_paragraphs": ["Corporate Ganga Aarti suits teams, clients and launches.", "We keep the event organized and culturally respectful.", "It creates a memorable Varanasi experience."],
        "highlights": ["Team blessings", "Guest coordination", "Event pacing", "Photo-friendly setup", "Milestone events"],
        "service_areas": ["Assi Ghat", "Dashashwamedh Ghat", "Founder events", "Team outings"],
        "process_steps": ["Share objective and headcount", "Shape a suitable ceremony", "Coordinate all arrangements", "Host the guided event"],
        "faqs": [{"question": "Can it support a company retreat?", "answer": "Yes."}, {"question": "Can the event remain formal?", "answer": "Yes."}],
        "related_pages": [{"label": "Private Ganga Aarti", "url_name": "private_ganga_aarti"}, {"label": "Wedding Ganga Aarti", "url_name": "wedding_ganga_aarti"}],
        "whatsapp_message": "Namaste! I would like to book Corporate Ganga Aarti in Varanasi.",
    },
}


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


def verify_csrf(request: Request, form_token: str) -> None:
    session_token = request.session.get("csrf")
    if not session_token or not hmac.compare_digest(session_token, form_token):
        raise HTTPException(status_code=403, detail="Invalid CSRF token")


def _admin_client_key(request: Request, purpose: str = "login") -> str:
    client = request.client.host if request.client else "unknown"
    value = f"{purpose}:{client}"
    return hmac.new(settings.secret_key.encode("utf-8"), value.encode("utf-8"), "sha256").hexdigest()


def _valid_slug(value: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value))


def _valid_internal_path(value: str) -> bool:
    if not value:
        return True
    if not value.startswith("/") or value.startswith("//") or any(char in value for char in "\r\n\\?#"):
        return False
    return all(segment not in {".", ".."} for segment in value.split("/"))


def base_context(request: Request) -> dict:
    origin = settings.site_origin
    business_profile = getattr(request.state, "business_profile", None)
    profile_is_verified = bool(business_profile and business_profile.is_verified)
    site_address = ""
    if profile_is_verified:
        site_address = ", ".join(
            part for part in (
                business_profile.street_address,
                business_profile.city,
                business_profile.region,
                business_profile.postal_code,
            ) if part
        )
    local_business_schema = None
    if profile_is_verified and business_profile.business_name and business_profile.phone and business_profile.city and business_profile.region and business_profile.country_code:
        address = {
            "@type": "PostalAddress",
            "addressLocality": business_profile.city,
            "addressRegion": business_profile.region,
            "addressCountry": business_profile.country_code,
        }
        if business_profile.street_address:
            address["streetAddress"] = business_profile.street_address
        if business_profile.postal_code:
            address["postalCode"] = business_profile.postal_code
        local_business_schema = {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": business_profile.business_name,
            "url": origin,
            "telephone": business_profile.phone,
            "address": address,
        }
        if business_profile.email:
            local_business_schema["email"] = business_profile.email
        if business_profile.service_area:
            local_business_schema["areaServed"] = business_profile.service_area
    site_phone = business_profile.phone if profile_is_verified else "+91 92350 54005"
    return {
        "request": request,
        "site_origin": origin,
        "seo_override": getattr(request.state, "seo_override", None),
        "business_profile": business_profile,
        "local_business_schema": local_business_schema,
        "whatsapp_number": settings.whatsapp_number,
        "site_name": "Kashi Ganga",
        "site_phone_primary": site_phone,
        "site_phone_link": re.sub(r"\D", "", site_phone),
        "site_email": business_profile.email if profile_is_verified else "rajgupta1782005@gmail.com",
        "site_address": site_address,
        "current_year": datetime.now().year,
        "analytics_measurement_id": settings.analytics_measurement_id if re.fullmatch(r"G-[A-Z0-9]+", settings.analytics_measurement_id) else "",
        "csrf_token": csrf_token(request),
    }


def _find_public_metadata(path: str) -> tuple[SEOOverride | None, LocalBusinessProfile | None]:
    with SessionLocal() as db:
        override = db.query(SEOOverride).filter(SEOOverride.path == path).first()
        profile = db.get(LocalBusinessProfile, 1)
        return override, profile


@app.middleware("http")
async def seo_override_context(request: Request, call_next):
    if not request.url.path.startswith(("/admin/", "/static/", "/media/")) and request.url.path not in {"/health/", "/robots.txt", "/sitemap.xml"}:
        request.state.seo_override, request.state.business_profile = await run_in_threadpool(_find_public_metadata, request.url.path)
    return await call_next(request)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if not settings.debug:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.exception_handler(404)
async def not_found(request: Request, exc):
    return templates.TemplateResponse(request, "404.html", base_context(request), status_code=404)


@app.get("/", name="index")
def index(request: Request, db: Session = Depends(get_db)):
    testimonials = db.query(Testimonial).filter(Testimonial.is_active.is_(True)).order_by(Testimonial.created_at.desc()).limit(6).all()
    gallery_preview = [
        {"title": "Ganga Aarti", "image_url": "/static/images/ganga_aarti.jpeg"},
        *db.query(GalleryImage).filter(GalleryImage.is_active.is_(True)).order_by(GalleryImage.order, GalleryImage.created_at.desc()).limit(5).all(),
    ]
    reviews = db.query(ServiceReview).filter(ServiceReview.is_active.is_(True))
    avg = db.query(func.avg(ServiceReview.rating)).filter(ServiceReview.is_active.is_(True)).scalar()
    ctx = base_context(request)
    ctx.update({
        "testimonials": testimonials,
        "gallery_preview": gallery_preview,
        "recent_reviews": reviews.order_by(ServiceReview.created_at.desc()).limit(6).all(),
        "average_service_rating": round(avg or 0, 1),
        "service_review_count": reviews.count(),
        "recent_posts": db.query(ContentEntry).filter(
            ContentEntry.kind == "post",
            ContentEntry.is_published.is_(True),
        ).order_by(ContentEntry.published_at.desc()).limit(3).all(),
        "review_form": review_form_context(),
        "messages": [],
    })
    return templates.TemplateResponse(request, "index.html", ctx)


@app.get("/home/", name="home")
def home_redirect():
    return RedirectResponse("/", status_code=301)


def review_form_context(errors: dict | None = None, values: dict | None = None) -> dict:
    values = values or {}
    errors = errors or {}
    field_specs = {
        "name": {"label": "Your Name", "type": "text", "placeholder": "Your name", "value": values.get("name", "")},
        "location": {"label": "Location", "type": "text", "placeholder": "City / Location (optional)", "value": values.get("location", "")},
        "service_type": {"label": "Service You Used", "type": "select", "value": values.get("service_type", "wedding")},
        "rating": {"label": "Rating", "type": "select", "value": str(values.get("rating", "5"))},
        "review": {"label": "Your Review", "type": "textarea", "placeholder": "Tell visitors what you liked...", "value": values.get("review", "")},
    }
    return {"fields": field_specs, "errors": errors, "name": type("Field", (), {"label": "Your Name", "errors": errors.get("name", [])})(),
            "location": type("Field", (), {"label": "Location", "errors": errors.get("location", [])})(),
            "service_type": type("Field", (), {"label": "Service You Used", "errors": errors.get("service_type", [])})(),
            "rating": type("Field", (), {"label": "Rating", "errors": errors.get("rating", [])})(),
            "review": type("Field", (), {"label": "Your Review", "errors": errors.get("review", [])})()}


@app.get("/ratings/", name="ratings")
def ratings(request: Request, db: Session = Depends(get_db)):
    return ratings_page(request, db)


@app.post("/ratings/", name="ratings_post")
async def ratings_post(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    data = {key: str(form.get(key, "")) for key in ("name", "service_type", "rating", "review", "location")}
    try:
        payload = ServiceReviewCreate(**data)
    except ValidationError as exc:
        errors = {}
        for error in exc.errors():
            errors.setdefault(error["loc"][0], []).append(error["msg"])
        ctx = ratings_context(request, db)
        ctx["review_form"] = review_form_context(errors, data)
        ctx["messages"] = []
        return templates.TemplateResponse(request, "ratings.html", ctx, status_code=400)
    review = ServiceReview(**payload.model_dump(), is_active=False)
    db.add(review)
    db.commit()
    return RedirectResponse("/ratings/", status_code=303)


def ratings_context(request: Request, db: Session) -> dict:
    reviews = db.query(ServiceReview).filter(ServiceReview.is_active.is_(True))
    avg = db.query(func.avg(ServiceReview.rating)).filter(ServiceReview.is_active.is_(True)).scalar()
    ctx = base_context(request)
    ctx.update({
        "recent_reviews": reviews.order_by(ServiceReview.created_at.desc()).limit(6).all(),
        "average_service_rating": round(avg or 0, 1),
        "service_review_count": reviews.count(),
        "review_form": review_form_context(),
        "messages": [],
    })
    return ctx


def ratings_page(request: Request, db: Session) -> HTMLResponse:
    return templates.TemplateResponse(request, "ratings.html", ratings_context(request, db))


@app.get("/health/", name="health")
def health(db: Session = Depends(get_db)):
    db.execute(func.now())
    return JSONResponse({"status": "ok"})


@app.get("/services/", name="services")
def services(request: Request, db: Session = Depends(get_db)):
    ctx = base_context(request)
    ctx["cms_services"] = db.query(ContentEntry).filter(
        ContentEntry.kind == "service",
        ContentEntry.is_published.is_(True),
        ~ContentEntry.slug.in_(SERVICE_PAGE_DATA.keys()),
    ).order_by(ContentEntry.title).all()
    return templates.TemplateResponse(request, "services.html", ctx)


def service_page(request: Request, key: str):
    with SessionLocal() as db:
        entry = db.query(ContentEntry).filter(
            ContentEntry.kind == "service",
            ContentEntry.slug == key,
            ContentEntry.is_published.is_(True),
        ).first()
        if entry:
            media = db.get(MediaAsset, entry.cover_media_id) if entry.cover_media_id else None
            request.state.seo_override = {
                "title": entry.meta_title or entry.title,
                "description": entry.meta_description or entry.summary,
                "canonical_path": entry.canonical_path or request.url.path,
                "is_indexable": True,
            }
            ctx = base_context(request)
            ctx.update({"entry": entry, "cover_media": media})
            return templates.TemplateResponse(request, "content_entry.html", ctx)
    ctx = base_context(request)
    ctx.update(SERVICE_PAGE_DATA[key])
    ctx["page_key"] = key
    ctx["related_pages"] = ctx["related_pages"]
    return templates.TemplateResponse(request, "service_landing_page.html", ctx)


@app.get("/wedding-ganga-aarti.html", name="wedding_ganga_aarti")
def wedding(request: Request):
    return service_page(request, "wedding")


@app.get("/birthday-ganga-aarti.html", name="birthday_ganga_aarti")
def birthday(request: Request):
    return service_page(request, "birthday")


@app.get("/anniversary-ganga-aarti.html", name="anniversary_ganga_aarti")
def anniversary(request: Request):
    return service_page(request, "anniversary")


@app.get("/private-ganga-aarti.html", name="private_ganga_aarti")
def private_service(request: Request):
    return service_page(request, "private")


@app.get("/corporate-ganga-aarti.html", name="corporate_ganga_aarti")
def corporate(request: Request):
    return service_page(request, "corporate")


@app.get("/services/{slug}/", name="cms_service")
def cms_service(slug: str, request: Request, db: Session = Depends(get_db)):
    entry = db.query(ContentEntry).filter(
        ContentEntry.kind == "service",
        ContentEntry.slug == slug,
        ContentEntry.is_published.is_(True),
    ).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Service page not found")
    media = db.get(MediaAsset, entry.cover_media_id) if entry.cover_media_id else None
    request.state.seo_override = {
        "title": entry.meta_title or entry.title,
        "description": entry.meta_description or entry.summary,
        "canonical_path": entry.canonical_path or request.url.path,
        "is_indexable": True,
    }
    ctx = base_context(request)
    ctx.update({"entry": entry, "cover_media": media})
    return templates.TemplateResponse(request, "content_entry.html", ctx)


@app.get("/pages/{slug}/", name="cms_page")
def cms_page(slug: str, request: Request, db: Session = Depends(get_db)):
    entry = db.query(ContentEntry).filter(
        ContentEntry.kind == "page",
        ContentEntry.slug == slug,
        ContentEntry.is_published.is_(True),
    ).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Page not found")
    media = db.get(MediaAsset, entry.cover_media_id) if entry.cover_media_id else None
    request.state.seo_override = {
        "title": entry.meta_title or entry.title,
        "description": entry.meta_description or entry.summary,
        "canonical_path": entry.canonical_path or request.url.path,
        "is_indexable": True,
    }
    ctx = base_context(request)
    ctx.update({"entry": entry, "cover_media": media})
    return templates.TemplateResponse(request, "content_entry.html", ctx)


@app.get("/blog/", name="blog")
def blog(request: Request, db: Session = Depends(get_db)):
    entries = db.query(ContentEntry).filter(
        ContentEntry.kind == "post",
        ContentEntry.is_published.is_(True),
    ).order_by(ContentEntry.published_at.desc()).all()
    if not entries:
        request.state.seo_override = {
            "title": "Kashi Ganga Blog | Varanasi Ceremony Guides",
            "description": "Guides and information for planning a Ganga Aarti visit or ceremony in Varanasi.",
            "canonical_path": "/blog/",
            "is_indexable": False,
        }
    ctx = base_context(request)
    ctx["entries"] = entries
    ctx["media_by_entry"] = {
        entry.id: db.get(MediaAsset, entry.cover_media_id)
        for entry in entries if entry.cover_media_id
    }
    return templates.TemplateResponse(request, "blog/index.html", ctx)


@app.get("/blog/{slug}/", name="blog_post")
def blog_post(slug: str, request: Request, db: Session = Depends(get_db)):
    entry = db.query(ContentEntry).filter(
        ContentEntry.kind == "post",
        ContentEntry.slug == slug,
        ContentEntry.is_published.is_(True),
    ).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Blog post not found")
    media = db.get(MediaAsset, entry.cover_media_id) if entry.cover_media_id else None
    request.state.seo_override = {
        "title": entry.meta_title or entry.title,
        "description": entry.meta_description or entry.summary,
        "canonical_path": entry.canonical_path or request.url.path,
        "is_indexable": True,
    }
    ctx = base_context(request)
    ctx.update({"entry": entry, "cover_media": media})
    return templates.TemplateResponse(request, "content_entry.html", ctx)


@app.get("/gallery/", name="gallery")
def gallery(request: Request, category: str = "all", db: Session = Depends(get_db)):
    query = db.query(GalleryImage).filter(GalleryImage.is_active.is_(True))
    if category != "all":
        query = query.filter(GalleryImage.category == category)
    ctx = base_context(request)
    images = query.order_by(GalleryImage.order, GalleryImage.created_at.desc()).all()
    if category in {"all", "ganga_aarti"}:
        images.insert(0, {"title": "Ganga Aarti", "image_url": "/static/images/ganga_aarti.jpeg"})
    ctx.update({
        "images": images,
        "categories": GALLERY_CATEGORIES,
        "active_category": category,
    })
    return templates.TemplateResponse(request, "gallery.html", ctx)


@app.get("/about/", name="about")
def about(request: Request):
    return templates.TemplateResponse(request, "about.html", base_context(request))


def booking_form_context(errors: dict | None = None, values: dict | None = None) -> dict:
    values = values or {}
    errors = errors or {}
    return {"name": values.get("name", ""), "phone": values.get("phone", ""), "email": values.get("email", ""),
            "event_type": values.get("event_type", ""), "event_date": values.get("event_date", ""),
            "location": values.get("location", ""), "message": values.get("message", ""), "errors": errors}


@app.get("/booking/", name="booking")
def booking(request: Request):
    ctx = base_context(request)
    ctx["form"] = booking_form_context()
    ctx["messages"] = []
    return templates.TemplateResponse(request, "booking.html", ctx)


@app.post("/booking/", name="booking_post")
async def booking_post(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    data = {key: str(form.get(key, "")) for key in ("name", "phone", "email", "event_type", "event_date", "location", "message")}
    try:
        payload = BookingCreate(**data)
    except ValidationError as exc:
        errors = {}
        for error in exc.errors():
            errors.setdefault(error["loc"][0], []).append(error["msg"])
        ctx = base_context(request)
        ctx["form"] = booking_form_context(errors, data)
        ctx["messages"] = []
        return templates.TemplateResponse(request, "booking.html", ctx, status_code=400)
    db.add(Booking(**payload.model_dump()))
    db.commit()
    return RedirectResponse("/booking/success/", status_code=303)


@app.get("/booking/success/", name="booking_success")
def booking_success(request: Request):
    ctx = base_context(request)
    ctx["messages"] = []
    return templates.TemplateResponse(request, "booking_success.html", ctx)


@app.get("/kashi-ganga-aarti-timing/", name="kashi_ganga_aarti_timing")
def timing(request: Request):
    return templates.TemplateResponse(request, "kashi_ganga_aarti_timing.html", base_context(request))


@app.get("/ganga-aarti-booking/", name="ganga_aarti_booking")
def ganga_booking(request: Request):
    return templates.TemplateResponse(request, "ganga_aarti_booking.html", base_context(request))


@app.get("/dashashwamedh-ghat-aarti/", name="dashashwamedh_ghat_aarti")
def dashashwamedh(request: Request):
    return templates.TemplateResponse(request, "dashashwamedh_ghat_aarti.html", base_context(request))


@app.get("/disclaimer/", name="disclaimer")
def disclaimer(request: Request):
    return templates.TemplateResponse(request, "disclaimer.html", base_context(request))


@app.get("/privacy-policy/", name="privacy_policy")
def privacy(request: Request):
    return templates.TemplateResponse(request, "privacy_policy.html", base_context(request))


@app.get("/robots.txt", name="robots", response_class=PlainTextResponse)
def robots(request: Request):
    origin = settings.site_origin
    return PlainTextResponse(f"User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {origin}/sitemap.xml\n")


@app.get("/sitemap.xml", name="sitemap")
def sitemap(db: Session = Depends(get_db)):
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    root = ET.Element("urlset", xmlns=namespace)
    paths = (
        "/", "/services/", "/wedding-ganga-aarti.html", "/birthday-ganga-aarti.html",
        "/anniversary-ganga-aarti.html", "/private-ganga-aarti.html", "/corporate-ganga-aarti.html",
        "/gallery/", "/about/", "/booking/", "/ratings/", "/privacy-policy/", "/disclaimer/",
        "/kashi-ganga-aarti-timing/", "/ganga-aarti-booking/", "/dashashwamedh-ghat-aarti/", "/blog/",
    )
    included: set[str] = set()

    def add_url(path: str, modified: datetime | None = None) -> None:
        if path in included:
            return
        included.add(path)
        node = ET.SubElement(root, f"{{{namespace}}}url")
        ET.SubElement(node, f"{{{namespace}}}loc").text = f"{settings.site_origin}{path}"
        if modified:
            if modified.tzinfo is None:
                modified = modified.replace(tzinfo=timezone.utc)
            ET.SubElement(node, f"{{{namespace}}}lastmod").text = modified.astimezone(timezone.utc).date().isoformat()

    entries = db.query(ContentEntry).filter(ContentEntry.is_published.is_(True)).all()
    overrides = {item.path: item for item in db.query(SEOOverride).all()}
    for path in paths:
        if path == "/blog/" and not any(entry.kind == "post" for entry in entries):
            continue
        override = overrides.get(path)
        if override and not override.is_indexable:
            continue
        add_url(override.canonical_path if override and override.canonical_path else path)
    for entry in entries:
        path = entry.canonical_path or _content_path(entry)
        add_url(path, entry.updated_at or entry.published_at)
    xml = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return Response(content=xml, media_type="application/xml")


def admin_required(request: Request, db: Session, roles: set[str] | None = None) -> AdminUser | None:
    user_id = request.session.get("admin_user_id")
    if not isinstance(user_id, int):
        return None
    user = db.get(AdminUser, user_id)
    if not user or not user.is_active:
        request.session.clear()
        return None
    if roles and user.role not in roles:
        return None
    return user


@app.get("/admin/", name="admin")
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db)
    if not current_admin:
        return RedirectResponse("/admin/login/", status_code=303)
    ctx = base_context(request)
    ctx.update({
        "bookings": db.query(Booking).order_by(Booking.created_at.desc()).all() if current_admin.role == "administrator" else [],
        "testimonials": db.query(Testimonial).order_by(Testimonial.created_at.desc()).all(),
        "reviews": db.query(ServiceReview).order_by(ServiceReview.created_at.desc()).all() if current_admin.role == "administrator" else [],
        "gallery": db.query(GalleryImage).order_by(GalleryImage.order, GalleryImage.created_at.desc()).all(),
        "admin_user": current_admin,
        "admin_role": current_admin.role,
    })
    return templates.TemplateResponse(request, "admin/dashboard.html", ctx)


@app.get("/admin/login/", name="admin_login")
def admin_login(request: Request, db: Session = Depends(get_db)):
    if admin_required(request, db):
        return RedirectResponse("/admin/", status_code=303)
    ctx = base_context(request)
    ctx["login_error"] = ""
    return templates.TemplateResponse(request, "admin/login.html", ctx)


@app.post("/admin/login/", name="admin_login_post")
async def admin_login_post(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    username = str(form.get("username", ""))
    password = str(form.get("password", ""))
    client_key = _admin_client_key(request, "login")
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=15)
    attempts = db.query(AdminLoginAttempt).filter(
        AdminLoginAttempt.client_key == client_key,
        AdminLoginAttempt.created_at >= cutoff,
    ).count()
    if attempts >= 3:
        ctx = base_context(request)
        ctx["login_error"] = "Too many sign-in attempts. Try again later."
        return templates.TemplateResponse(request, "admin/login.html", ctx, status_code=429)

    user = db.query(AdminUser).filter(func.lower(AdminUser.username) == username.lower()).first()
    valid_password = await run_in_threadpool(verify_password, password, user.password_hash if user else DUMMY_PASSWORD_HASH)
    if user and user.is_active and valid_password:
        db.query(AdminLoginAttempt).filter(AdminLoginAttempt.client_key == client_key).delete(synchronize_session=False)
        user.last_login_at = now
        db.commit()
        request.session.clear()
        request.session["admin_user_id"] = user.id
        return RedirectResponse("/admin/", status_code=303)
    db.add(AdminLoginAttempt(client_key=client_key, created_at=now))
    db.query(AdminLoginAttempt).filter(AdminLoginAttempt.created_at < cutoff).delete(synchronize_session=False)
    db.commit()
    ctx = base_context(request)
    ctx["login_error"] = "Invalid username or password."
    return templates.TemplateResponse(request, "admin/login.html", ctx, status_code=401)


@app.post("/admin/logout/", name="admin_logout")
async def admin_logout(request: Request):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    request.session.clear()
    return RedirectResponse("/admin/login/", status_code=303)


def _password_reset_serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.secret_key, salt="admin-password-reset")


def _load_reset_user(token: str, db: Session) -> AdminUser | None:
    try:
        payload = _password_reset_serializer().loads(token, max_age=3600)
    except (BadSignature, SignatureExpired):
        return None
    user_id = payload.get("user_id")
    nonce = payload.get("nonce")
    if not isinstance(user_id, int) or not isinstance(nonce, str):
        return None
    user = db.get(AdminUser, user_id)
    if not user or not user.is_active or not user.reset_nonce or not hmac.compare_digest(user.reset_nonce, nonce):
        return None
    return user


@app.get("/admin/password-reset/", name="admin_password_reset")
def admin_password_reset(request: Request):
    ctx = base_context(request)
    ctx.update({"message": "", "error": ""})
    return templates.TemplateResponse(request, "admin/password_reset.html", ctx)


@app.post("/admin/password-reset/", name="admin_password_reset_post")
async def admin_password_reset_post(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    client_key = _admin_client_key(request, "password-reset")
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=15)
    attempts = db.query(AdminLoginAttempt).filter(
        AdminLoginAttempt.client_key == client_key,
        AdminLoginAttempt.created_at >= cutoff,
    ).count()
    if attempts >= 10:
        ctx = base_context(request)
        ctx.update({"message": "", "error": "Too many requests. Try again later."})
        return templates.TemplateResponse(request, "admin/password_reset.html", ctx, status_code=429)
    db.add(AdminLoginAttempt(client_key=client_key, created_at=now))
    db.query(AdminLoginAttempt).filter(AdminLoginAttempt.created_at < cutoff).delete(synchronize_session=False)
    if not settings.smtp_host or not settings.smtp_sender:
        db.commit()
        ctx = base_context(request)
        ctx.update({"message": "", "error": "Password reset is temporarily unavailable. Contact the site administrator."})
        return templates.TemplateResponse(request, "admin/password_reset.html", ctx, status_code=503)
    email = str(form.get("email", "")).strip().lower()
    user = db.query(AdminUser).filter(func.lower(AdminUser.email) == email, AdminUser.is_active.is_(True)).first()
    if user:
        user.reset_nonce = secrets.token_urlsafe(24)
        db.commit()
        token = _password_reset_serializer().dumps({"user_id": user.id, "nonce": user.reset_nonce})
        reset_url = f"{settings.site_origin}/admin/password-reset/confirm/?token={token}"
        try:
            await run_in_threadpool(send_password_reset_email, user.email, reset_url)
        except MailDeliveryError:
            logger.exception("Password reset delivery failed")
            ctx = base_context(request)
            ctx.update({"message": "", "error": "Password reset is temporarily unavailable. Contact the site administrator."})
            return templates.TemplateResponse(request, "admin/password_reset.html", ctx, status_code=503)
    else:
        db.commit()
    ctx = base_context(request)
    ctx.update({"message": "If an active account matches that email, password reset instructions will be sent.", "error": ""})
    return templates.TemplateResponse(request, "admin/password_reset.html", ctx)


@app.get("/admin/password-reset/confirm/", name="admin_password_reset_confirm")
def admin_password_reset_confirm(request: Request, token: str, db: Session = Depends(get_db)):
    user = _load_reset_user(token, db)
    ctx = base_context(request)
    ctx.update({"token": token if user else "", "error": "" if user else "This reset link is invalid or expired."})
    status_code = 200 if user else 400
    return templates.TemplateResponse(request, "admin/password_reset_confirm.html", ctx, status_code=status_code)


@app.post("/admin/password-reset/confirm/", name="admin_password_reset_confirm_post")
async def admin_password_reset_confirm_post(request: Request, db: Session = Depends(get_db)):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    token = str(form.get("token", ""))
    user = _load_reset_user(token, db)
    password = str(form.get("password", ""))
    confirmation = str(form.get("password_confirmation", ""))
    if not user:
        error = "This reset link is invalid or expired."
    elif len(password) < 12:
        error = "Use a password with at least 12 characters."
    elif len(password) > 1024:
        error = "Password exceeds the maximum length."
    elif not hmac.compare_digest(password, confirmation):
        error = "The password fields do not match."
    else:
        user.password_hash = await run_in_threadpool(hash_password, password)
        user.reset_nonce = secrets.token_urlsafe(24)
        db.commit()
        request.session.clear()
        return RedirectResponse("/admin/login/?password_reset=1", status_code=303)
    ctx = base_context(request)
    ctx.update({"token": token if user else "", "error": error})
    return templates.TemplateResponse(request, "admin/password_reset_confirm.html", ctx, status_code=400)


@app.get("/admin/users/", name="admin_users")
def admin_users(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Administrator access required")
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, "users": db.query(AdminUser).order_by(AdminUser.username).all(), "error": ""})
    return templates.TemplateResponse(request, "admin/users.html", ctx)


@app.post("/admin/users/", name="admin_users_create")
async def admin_users_create(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Administrator access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    username = str(form.get("username", "")).strip()
    email = str(form.get("email", "")).strip().lower()
    password = str(form.get("password", ""))
    role = str(form.get("role", ""))
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,80}", username):
        error = "Username must be 3-80 characters and use letters, numbers, dots, underscores, or hyphens."
    elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        error = "Enter a valid email address."
    elif len(password) < 12:
        error = "Use a password with at least 12 characters."
    elif len(password) > 1024:
        error = "Password exceeds the maximum length."
    elif role not in {"administrator", "editor"}:
        error = "Choose a valid role."
    else:
        password_hash = await run_in_threadpool(hash_password, password)
        db.add(AdminUser(username=username, email=email, password_hash=password_hash, role=role))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            error = "That username or email is already in use."
        else:
            return RedirectResponse("/admin/users/", status_code=303)
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, "users": db.query(AdminUser).order_by(AdminUser.username).all(), "error": error})
    return templates.TemplateResponse(request, "admin/users.html", ctx, status_code=400)


@app.post("/admin/users/{user_id}/update/", name="admin_users_update")
async def admin_users_update(user_id: int, request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Administrator access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    user = db.get(AdminUser, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Administrator account not found")
    role = str(form.get("role", ""))
    is_active = str(form.get("is_active", "")) == "true"
    if role not in {"administrator", "editor"}:
        raise HTTPException(status_code=400, detail="Invalid role")
    if user.id == current_admin.id and (role != "administrator" or not is_active):
        raise HTTPException(status_code=400, detail="You cannot remove your own administrator access")
    user.role = role
    user.is_active = is_active
    db.commit()
    return RedirectResponse("/admin/users/", status_code=303)


def _content_path(entry: ContentEntry) -> str:
    if entry.kind == "post":
        return f"/blog/{entry.slug}/"
    if entry.kind == "service" and entry.slug in SERVICE_PAGE_DATA:
        return {
            "wedding": "/wedding-ganga-aarti.html",
            "birthday": "/birthday-ganga-aarti.html",
            "anniversary": "/anniversary-ganga-aarti.html",
            "private": "/private-ganga-aarti.html",
            "corporate": "/corporate-ganga-aarti.html",
        }[entry.slug]
    if entry.kind == "service":
        return f"/services/{entry.slug}/"
    return f"/pages/{entry.slug}/"


def _content_form_context(entry: ContentEntry | None = None, error: str = "", db: Session | None = None) -> dict:
    media_assets = []
    if db:
        media_assets = db.query(MediaAsset).filter(MediaAsset.resource_type == "image").order_by(MediaAsset.created_at.desc()).all()
    return {
        "entry": entry,
        "media_assets": media_assets,
        "content_kinds": ("page", "service", "post"),
        "error": error,
        "publish_path": _content_path(entry) if entry else "",
    }


def _apply_content_form(entry: ContentEntry, form, current_admin: AdminUser, db: Session) -> str | None:
    kind = str(form.get("kind", ""))
    slug = str(form.get("slug", "")).strip().lower()
    title = str(form.get("title", "")).strip()
    summary = str(form.get("summary", "")).strip()
    body = str(form.get("body", "")).strip()
    meta_title = str(form.get("meta_title", "")).strip()
    meta_description = str(form.get("meta_description", "")).strip()
    canonical_path = str(form.get("canonical_path", "")).strip()
    category = str(form.get("category", "")).strip()
    cover_value = str(form.get("cover_media_id", "")).strip()
    if kind not in {"page", "service", "post"}:
        return "Choose a valid content type."
    if not _valid_slug(slug):
        return "Use a lowercase URL slug containing letters, numbers, and single hyphens."
    if not title or len(title) > 200 or len(summary) > 2000 or len(body) > 100000:
        return "Enter a title (up to 200 characters), a summary (up to 2,000), and body (up to 100,000)."
    if len(meta_title) > 200 or len(meta_description) > 320 or len(category) > 100:
        return "SEO title, description, or category exceeds its allowed length."
    if not _valid_internal_path(canonical_path):
        return "Canonical URL must be a local path beginning with one slash."
    cover_media_id = None
    if cover_value:
        try:
            cover_media_id = int(cover_value)
        except ValueError:
            return "Choose a valid media item."
        media = db.get(MediaAsset, cover_media_id)
        if not media or media.resource_type != "image":
            return "Choose an available image for the cover."

    entry.kind = kind
    entry.slug = slug
    entry.title = title
    entry.summary = summary
    entry.body = body
    entry.category = category
    entry.meta_title = meta_title
    entry.meta_description = meta_description
    entry.canonical_path = canonical_path
    entry.cover_media_id = cover_media_id
    entry.created_by_id = entry.created_by_id or current_admin.id
    should_publish = str(form.get("is_published", "")) in {"on", "true", "1"}
    if should_publish and not entry.is_published:
        entry.published_at = datetime.now(timezone.utc)
    elif not should_publish:
        entry.published_at = None
    entry.is_published = should_publish
    return None


@app.get("/admin/content/", name="admin_content")
def admin_content(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    ctx = base_context(request)
    entries = db.query(ContentEntry).order_by(ContentEntry.kind, ContentEntry.updated_at.desc()).all()
    ctx.update({"admin_user": current_admin, "entries": entries, "content_path": _content_path})
    return templates.TemplateResponse(request, "admin/content.html", ctx)


@app.get("/admin/content/new/", name="admin_content_new")
def admin_content_new(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, **_content_form_context(db=db)})
    return templates.TemplateResponse(request, "admin/content_edit.html", ctx)


@app.get("/admin/content/{entry_id}/edit/", name="admin_content_edit")
def admin_content_edit(entry_id: int, request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    entry = db.get(ContentEntry, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Content entry not found")
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, **_content_form_context(entry, db=db)})
    return templates.TemplateResponse(request, "admin/content_edit.html", ctx)


@app.post("/admin/content/new/", name="admin_content_create")
async def admin_content_create(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    entry = ContentEntry(kind="", slug="", title="", created_by_id=current_admin.id)
    error = _apply_content_form(entry, form, current_admin, db)
    if not error:
        db.add(entry)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            error = "An entry with this content type and slug already exists."
        else:
            return RedirectResponse("/admin/content/", status_code=303)
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, **_content_form_context(entry, error, db)})
    return templates.TemplateResponse(request, "admin/content_edit.html", ctx, status_code=400)


@app.post("/admin/content/{entry_id}/edit/", name="admin_content_update")
async def admin_content_update(entry_id: int, request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    entry = db.get(ContentEntry, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Content entry not found")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    error = _apply_content_form(entry, form, current_admin, db)
    if not error:
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            error = "An entry with this content type and slug already exists."
        else:
            return RedirectResponse("/admin/content/", status_code=303)
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, **_content_form_context(entry, error, db)})
    return templates.TemplateResponse(request, "admin/content_edit.html", ctx, status_code=400)


SEO_PATHS = (
    ("/", "Homepage"),
    ("/services/", "Services"),
    ("/booking/", "Booking"),
    ("/about/", "About"),
    ("/gallery/", "Gallery"),
    ("/ratings/", "Ratings"),
    ("/kashi-ganga-aarti-timing/", "Aarti timing guide"),
    ("/ganga-aarti-booking/", "Booking guide"),
    ("/dashashwamedh-ghat-aarti/", "Dashashwamedh Ghat guide"),
    ("/privacy-policy/", "Privacy policy"),
    ("/disclaimer/", "Disclaimer"),
)


@app.get("/admin/seo/", name="admin_seo")
def admin_seo(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    overrides = {item.path: item for item in db.query(SEOOverride).all()}
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, "seo_paths": SEO_PATHS, "overrides": overrides, "error": ""})
    return templates.TemplateResponse(request, "admin/seo.html", ctx)


@app.post("/admin/seo/", name="admin_seo_update")
async def admin_seo_update(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    path = str(form.get("path", ""))
    title = str(form.get("title", "")).strip()
    description = str(form.get("description", "")).strip()
    canonical_path = str(form.get("canonical_path", "")).strip()
    is_indexable = str(form.get("is_indexable", "")) in {"on", "true", "1"}
    if path not in {item[0] for item in SEO_PATHS}:
        raise HTTPException(status_code=400, detail="Choose a supported public page")
    if len(title) > 200 or len(description) > 320 or not _valid_internal_path(canonical_path):
        error = "Title, description, or canonical path is invalid."
    else:
        override = db.query(SEOOverride).filter(SEOOverride.path == path).first()
        if not override:
            override = SEOOverride(path=path)
            db.add(override)
        override.title = title
        override.description = description
        override.canonical_path = canonical_path
        override.is_indexable = is_indexable
        db.commit()
        return RedirectResponse("/admin/seo/", status_code=303)
    overrides = {item.path: item for item in db.query(SEOOverride).all()}
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, "seo_paths": SEO_PATHS, "overrides": overrides, "error": error})
    return templates.TemplateResponse(request, "admin/seo.html", ctx, status_code=400)


@app.get("/admin/seo/local-business/", name="admin_local_business_profile")
def admin_local_business_profile(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    profile = db.get(LocalBusinessProfile, 1) or LocalBusinessProfile(id=1)
    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, "profile": profile, "error": ""})
    return templates.TemplateResponse(request, "admin/local_business_profile.html", ctx)


@app.post("/admin/seo/local-business/", name="admin_local_business_profile_update")
async def admin_local_business_profile_update(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    profile = db.get(LocalBusinessProfile, 1) or LocalBusinessProfile(id=1)
    profile.business_name = str(form.get("business_name", "")).strip()
    profile.phone = str(form.get("phone", "")).strip()
    profile.email = str(form.get("email", "")).strip()
    profile.street_address = str(form.get("street_address", "")).strip()
    profile.city = str(form.get("city", "")).strip()
    profile.region = str(form.get("region", "")).strip()
    profile.postal_code = str(form.get("postal_code", "")).strip()
    profile.country_code = str(form.get("country_code", "IN")).strip().upper()
    profile.service_area = str(form.get("service_area", "")).strip()
    profile.is_verified = str(form.get("is_verified", "")) in {"on", "true", "1"}

    field_limits = {
        "business_name": 200,
        "phone": 30,
        "email": 254,
        "street_address": 300,
        "city": 120,
        "region": 120,
        "postal_code": 20,
        "service_area": 200,
    }
    invalid_length = any(len(getattr(profile, field)) > limit for field, limit in field_limits.items())
    invalid_phone = bool(profile.phone and not re.fullmatch(r"\+?[0-9][0-9\s().-]{5,28}", profile.phone))
    invalid_email = bool(profile.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", profile.email))
    missing_verified_fields = profile.is_verified and not all((
        profile.business_name, profile.phone, profile.city, profile.region,
    ))
    invalid_country = not re.fullmatch(r"[A-Z]{2}", profile.country_code)
    if invalid_length or invalid_phone or invalid_email or missing_verified_fields or invalid_country:
        error = "Review the field lengths and contact details. Verified profiles require a business name, phone, city, and region."
    else:
        db.add(profile)
        db.commit()
        return RedirectResponse("/admin/seo/local-business/", status_code=303)

    ctx = base_context(request)
    ctx.update({"admin_user": current_admin, "profile": profile, "error": error})
    return templates.TemplateResponse(request, "admin/local_business_profile.html", ctx, status_code=400)


@app.get("/admin/media/", name="admin_media")
def admin_media(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    ctx = base_context(request)
    ctx.update({
        "admin_user": current_admin,
        "media_assets": db.query(MediaAsset).order_by(MediaAsset.created_at.desc()).all(),
        "error": "",
    })
    return templates.TemplateResponse(request, "admin/media.html", ctx)


@app.post("/admin/media/upload/", name="admin_media_upload")
async def admin_media_upload(request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator", "editor"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Editor access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    upload = form.get("file")
    title = str(form.get("title", "")).strip()
    alt_text = str(form.get("alt_text", "")).strip()
    category = str(form.get("category", "ceremony"))
    if not isinstance(upload, StarletteUploadFile) or not upload.filename:
        error = "Choose an image or video file."
        status_code = 400
    elif not title or len(title) > 200 or len(alt_text) > 300:
        error = "Provide a title of up to 200 characters and alt text of up to 300 characters."
        status_code = 400
    elif category not in {value for value, _ in GALLERY_CATEGORIES}:
        error = "Choose a valid gallery category."
        status_code = 400
    else:
        content = await upload.read(MAX_UPLOAD_BYTES + 1)
        content_type = detect_media_type(content)
        if len(content) > MAX_UPLOAD_BYTES:
            error = "The maximum upload size is 25 MB."
            status_code = 400
        elif not content_type or content_type not in ALLOWED_MEDIA_TYPES:
            error = "Upload a valid JPEG, PNG, WebP, MP4, or WebM file."
            status_code = 400
        else:
            try:
                stored = await upload_to_cloudinary(content, content_type, title)
            except MediaStorageError as exc:
                logger.warning("Media upload rejected: %s", exc)
                error = str(exc)
                status_code = 503
            else:
                asset = MediaAsset(
                    public_id=stored["public_id"],
                    url=stored["url"],
                    resource_type=stored["resource_type"],
                    title=title,
                    alt_text=alt_text,
                    created_by_id=current_admin.id,
                )
                db.add(asset)
                if stored["resource_type"] == "image":
                    db.add(GalleryImage(
                        title=title,
                        image=stored["url"],
                        category=category,
                        caption=alt_text,
                        is_active=False,
                    ))
                try:
                    db.commit()
                except IntegrityError as exc:
                    db.rollback()
                    try:
                        await delete_from_cloudinary(stored["public_id"], stored["resource_type"])
                    except MediaStorageError:
                        logger.exception("Could not clean up an unrecorded cloud media upload")
                    raise HTTPException(status_code=500, detail="Media metadata could not be saved.") from exc
                return RedirectResponse("/admin/media/", status_code=303)
    ctx = base_context(request)
    ctx.update({
        "admin_user": current_admin,
        "media_assets": db.query(MediaAsset).order_by(MediaAsset.created_at.desc()).all(),
        "error": error,
    })
    return templates.TemplateResponse(request, "admin/media.html", ctx, status_code=status_code)


@app.post("/admin/media/{media_id}/delete/", name="admin_media_delete")
async def admin_media_delete(media_id: int, request: Request, db: Session = Depends(get_db)):
    current_admin = admin_required(request, db, {"administrator"})
    if not current_admin:
        raise HTTPException(status_code=403, detail="Administrator access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    asset = db.get(MediaAsset, media_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Media item not found")
    if db.query(ContentEntry).filter(ContentEntry.cover_media_id == asset.id).first():
        raise HTTPException(status_code=409, detail="Remove this media item from content before deleting it.")
    try:
        await delete_from_cloudinary(asset.public_id, asset.resource_type)
    except MediaStorageError as exc:
        logger.warning("Media deletion rejected: %s", exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.query(GalleryImage).filter(GalleryImage.image == asset.url).delete(synchronize_session=False)
    db.delete(asset)
    db.commit()
    return RedirectResponse("/admin/media/", status_code=303)


@app.post("/admin/bookings/{booking_id}/status", name="admin_booking_status")
async def admin_booking_status(booking_id: int, request: Request, db: Session = Depends(get_db)):
    if not admin_required(request, db, {"administrator"}):
        raise HTTPException(status_code=403, detail="Administrator access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    booking = db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    status = str(form.get("status", ""))
    if status not in {"pending", "confirmed", "completed", "cancelled"}:
        raise HTTPException(status_code=400, detail="Invalid status")
    booking.status = status
    db.commit()
    return RedirectResponse("/admin/", status_code=303)


@app.post("/admin/reviews/{review_id}/toggle", name="admin_review_toggle")
async def admin_review_toggle(review_id: int, request: Request, db: Session = Depends(get_db)):
    if not admin_required(request, db, {"administrator"}):
        raise HTTPException(status_code=403, detail="Administrator access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    review = db.get(ServiceReview, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    review.is_active = not review.is_active
    db.commit()
    return RedirectResponse("/admin/", status_code=303)


@app.post("/admin/gallery/{image_id}/toggle", name="admin_gallery_toggle")
async def admin_gallery_toggle(image_id: int, request: Request, db: Session = Depends(get_db)):
    if not admin_required(request, db, {"administrator", "editor"}):
        raise HTTPException(status_code=403, detail="Editor access required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    image = db.get(GalleryImage, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Gallery image not found")
    image.is_active = not image.is_active
    db.commit()
    return RedirectResponse("/admin/", status_code=303)
