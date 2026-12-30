"""Send one email through the Gmail API using the user's connected account."""

import base64
import logging
from email.message import EmailMessage

from models import GmailAccount

log = logging.getLogger("fmail.gmail_send")


def _build_mime(to, subject, body_text, body_html=None, attachments=None) -> bytes:
    msg = EmailMessage()
    msg["To"] = to
    msg["Subject"] = subject
    if body_html:
        msg.set_content(body_text or "")
        msg.add_alternative(body_html, subtype="html")
    else:
        msg.set_content(body_text or "")
    for att in attachments or []:
        ct = att.get("content_type") or "application/octet-stream"
        maintype, _, subtype = ct.partition("/")
        if not subtype:
            maintype, subtype = "application", "octet-stream"
        msg.add_attachment(
            att["content_bytes"],
            maintype=maintype,
            subtype=subtype,
            filename=att.get("filename") or "attachment",
        )
    return msg.as_bytes()


async def send_via_gmail(account: GmailAccount, to, subject, body_text,
                          body_html=None, attachments=None) -> dict:
    """Returns {gmail_id, gmail_thread_id} on success."""
    import asyncio
    from modules.gmail.sync import _gmail_service

    service = await asyncio.to_thread(_gmail_service, account)
    raw = _build_mime(to, subject, body_text, body_html, attachments)
    encoded = base64.urlsafe_b64encode(raw).decode("ascii")
    result = await asyncio.to_thread(
        service.users().messages().send(userId="me", body={"raw": encoded}).execute
    )
    return {
        "gmail_id": result.get("id"),
        "gmail_thread_id": result.get("threadId"),
    }
