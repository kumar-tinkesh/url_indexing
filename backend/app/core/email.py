"""Send email over SMTP. Dev: Mailpit (http://localhost:8026). Prod: any SMTP provider.

Use `queue_email(...)` from request handlers (sent by the Celery worker, doesn't slow the
request); `send_email(...)` sends right away.
"""

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import make_msgid

from app.core.config import settings

log = logging.getLogger(__name__)


def send_email(to: str, subject: str, text: str, html: str | None = None) -> bool:
    """Returns True if handed to the SMTP server. Never raises."""
    if not settings.SMTP_HOST:
        log.info("SMTP not configured; email to %s not sent: %s", to, subject)
        return False
    msg = EmailMessage()
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid()
    msg.set_content(text)
    if html:
        msg.add_alternative(html, subtype="html")
    try:
        if settings.SMTP_SSL:
            server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20,
                                      context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20)
        with server:
            if settings.SMTP_STARTTLS and not settings.SMTP_SSL:
                server.starttls(context=ssl.create_default_context())
            if settings.SMTP_USER:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except (smtplib.SMTPException, OSError) as e:
        log.error("Sending email to %s failed: %s", to, e)
        return False


def queue_email(to: str, subject: str, text: str, html: str | None = None) -> None:
    """Send via the worker; falls back to sending now if the queue is down."""
    from app.workers.tasks import send_email_task  # avoid import cycle

    try:
        send_email_task.delay(to, subject, text, html)
    except Exception:
        log.warning("Email queue unavailable, sending inline")
        send_email(to, subject, text, html)
