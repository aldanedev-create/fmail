"""Pull Gmail messages into local Message rows. Pure function: given a
GmailAccount, sync it via the Gmail API (mocked in tests)."""

import base64
import logging
from datetime import datetime, timezone

from googleapiclient.discovery import build

from models import Attachment, GmailAccount, Label, Message, MessageLabel, Thread
from modules.gmail.oauth import fresh_credentials
from modules.mail.service import save_attachment_bytes

log = logging.getLogger("fmail.gmail_sync")

GMAIL_FOLDER_MAP = {
    "INBOX": "inbox",
    "SENT": "sent",
    "TRASH": "trash",
    "SPAM": "spam",
    "DRAFT": "draft",
}

SYSTEM_LABELS = set(GMAIL_FOLDER_MAP) | {"STARRED", "IMPORTANT", "UNREAD", "READ"}


def _gmail_service(account):
    """Build the Gmail API client. Tests mock this."""
    creds = fresh_credentials(account)
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _header(headers, name):
    for h in headers or []:
        if (h.get("name") or "").lower() == name.lower():
            return h.get("value", "")
    return ""


def _b64url_decode(data: str) -> str:
    if not data:
        return ""
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad).decode("utf-8", "replace")


def _parse_bodies(payload):
    """Return (text, html) — recurse into multipart parts."""
    mime = payload.get("mimeType", "")
    body_data = (payload.get("body") or {}).get("data", "")
    text = _b64url_decode(body_data) if mime == "text/plain" else ""
    html = _b64url_decode(body_data) if mime == "text/html" else ""
    for part in payload.get("parts") or []:
        pt, ph = _parse_bodies(part)
        if pt and not text:
            text = pt
        if ph and not html:
            html = ph
    return text, html


def _walk_attachments(payload):
    """Yield every payload node that has an attachmentId."""
    if (payload.get("body") or {}).get("attachmentId") and payload.get("filename"):
        yield payload
    for part in payload.get("parts") or []:
        yield from _walk_attachments(part)


def _fetch_attachment(service, gmail_id, attachment_id) -> bytes:
    att = service.users().messages().attachments().get(
        userId="me", messageId=gmail_id, id=attachment_id
    ).execute()
    data = att.get("data", "")
    if not data:
        return b""
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad)


async def sync_account(account: GmailAccount, max_messages: int = 100) -> dict:
    """Pull recent messages from Gmail into local Message rows."""
    import asyncio

    user = await account.user
    stats = {"new": 0, "updated": 0, "skipped": 0}

    service = await asyncio.to_thread(_gmail_service, account)

    # Labels (create local mirrors for any we don't have)
    try:
        labels_result = await asyncio.to_thread(
            service.users().labels().list(userId="me").execute
        )
        for gid_label in labels_result.get("labels", []):
            existing = await Label.get_or_none(owner=user, gmail_label_id=gid_label["id"])
            if not existing:
                color = (gid_label.get("color") or {}).get("backgroundColor") or "#6b7280"
                await Label.create(
                    owner=user,
                    name=(gid_label.get("name") or "Label")[:60],
                    color=color if color.startswith("#") else "#6b7280",
                    source="gmail",
                    gmail_label_id=gid_label["id"],
                )
    except Exception:
        log.exception("label sync failed")

    # Messages
    try:
        result = await asyncio.to_thread(
            service.users().messages().list(userId="me", maxResults=max_messages).execute
        )
    except Exception:
        log.exception("message list failed")
        return stats

    for item in result.get("messages", []):
        try:
            await _sync_one(service, user, item["id"], stats)
        except Exception:
            log.exception("sync failed for %s", item.get("id"))
            stats["skipped"] += 1

    account.last_sync_at = datetime.now(timezone.utc)
    await account.save()
    return stats


async def _sync_one(service, user, gmail_id: str, stats: dict) -> None:
    import asyncio

    existing = await Message.get_or_none(owner=user, gmail_id=gmail_id)
    if existing:
        stats["updated"] += 1
        return

    full = await asyncio.to_thread(
        service.users().messages().get(userId="me", id=gmail_id, format="full").execute
    )
    payload = full.get("payload") or {}
    headers = payload.get("headers") or []
    gmail_labels = set(full.get("labelIds") or [])

    sender = _header(headers, "From")[:190]
    recipient = _header(headers, "To")[:190]
    subject = _header(headers, "Subject")[:200]
    gmail_thread_id = full.get("threadId") or None

    text, html = _parse_bodies(payload)
    text = text[:20000]

    folder = "inbox"
    for gid, local in GMAIL_FOLDER_MAP.items():
        if gid in gmail_labels:
            folder = local
            break

    starred = "STARRED" in gmail_labels
    important = "IMPORTANT" in gmail_labels
    read = "UNREAD" not in gmail_labels

    # Thread by gmail_thread_id (unique per owner)
    thread = None
    if gmail_thread_id:
        thread = await Thread.get_or_none(owner=user, gmail_thread_id=gmail_thread_id)
    if not thread:
        thread = await Thread.create(
            owner=user,
            subject=subject or "(no subject)",
            gmail_thread_id=gmail_thread_id,
            last_message_at=datetime.now(timezone.utc),
        )

    msg = await Message.create(
        owner=user, thread=thread, folder=folder,
        sender=sender or "(unknown)", recipient=recipient,
        subject=subject, body=text, body_html=html or None,
        read=read, starred=starred, important=important,
        status="sent", source="gmail",
        gmail_id=gmail_id, gmail_thread_id=gmail_thread_id,
    )

    # Attachments
    for part in _walk_attachments(payload):
        filename = part.get("filename") or "attachment"
        content_type = part.get("mimeType") or "application/octet-stream"
        attachment_id = part["body"]["attachmentId"]
        try:
            content = await asyncio.to_thread(_fetch_attachment, service, gmail_id, attachment_id)
        except Exception:
            log.exception("attachment fetch failed")
            continue
        if not content:
            continue
        meta = await save_attachment_bytes(filename, content_type, content)
        await Attachment.create(
            owner=user, message=msg,
            filename=meta["filename"],
            content_type=meta["content_type"],
            size=meta["size"],
            storage_key=meta["storage_key"],
        )

    # User labels — copy MessageLabel links for non-system labels
    for gid_label in gmail_labels - SYSTEM_LABELS:
        local_label = await Label.get_or_none(owner=user, gmail_label_id=gid_label)
        if local_label:
            await MessageLabel.create(message=msg, label=local_label)

    stats["new"] += 1
