"""All outgoing email texts in one place. Each returns (subject, text, html)."""

from html import escape

from app.core.config import settings


def _wrap(title: str, body_html: str, button: tuple[str, str] | None = None) -> str:
    btn = ""
    if button:
        label, url = button
        btn = (
            f'<p style="margin:24px 0"><a href="{escape(url)}" style="background:#0f172a;color:#fff;'
            f'padding:10px 18px;border-radius:6px;text-decoration:none">{escape(label)}</a></p>'
            f'<p style="color:#64748b;font-size:12px">Or open: {escape(url)}</p>'
        )
    return (
        f'<div style="font-family:system-ui,sans-serif;max-width:520px;margin:auto;color:#0f172a">'
        f"<h2>{escape(title)}</h2>{body_html}{btn}"
        f'<p style="color:#94a3b8;font-size:12px;margin-top:32px">{escape(settings.APP_NAME)}</p></div>'
    )


def verify_email(link: str) -> tuple[str, str, str]:
    subject = f"Confirm your email for {settings.APP_NAME}"
    text = f"Confirm your email address by opening this link (valid 48 hours):\n\n{link}\n"
    html = _wrap("Confirm your email", "<p>Click below to confirm your email address.</p>",
                 ("Confirm email", link))
    return subject, text, html


def password_reset(link: str) -> tuple[str, str, str]:
    subject = f"Reset your {settings.APP_NAME} password"
    text = (f"Someone asked to reset your password. If it was you, open this link (valid 1 hour):\n\n"
            f"{link}\n\nIf not, ignore this email; your password stays the same.\n")
    html = _wrap("Reset your password",
                 "<p>Someone asked to reset your password. If it was you, click below (valid 1 hour).</p>"
                 "<p>If not, ignore this email.</p>", ("Reset password", link))
    return subject, text, html


def password_changed() -> tuple[str, str, str]:
    subject = f"Your {settings.APP_NAME} password was changed"
    text = "Your password was just changed. If this wasn't you, reset it now and contact the admin.\n"
    html = _wrap("Password changed", f"<p>{escape(text)}</p>")
    return subject, text, html


def submission_checked(submission_id: int, total: int, indexed: int, link: str) -> tuple[str, str, str]:
    subject = f"Index results: {indexed} of {total} URLs indexed (submission #{submission_id})"
    text = (f"All scheduled index checks for submission #{submission_id} are done.\n"
            f"Indexed: {indexed} of {total}.\n\nDetails: {link}\n")
    html = _wrap(f"Submission #{submission_id}: checks complete",
                 f"<p><b>{indexed}</b> of <b>{total}</b> submitted URLs are indexed.</p>",
                 ("View details", link))
    return subject, text, html
