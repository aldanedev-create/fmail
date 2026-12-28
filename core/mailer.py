"""Outbound email via flaxon.mail. Dev mode logs to console when MAIL_HOST is empty."""

import logging
from typing import Iterable

from core.app_setup import get_app

log = logging.getLogger("fmail.mailer")


async def send_mail(
    to: str,
    subject: str,
    body_text: str,
    body_html: str | None = None,
    attachments: Iterable[dict] | None = None,
) -> None:
    """Send one email. `attachments` is a list of {filename, content_bytes, content_type}."""
    settings = get_app().settings
    host = getattr(settings, "MAIL_HOST", "")

    if not host:
        # Dev mode — nothing leaves the process
        log.info("MAIL to=%s subject=%r attachments=%d",
                 to, subject, len(list(attachments or [])))
        print(f"[fmail/mailer] to={to} subject={subject!r}")
        return

    # Real SMTP — the flaxon.mail fluent builder
    from flaxon.mail import Mailer, SMTPAdapter  # local import so tests don't need it

    adapter = SMTPAdapter(
        host=host,
        port=settings.MAIL_PORT,
        username=settings.MAIL_USERNAME,
        password=settings.MAIL_PASSWORD,
        use_tls=settings.MAIL_USE_TLS,
        use_ssl=settings.MAIL_USE_SSL,
    )
    mailer = Mailer(adapter)

    msg = (
        mailer.to(to)
        .from_(settings.MAIL_FROM)
        .subject(subject)
        .text(body_text)
    )
    if body_html:
        msg = msg.html(body_html)
    for att in attachments or []:
        msg = msg.attach(att["filename"], att["content_bytes"])
    await msg.send()
