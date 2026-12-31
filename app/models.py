from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Booking(Base):
    __tablename__ = "main_booking"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    phone: Mapped[str] = mapped_column(String(15))
    email: Mapped[str] = mapped_column(String(254))
    event_type: Mapped[str] = mapped_column(String(50))
    event_date: Mapped[date] = mapped_column(Date)
    location: Mapped[str] = mapped_column(String(500))
    message: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class Testimonial(Base):
    __tablename__ = "main_testimonial"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    location: Mapped[str] = mapped_column(String(200), default="")
    event_type: Mapped[str] = mapped_column(String(100))
    message: Mapped[str] = mapped_column(Text)
    rating: Mapped[int] = mapped_column(Integer, default=5)
    image: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    @property
    def image_url(self) -> str | None:
        return f"/media/{self.image}" if self.image else None


class ServiceReview(Base):
    __tablename__ = "main_servicereview"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    service_type: Mapped[str] = mapped_column(String(50))
    rating: Mapped[int] = mapped_column(Integer, default=5)
    review: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(String(200), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    def get_service_type_display(self) -> str:
        return dict(SERVICE_TYPES).get(self.service_type, self.service_type)


class GalleryImage(Base):
    __tablename__ = "main_galleryimage"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    image: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(50), default="ceremony")
    caption: Mapped[str] = mapped_column(String(300), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    @property
    def image_url(self) -> str:
        return f"/media/{self.image.lstrip('/')}"


SERVICE_TYPES = [
    ("wedding", "Wedding Ganga Aarti"),
    ("birthday", "Birthday Aarti"),
    ("anniversary", "Anniversary Aarti"),
    ("spiritual", "Spiritual Ceremonies"),
    ("ganga_aarti", "Ganga Evening Aarti Experience"),
]

GALLERY_CATEGORIES = [
    ("wedding", "Wedding"),
    ("birthday", "Birthday"),
    ("anniversary", "Anniversary"),
    ("ceremony", "Ceremony"),
    ("ganga_aarti", "Ganga Aarti"),
    ("other", "Other"),
]
