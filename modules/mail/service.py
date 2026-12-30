"""Mail domain logic: threads, listing, counts, attachments."""

import re
import uuid
from datetime import datetime, timedelta, timezone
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
    spam = await Message.filter(owner=user, folder="spam").count()
    important = (
        await Message.filter(owner=user, important=True)
        .exclude(folder="trash")
        .exclude(folder="spam")
        .count()
    )
    return {
        "inbox": inbox, "starred": starred, "sent": sent,
        "trash": trash, "draft": draft, "spam": spam, "important": important,
    }


async def list_messages(user: User, folder: str, search: str, page: int, per_page: int = 50, label_id: int | None = None):
    try:
        from tortoise.expressions import Q
    except ImportError:  # pragma: no cover
        from tortoise.query_utils import Q

    base = Message.filter(owner=user)
    if label_id is not None:
        # Label filter is orthogonal to folder — show messages with this label regardless of folder.
        msg_ids_with_label = list(
            await MessageLabel.filter(label_id=label_id, label__owner=user).values_list("message_id", flat=True)
        )
        if not msg_ids_with_label:
            return [], 0
        base = base.filter(id__in=msg_ids_with_label)
    else:
        if folder == "starred":
            base = base.filter(starred=True).exclude(folder="trash")
        elif folder == "all":
            base = base.exclude(folder="trash").exclude(folder="spam")
        elif folder == "important":
            base = base.filter(important=True).exclude(folder="trash").exclude(folder="spam")
        else:
            base = base.filter(folder=folder)

    if search:
        base = base.filter(
            Q(subject__icontains=search) | Q(sender__icontains=search) | Q(body__icontains=search)
        )

    total = await base.count()
    msgs = await base.order_by("-id").offset((page - 1) * per_page).limit(per_page)
    msg_ids = [m.id for m in msgs]

    all_atts = await Attachment.filter(message_id__in=msg_ids).values(
        "id", "message_id", "filename", "content_type", "size"
    ) if msg_ids else []
    atts_by_msg: dict[int, list[dict]] = {}
    for a in all_atts:
        atts_by_msg.setdefault(a["message_id"], []).append({
            "id": a["id"], "filename": a["filename"],
            "content_type": a["content_type"], "size": a["size"],
        })

    all_ml = await MessageLabel.filter(message_id__in=msg_ids).values(
        "message_id", "label_id"
    ) if msg_ids else []
    label_ids = list({ml["label_id"] for ml in all_ml})
    labels_by_id: dict[int, dict] = {}
    if label_ids:
        for lb in await Label.filter(id__in=label_ids):
            labels_by_id[lb.id] = {"id": lb.id, "name": lb.name, "color": lb.color}
    labels_by_msg: dict[int, list[dict]] = {}
    for ml in all_ml:
        lbl = labels_by_id.get(ml["label_id"])
        if lbl:
            labels_by_msg.setdefault(ml["message_id"], []).append(lbl)

    rows = []
    for m in msgs:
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
            "important": m.important,
            "folder": m.folder,
            "status": m.status,
            "created_at": m.created_at.isoformat(),
            "attachments": atts_by_msg.get(m.id, []),
            "labels": labels_by_msg.get(m.id, []),
        })
    return rows, total


async def labels_for(user: User) -> list[dict]:
    labels = await Label.filter(owner=user).order_by("name").all()
    return [{"id": l.id, "name": l.name, "color": l.color} for l in labels]


async def thread_messages(user: User, thread: Thread) -> list[dict]:
    # Team-aware: a thread may include messages from user's teams
    try:
        from models import TeamMember
        team_ids = [m.team_id for m in await TeamMember.filter(user=user).all()]
    except Exception:
        team_ids = []
    if team_ids:
        from tortoise.expressions import Q
        msgs = await Message.filter(thread=thread).filter(
            Q(owner=user) | Q(team_id__in=team_ids)
        ).order_by("id")
    else:
        msgs = await Message.filter(owner=user, thread=thread).order_by("id")
    msg_ids = [m.id for m in msgs]
    all_atts = await Attachment.filter(message_id__in=msg_ids).values(
        "id", "message_id", "filename", "content_type", "size"
    ) if msg_ids else []
    atts_by_msg: dict[int, list[dict]] = {}
    for a in all_atts:
        atts_by_msg.setdefault(a["message_id"], []).append({
            "id": a["id"], "filename": a["filename"],
            "content_type": a["content_type"], "size": a["size"],
        })
    all_ml = await MessageLabel.filter(message_id__in=msg_ids).values(
        "message_id", "label_id"
    ) if msg_ids else []
    label_ids = list({ml["label_id"] for ml in all_ml})
    labels_by_id: dict[int, dict] = {}
    if label_ids:
        for lb in await Label.filter(id__in=label_ids):
            labels_by_id[lb.id] = {"id": lb.id, "name": lb.name, "color": lb.color}
    labels_by_msg: dict[int, list[dict]] = {}
    for ml in all_ml:
        lbl = labels_by_id.get(ml["label_id"])
        if lbl:
            labels_by_msg.setdefault(ml["message_id"], []).append(lbl)

    rows = []
    for m in msgs:
        rows.append({
            "id": m.id, "sender": m.sender, "recipient": m.recipient,
            "subject": m.subject, "body": m.body, "body_html": m.body_html,
            "read": m.read, "starred": m.starred, "important": m.important,
            "folder": m.folder, "status": m.status,
            "created_at": m.created_at.isoformat(),
            "attachments": atts_by_msg.get(m.id, []),
            "labels": labels_by_msg.get(m.id, []),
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

async def cleanup_orphan_attachments(max_age_hours: int = 24) -> int:
    """Remove pending (message=None) attachments older than max_age_hours."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
    orphans = await Attachment.filter(message=None, created_at__lt=cutoff).all()
    removed = 0
    for att in orphans:
        path = attachments_dir() / att.storage_key
        if path.exists():
            path.unlink()
        await att.delete()
        removed += 1
    return removed
