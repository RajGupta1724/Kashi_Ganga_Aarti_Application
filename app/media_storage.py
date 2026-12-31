import hashlib
import logging
import time
from urllib.parse import quote

import httpx

from app.config import get_settings


logger = logging.getLogger(__name__)
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_MEDIA_TYPES = {
    "image/jpeg": ("image", "jpg"),
    "image/png": ("image", "png"),
    "image/webp": ("image", "webp"),
    "video/mp4": ("video", "mp4"),
    "video/webm": ("video", "webm"),
}


class MediaStorageError(RuntimeError):
    pass


def detect_media_type(content: bytes) -> str | None:
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return "image/webp"
    if len(content) >= 12 and content[4:8] == b"ftyp":
        return "video/mp4"
    if content.startswith(b"\x1aE\xdf\xa3"):
        return "video/webm"
    return None


def _signature(parameters: dict[str, str], secret: str) -> str:
    signed = "&".join(f"{key}={value}" for key, value in sorted(parameters.items()))
    return hashlib.sha1(f"{signed}{secret}".encode("utf-8")).hexdigest()


def _credentials() -> tuple[str, str, str]:
    settings = get_settings()
    if not all((settings.cloudinary_cloud_name, settings.cloudinary_api_key, settings.cloudinary_api_secret)):
        raise MediaStorageError("Durable media storage is not configured.")
    return settings.cloudinary_cloud_name, settings.cloudinary_api_key, settings.cloudinary_api_secret


async def upload_to_cloudinary(content: bytes, content_type: str, title: str) -> dict[str, str]:
    resource_type = ALLOWED_MEDIA_TYPES.get(content_type)
    if resource_type is None:
        raise MediaStorageError("Unsupported media type.")
    if not content or len(content) > MAX_UPLOAD_BYTES:
        raise MediaStorageError("Media file is empty or exceeds the 25 MB limit.")

    cloud_name, api_key, api_secret = _credentials()
    timestamp = str(int(time.time()))
    parameters = {
        "context": f"title={title[:200]}",
        "folder": "kashi-ganga",
        "public_id": f"{int(time.time() * 1000)}-{hashlib.sha256(content).hexdigest()[:12]}",
        "timestamp": timestamp,
    }
    signature = _signature(parameters, api_secret)
    endpoint = f"https://api.cloudinary.com/v1_1/{quote(cloud_name, safe='')}/{resource_type[0]}/upload"
    data = {
        **parameters,
        "api_key": api_key,
        "signature": signature,
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                endpoint,
                data=data,
                files={"file": (f"upload.{resource_type[1]}", content, content_type)},
            )
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.exception("Cloud media upload failed")
        raise MediaStorageError("The media provider could not store this file.") from exc

    if not result.get("secure_url") or not result.get("public_id"):
        raise MediaStorageError("The media provider returned an incomplete upload result.")
    return {
        "url": str(result["secure_url"]),
        "public_id": str(result["public_id"]),
        "resource_type": resource_type[0],
    }


async def delete_from_cloudinary(public_id: str, resource_type: str) -> None:
    if resource_type not in {"image", "video"}:
        raise MediaStorageError("Unsupported media resource type.")
    cloud_name, api_key, api_secret = _credentials()
    timestamp = str(int(time.time()))
    parameters = {"invalidate": "true", "public_id": public_id, "timestamp": timestamp}
    signature = _signature(parameters, api_secret)
    endpoint = f"https://api.cloudinary.com/v1_1/{quote(cloud_name, safe='')}/{resource_type}/destroy"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                endpoint,
                data={**parameters, "api_key": api_key, "signature": signature},
            )
            response.raise_for_status()
            result = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.exception("Cloud media deletion failed")
        raise MediaStorageError("The media provider could not delete this file.") from exc

    if result.get("result") not in {"ok", "not found"}:
        raise MediaStorageError("The media provider rejected the deletion request.")
