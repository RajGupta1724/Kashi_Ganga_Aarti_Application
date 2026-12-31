import smtplib
from email.message import EmailMessage

from app.config import get_settings


class MailDeliveryError(RuntimeError):
    pass


def send_password_reset_email(recipient: str, reset_url: str) -> None:
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_sender:
        raise MailDeliveryError("Password reset email is not configured.")

    message = EmailMessage()
    message["Subject"] = "Reset your Kashi Ganga admin password"
    message["From"] = settings.smtp_sender
    message["To"] = recipient
    message.set_content(
        "A password reset was requested for your Kashi Ganga admin account. "
        "Use this one-time link within 60 minutes:\n\n"
        f"{reset_url}\n\n"
        "If you did not request this, you can ignore this message."
    )

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as client:
            if settings.smtp_use_tls:
                client.starttls()
            if settings.smtp_username:
                client.login(settings.smtp_username, settings.smtp_password)
            client.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        raise MailDeliveryError("Password reset email could not be delivered.") from exc
