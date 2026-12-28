"""Mail domain logic: threads, listing, counts, attachments."""

import re
import uuid
from datetime import datetime
from pathlib import Path

from flaxon.db import in_transaction

from core.app_setup import get_app
from models import Attachment, Label, Message, MessageLabel, Thread, User

_PREFIX = re.compile(r"^\s*(?:(?:re|fw|fwd)\s*:\s*)+", re.IGNORECASE)

MAX_ATTACHMENT_SIZE = 10 * 1024 * 1024  # 10 MB


def normalize_subject(subject: str) -> str:
    return _PREFIX.sub("", subject or "").strip()


def attachments_dir() -> Path:
    return Path(get_app().settings.ATTACHMENTS_DIR)


async def find_or_create_thread(owner: User, subject: str, now: datetime) -> Thread:
    base = normalize_subject(subject)
    if base:
        existing = (
            await Thread.filter(owner=owner, subject__iexact=base)
            .order_by("-last_message_at")
            .first()
        )
        if existing:
            existing.last_message_at = now
            await existing.save()
            return existing
    return await Thread.create(owner=owner, subject=base or "(no subject)", last_message_at=now)


async def unread_counts(user: User) -> dict[str, int]:
    inbox = await Message.filter(owner=user, folder="inbox", read=False).count()
    starred = await Message.filter(owner=user, starred=True).exclude(folder="trash").count()
    sent = await Message.filter(owner=user, folder="sent").count()
    trash = await Message.filter(owner=user, folder="trash").count()
    draft = await Message.filter(owner=user, folder="draft").count()
    return {"inbox": inbox, "starred": starred, "sent": sent, "trash": trash, "draft": draft}


async def list_messages(user: User, folder: str, search: str, page: int, per_page: int = 50):
    try:
        from tortoise.expressions import Q
    except ImportError:  # pragma: no cover
        from tortoise.query_utils import Q

    base = Message.filter(owner=user)
    if folder == "starred":
        base = base.filter(starred=True).exclude(folder="trash")
    else:
        base = base.filter(folder=folder)
    if search:
        base = base.filter(
            Q(subject__icontains=search) | Q(sender__icontains=search) | Q(body__icontains=search)
        )
    total = await base.count()
    msgs = await base.order_by("-id").offset((page - 1) * per_page).limit(per_page)
    rows = []
    for m in msgs:
        atts = await Attachment.filter(message=m).values("id", "filename", "content_type", "size")
        rows.append({
            "id": m.id,
            "thread_id": m.thread_id,
            "sender": m.sender,
            "recipient": m.recipient,
            "subject": m.subject,
            "body": m.body,
            "body_html": m.body_html,
            "read": m.read,
            "starred": m.starred,
            "created_at": m.created_at.isoformat(),
            "attachments": list(atts),
        })
    return rows, total


async def labels_for(user: User) -> list[dict]:
    labels = await Label.filter(owner=user).order_by("name").all()
    return [{"id": l.id, "name": l.name, "color": l.color} for l in labels]


async def thread_messages(user: User, thread: Thread) -> list[dict]:
    msgs = await Message.filter(owner=user, thread=thread).order_by("id")
    rows = []
    for m in msgs:
        atts = await Attachment.filter(message=m).values("id", "filename", "content_type", "size")
        rows.append({
            "id": m.id, "sender": m.sender, "recipient": m.recipient,
            "subject": m.subject, "body": m.body, "body_html": m.body_html,
            "read": m.read, "starred": m.starred,
            "created_at": m.created_at.isoformat(),
            "attachments": list(atts),
        })
    return rows


def new_storage_key(filename: str) -> str:
    safe = Path(filename or "unnamed").name
    return f"{uuid.uuid4().hex}/{safe}"


async def save_attachment_bytes(filename: str, content_type: str, data: bytes) -> dict:
    """Write bytes to disk and return metadata (no DB row yet)."""
    key = new_storage_key(filename)
    path = attachments_dir() / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return {
        "storage_key": key,
        "filename": Path(filename or "unnamed").name,
        "content_type": content_type or "application/octet-stream",
        "size": len(data),
    }


async def link_attachments(message: Message, metas: list[dict]) -> list[Attachment]:
    created = []
    for m in metas:
        created.append(await Attachment.create(
            message=message,
            filename=m["filename"],
            content_type=m["content_type"],
            size=m["size"],
            storage_key=m["storage_key"],
        ))
    return created


async def delete_message_and_files(message: Message) -> None:
    """Permanently delete a message, its attachment rows, and orphan files."""
    atts = await Attachment.filter(message=message).all()
    for att in atts:
        other = await Attachment.filter(storage_key=att.storage_key).exclude(id=att.id).count()
        if other == 0:
            path = attachments_dir() / att.storage_key
            if path.exists():
                path.unlink()
        await att.delete()
    await message.delete()
