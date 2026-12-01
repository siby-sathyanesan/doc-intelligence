from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings


async def send_verification_email(recipient: str, token: str) -> None:
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM
    message["To"] = recipient
    message["Subject"] = "Verify your email"
    message.set_content(
        "Use this token to verify your email:\n\n"
        f"{token}\n\n"
        "Send it to POST /api/v1/auth/verify-email."
    )
    await aiosmtplib.send(
        message,
        hostname=settings.SMTP_HOST,
        port=settings.SMTP_PORT,
    )
