"""POST /webhooks/inbound — signature-verified inbound email ingestion."""

import base64
import hashlib
import hmac
import json
import re
from datetime import datetime, timezone

from flaxon import Request
from flaxon.db import in_transaction
from flaxon.exceptions import HTTPException

from core.app_setup import get_app
from models import Attachment, Message, User
from modules.mail.service import find_or_create_thread, save_attachment_bytes
from modules.realtime.service import broadcast_new_mail

from .module import inbound


def _signature_ok(secret: str, body: bytes, received: str) -> bool:
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, received or "")


def _sanitize_html(html: str) -> str:
    """Sanitize inbound HTML with nh3. Disallows <img> to block tracking pixels."""
    import nh3
    ALLOWED_TAGS = {
        "p", "br", "hr", "a", "strong", "b", "em", "i", "u",
        "ul", "ol", "li", "blockquote", "code", "pre",
        "h1", "h2", "h3", "h4", "h5", "h6",
        "table", "thead", "tbody", "tr", "td", "th",
    }
    ALLOWED_ATTRS = {"a": {"href", "title"}}
    return nh3.clean(html, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS)


@inbound.post("/webhooks/inbound")
async def inbound_webhook(request: Request):
    settings = get_app().settings
    if not getattr(settings, "INBOUND_ENABLED", True):
        raise HTTPException(503, "Inbound webhook disabled")
    if not settings.INBOUND_WEBHOOK_SECRET:
        # No default secret — the endpoint stays disabled until one is configured.
        raise HTTPException(503, "Webhook not configured")
    body = await request.body()
    sig = request.headers.get("x-inbound-signature", "")

    if not sig:
        raise HTTPException(401, "Missing signature")
    if not _signature_ok(settings.INBOUND_WEBHOOK_SECRET, body, sig):
        raise HTTPException(403, "Invalid signature")

    try:
        payload = json.loads(body)
    except Exception:
        raise HTTPException(400, "Malformed JSON")

    to_email = (payload.get("to") or "").lower().strip()
    if not to_email:
        raise HTTPException(400, "Missing recipient")

    user = await User.get_or_none(email=to_email)
    if not user:
        return {"detail": "No matching recipient"}  # 200 — avoid provider retry loops

    external_id = payload.get("external_id")
    if external_id:
        dup = await Message.filter(owner=user, external_id=external_id).count()
        if dup:
            return {"detail": "Duplicate"}

    sender = (payload.get("from") or "unknown@external").strip()
    subject = (payload.get("subject") or "")[:200]
    text = (payload.get("text") or "")[:20000]
    html = payload.get("html")
    if html:
        html = _sanitize_html(html)

    now = datetime.now(timezone.utc)
    attachments_payload = payload.get("attachments") or []

    attachment_files = []
    for a in attachments_payload:
        try:
            content = base64.b64decode(a.get("content_base64", ""))
        except Exception:
            continue
        attachment_files.append({
            "filename": a.get("filename", "attachment"),
            "content_type": a.get("content_type", "application/octet-stream"),
            "content": content,
        })

    async with in_transaction():
        thread = await find_or_create_thread(user, subject, now)
        msg = await Message.create(
            owner=user, thread=thread, folder="inbox",
            sender=sender, recipient=to_email,
            subject=subject, body=text, body_html=html,
            external_id=external_id,
        )
        for f in attachment_files:
            meta = await save_attachment_bytes(f["filename"], f["content_type"], f["content"])
            await Attachment.create(
                message=msg,
                filename=meta["filename"],
                content_type=meta["content_type"],
                size=meta["size"],
                storage_key=meta["storage_key"],
            )

    await broadcast_new_mail(user.id)
    return {"detail": "Delivered", "message_id": msg.id}
