import datetime
import re

from pydantic import BaseModel, EmailStr, Field, field_validator


EVENT_TYPES = {"wedding", "birthday", "anniversary", "spiritual", "satyanarayan", "mundan", "other"}
SERVICE_TYPES = {"wedding", "birthday", "anniversary", "spiritual", "ganga_aarti"}


class BookingCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    phone: str = Field(min_length=9, max_length=15)
    email: EmailStr
    event_type: str
    event_date: datetime.date
    location: str = Field(min_length=1, max_length=500)
    message: str = Field(default="", max_length=5000)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if len(digits) < 9 or len(digits) > 15:
            raise ValueError("Enter a valid phone number (9-15 digits).")
        return value.strip()

    @field_validator("event_type")
    @classmethod
    def validate_event_type(cls, value: str) -> str:
        if value not in EVENT_TYPES:
            raise ValueError("Invalid event type.")
        return value

    @field_validator("event_date")
    @classmethod
    def validate_event_date(cls, value: datetime.date) -> datetime.date:
        if value < datetime.date.today():
            raise ValueError("Event date cannot be in the past.")
        return value


class ServiceReviewCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    service_type: str
    rating: int = Field(ge=1, le=5)
    review: str = Field(min_length=1, max_length=5000)
    location: str = Field(default="", max_length=200)

    @field_validator("service_type")
    @classmethod
    def validate_service_type(cls, value: str) -> str:
        if value not in SERVICE_TYPES:
            raise ValueError("Invalid service type.")
        return value
