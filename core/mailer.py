"""Outbound email. Chooses Gmail API (if the sender has a connected account)
or SMTP/console (fallback)."""

import logging
from typing import Iterable

from core.app_setup import get_app

log = logging.getLogger("fmail.mailer")


async def send_mail(user, to, subject, body_text,
                    body_html=None, attachments=None) -> dict | None:
    """Send one email.

    If `user` has a connected GmailAccount, delivery goes via the Gmail API.
    Otherwise SMTP is used (or console in dev when MAIL_HOST is empty).

    Returns {gmail_id, gmail_thread_id} when sent via Gmail, else None.
    """
    from models import GmailAccount

    gmail_account = await GmailAccount.get_or_none(user=user) if user is not None else None
    if gmail_account:
        from modules.gmail.send import send_via_gmail
        return await send_via_gmail(
            gmail_account, to, subject, body_text,
            body_html=body_html, attachments=attachments,
        )

    settings = get_app().settings
    host = getattr(settings, "MAIL_HOST", "")

    if not host:
        log.info("MAIL (console) to=%s subject=%r", to, subject)
        print(f"[fmail/mailer] to={to} subject={subject!r}")
        return None

    from flaxon.mail import Mailer, SMTPAdapter
    adapter = SMTPAdapter(
        host=host, port=settings.MAIL_PORT,
        username=settings.MAIL_USERNAME, password=settings.MAIL_PASSWORD,
        use_tls=settings.MAIL_USE_TLS, use_ssl=settings.MAIL_USE_SSL,
    )
    mailer = Mailer(adapter)
    msg = mailer.to(to).from_(settings.MAIL_FROM).subject(subject).text(body_text)
    if body_html:
        msg = msg.html(body_html)
    for att in attachments or []:
        msg = msg.attach(att["filename"], att["content_bytes"])
    await msg.send()
    return None
