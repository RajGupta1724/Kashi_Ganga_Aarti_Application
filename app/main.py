import hashlib
import hmac
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy import func
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import FileResponse

from app.config import BASE_DIR, get_settings
from app.database import Base, engine, get_db
from app.models import (
    Booking,
    GalleryImage,
    GALLERY_CATEGORIES,
    ServiceReview,
    SERVICE_TYPES,
    Testimonial,
)
from app.schemas import BookingCreate, ServiceReviewCreate


settings = get_settings()
Base.metadata.create_all(bind=engine)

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


def base_context(request: Request) -> dict:
    origin = str(request.base_url).rstrip("/")
    return {
        "request": request,
        "site_origin": origin,
        "whatsapp_number": settings.whatsapp_number,
        "site_name": "Kashi Ganga",
        "site_phone_primary": "+91 92350 54005",
        "site_email": "rajgupta1782005@gmail.com",
        "site_address": "Assi Ghat, Varanasi, Uttar Pradesh 221005",
        "csrf_token": csrf_token(request),
    }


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
    review = ServiceReview(**payload.model_dump())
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
def services(request: Request):
    ctx = base_context(request)
    return templates.TemplateResponse(request, "services.html", ctx)


def service_page(request: Request, key: str):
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
    origin = str(request.base_url).rstrip("/")
    return PlainTextResponse(f"User-agent: *\nAllow: /\nSitemap: {origin}/sitemap.xml\n")


@app.get("/sitemap.xml", name="sitemap")
def sitemap(request: Request):
    ctx = base_context(request)
    ctx["lastmod_now"] = datetime.now(timezone.utc).isoformat()
    return templates.TemplateResponse(request, "sitemap.xml", ctx, headers={"Content-Type": "application/xml"})


def verify_admin_password(password: str) -> bool:
    username = os.getenv("ADMIN_USERNAME", "admin")
    password_hash = os.getenv("ADMIN_PASSWORD_HASH")
    fallback = os.getenv("ADMIN_PASSWORD")
    if password_hash:
        try:
            iterations, salt, digest = password_hash.split("$")
            candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations)).hex()
            return hmac.compare_digest(candidate, digest)
        except (ValueError, TypeError):
            return False
    return bool(fallback and hmac.compare_digest(password, fallback))


def admin_required(request: Request) -> bool:
    return request.session.get("admin_authenticated") is True


@app.get("/admin/", name="admin")
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    if not admin_required(request):
        return RedirectResponse("/admin/login/", status_code=303)
    ctx = base_context(request)
    ctx.update({
        "bookings": db.query(Booking).order_by(Booking.created_at.desc()).all(),
        "testimonials": db.query(Testimonial).order_by(Testimonial.created_at.desc()).all(),
        "reviews": db.query(ServiceReview).order_by(ServiceReview.created_at.desc()).all(),
        "gallery": db.query(GalleryImage).order_by(GalleryImage.order, GalleryImage.created_at.desc()).all(),
        "admin_user": request.session.get("admin_user", "admin"),
    })
    return templates.TemplateResponse(request, "admin/dashboard.html", ctx)


@app.get("/admin/login/", name="admin_login")
def admin_login(request: Request):
    if admin_required(request):
        return RedirectResponse("/admin/", status_code=303)
    ctx = base_context(request)
    ctx["login_error"] = ""
    return templates.TemplateResponse(request, "admin/login.html", ctx)


@app.post("/admin/login/", name="admin_login_post")
async def admin_login_post(request: Request):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    username = str(form.get("username", ""))
    password = str(form.get("password", ""))
    expected_username = os.getenv("ADMIN_USERNAME", "admin")
    if hmac.compare_digest(username, expected_username) and verify_admin_password(password):
        request.session["admin_authenticated"] = True
        request.session["admin_user"] = username
        return RedirectResponse("/admin/", status_code=303)
    ctx = base_context(request)
    ctx["login_error"] = "Invalid username or password."
    return templates.TemplateResponse(request, "admin/login.html", ctx, status_code=401)


@app.post("/admin/logout/", name="admin_logout")
async def admin_logout(request: Request):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    request.session.clear()
    return RedirectResponse("/admin/login/", status_code=303)


@app.post("/admin/bookings/{booking_id}/status", name="admin_booking_status")
async def admin_booking_status(booking_id: int, request: Request, db: Session = Depends(get_db)):
    if not admin_required(request):
        raise HTTPException(status_code=401, detail="Authentication required")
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
    if not admin_required(request):
        raise HTTPException(status_code=401, detail="Authentication required")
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
    if not admin_required(request):
        raise HTTPException(status_code=401, detail="Authentication required")
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token", "")))
    image = db.get(GalleryImage, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Gallery image not found")
    image.is_active = not image.is_active
    db.commit()
    return RedirectResponse("/admin/", status_code=303)
