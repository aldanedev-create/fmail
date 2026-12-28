from datetime import datetime, timezone
from pathlib import Path

from flaxon import Request
from flaxon.db import in_transaction
from flaxon.exceptions import HTTPException

from core.app_setup import get_app, get_inertia
from core.auth import current_user
from core.mailer import send_mail
from core.validation import clean
from core.ws_auth import make_ws_token
from modules.realtime.service import broadcast_new_mail
from models import Attachment, Label, Message, MessageLabel, Thread, User

from .module import mail
from .service import (
    MAX_ATTACHMENT_SIZE,
    attachments_dir,
    delete_message_and_files,
    find_or_create_thread,
    labels_for,
    link_attachments,
    list_messages,
    save_attachment_bytes,
    thread_messages,
    unread_counts,
)


def _int_param(value, default=1):
    try:
        n = int(value)
        return n if n >= 1 else default
    except (TypeError, ValueError):
        return default


async def _read_upload(file_obj) -> bytes:
    if hasattr(file_obj, "read"):
        data = file_obj.read()
        if hasattr(data, "__await__"):
            data = await data
        return data
    if hasattr(file_obj, "file"):
        f = file_obj.file
        if hasattr(f, "read"):
            return f.read()
    if hasattr(file_obj, "body"):
        return file_obj.body
    raise HTTPException(400, "Cannot read uploaded file")


@mail.get("/")
async def mailbox(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    folder = request.query.get("folder", "inbox")
    if folder not in {"inbox", "sent", "starred", "trash", "draft"}:
        folder = "inbox"
    search = request.query.get("q", "") or ""
    page = _int_param(request.query.get("page"), 1)
    rows, total = await list_messages(user, folder, search, page)
    counts = await unread_counts(user)
    labels = await labels_for(user)
    return await inertia.render(
        "Mailbox",
        {
            "me": user.email, "folder": folder, "messages": rows,
            "page": page, "total": total, "per_page": 50, "search": search,
            "counts": counts, "labels": labels, "ws_token": make_ws_token(user.id),
        },
        request,
    )


@mail.get("/threads/<int:thread_id>")
async def thread_page(request: Request, thread_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    thread = await Thread.get_or_none(id=thread_id, owner=user)
    if not thread:
        raise HTTPException(404, "Thread not found")
    rows = await thread_messages(user, thread)
    counts = await unread_counts(user)
    labels = await labels_for(user)
    return await inertia.render(
        "Thread",
        {
            "me": user.email,
            "thread": {"id": thread.id, "subject": thread.subject},
            "messages": rows, "counts": counts, "labels": labels, "folder": "thread",
        },
        request,
    )


@mail.get("/compose")
async def compose_page(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    reply_id = request.query.get("reply", "")
    forward_id = request.query.get("forward", "")
    draft_id = request.query.get("draft", "")
    mode = "new"
    prefill = {"to": "", "subject": "", "body_html": "<p></p>", "draft_id": None}

    if draft_id.isdigit():
        msg = await Message.get_or_none(id=int(draft_id), owner=user, folder="draft")
        if msg:
            mode = "draft"
            prefill = {
                "to": msg.recipient, "subject": msg.subject,
                "body_html": msg.body_html or f"<p>{msg.body}</p>",
                "draft_id": msg.id,
            }
    elif reply_id.isdigit():
        msg = await Message.get_or_none(id=int(reply_id), owner=user)
        if msg:
            mode = "reply"
            subj = msg.subject if msg.subject.lower().startswith("re:") else f"Re: {msg.subject}"
            prefill = {
                "to": msg.sender, "subject": subj,
                "body_html": f"<blockquote>{msg.body}</blockquote>", "draft_id": None,
            }
    elif forward_id.isdigit():
        msg = await Message.get_or_none(id=int(forward_id), owner=user)
        if msg:
            mode = "forward"
            subj = msg.subject if msg.subject.lower().startswith("fwd:") else f"Fwd: {msg.subject}"
            prefill = {
                "to": "", "subject": subj,
                "body_html": f"<blockquote>{msg.body}</blockquote>", "draft_id": None,
            }

    counts = await unread_counts(user)
    labels = await labels_for(user)
    return await inertia.render(
        "Compose",
        {
            "me": user.email, "mode": mode, "prefill": prefill,
            "counts": counts, "labels": labels, "folder": "compose",
        },
        request,
    )


@mail.post("/messages")
async def send(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    data = await request.json()

    to = await User.get_or_none(email=clean(data, "to", 190).lower())
    if not to:
        return inertia.redirect(request, "/", errors={"to": "No user with that address"})

    subject = clean(data, "subject", 200)
    body_text = clean(data, "body", 20000)
    body_html = data.get("body_html")
    draft_id = data.get("draft_id")
    attachments_meta = data.get("attachments") or []

    draft = None
    if draft_id:
        draft = await Message.get_or_none(id=int(draft_id), owner=user, folder="draft")
        if not draft:
            return inertia.redirect(request, "/", errors={"to": "Draft not found"})

    # Read attachment bytes for SMTP. If SMTP fails, draft survives and no messages are created.
    smtp_attachments = []
    for meta in attachments_meta:
        key = meta.get("storage_key")
        if not key:
            continue
        path = attachments_dir() / key
        if path.exists():
            smtp_attachments.append({
                "filename": meta.get("filename", Path(key).name),
                "content_bytes": path.read_bytes(),
                "content_type": meta.get("content_type", "application/octet-stream"),
            })

    await send_mail(
        to=to.email, subject=subject, body_text=body_text,
        body_html=body_html, attachments=smtp_attachments,
    )

    now = datetime.now(timezone.utc)
    content = {
        "sender": user.email, "recipient": to.email,
        "subject": subject, "body": body_text, "body_html": body_html,
    }
    async with in_transaction():
        if draft:
            await draft.delete()
        thread_to = await find_or_create_thread(to, subject, now)
        thread_from = await find_or_create_thread(user, subject, now)
        inbox_msg = await Message.create(owner=to, thread=thread_to, folder="inbox", **content)
        sent_msg = await Message.create(owner=user, thread=thread_from, folder="sent", read=True, **content)
        if attachments_meta:
            await link_attachments(inbox_msg, attachments_meta)
            await link_attachments(sent_msg, attachments_meta)

    await broadcast_new_mail(to.id)
    return inertia.redirect(request, "/", flash={"success": "Message sent"})


@mail.post("/drafts")
async def save_draft(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    data = await request.json()
    draft_id = data.get("id")

    if draft_id:
        draft = await Message.get_or_none(id=int(draft_id), owner=user, folder="draft")
        if not draft:
            raise HTTPException(404, "Draft not found")
        draft.recipient = clean(data, "to", 190).lower()
        draft.subject = clean(data, "subject", 200)
        draft.body = clean(data, "body", 20000)
        draft.body_html = data.get("body_html")
        await draft.save()
    else:
        await Message.create(
            owner=user, folder="draft", sender=user.email,
            recipient=clean(data, "to", 190).lower(),
            subject=clean(data, "subject", 200),
            body=clean(data, "body", 20000),
            body_html=data.get("body_html"),
        )
    return inertia.redirect(request, "/?folder=draft", flash={"success": "Draft saved"})


@mail.post("/attachments")
async def upload_attachment(request: Request):
    user = await current_user(request)
    if not user:
        raise HTTPException(401, "Not authenticated")

    form = await request.form()
    file = None
    if hasattr(form, "get"):
        file = form.get("file")
    if file is None:
        try:
            file = form["file"]
        except Exception:
            raise HTTPException(400, "No file field")

    content = await _read_upload(file)
    if len(content) > MAX_ATTACHMENT_SIZE:
        raise HTTPException(413, "File too large (max 10 MB)")

    filename = getattr(file, "filename", None) or "unnamed"
    content_type = getattr(file, "content_type", None) or "application/octet-stream"
    meta = await save_attachment_bytes(filename, content_type, content)
    return meta  # dict → 200 JSON


@mail.get("/attachments/<int:attachment_id>")
async def download_attachment(request: Request, attachment_id: int):
    user = await current_user(request)
    if not user:
        raise HTTPException(401, "Not authenticated")
    att = await Attachment.get_or_none(id=attachment_id)
    if not att:
        raise HTTPException(404, "Attachment not found")
    msg = await Message.get_or_none(id=att.message_id)
    if not msg or msg.owner_id != user.id:
        raise HTTPException(404, "Attachment not found")
    path = attachments_dir() / att.storage_key
    if not path.exists():
        raise HTTPException(404, "File missing")

    from flaxon.http import Response as FlaxonResponse
    headers = {"Content-Disposition": f'attachment; filename="{att.filename}"'}
    return FlaxonResponse(
        content=path.read_bytes(),
        media_type=att.content_type,
        headers=headers,
    )


@mail.post("/messages/<int:message_id>/<action>")
async def update(request: Request, message_id: int, action: str):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    message = await Message.get_or_none(id=message_id, owner=user)
    if not message:
        raise HTTPException(404, "Message not found")

    folder = request.query.get("folder", "inbox")
    safe_folder = folder if folder in {"sent", "starred", "trash"} else "inbox"

    if action == "read":
        message.read = True
        await message.save()
    elif action == "star":
        message.starred = not message.starred
        await message.save()
    elif action == "trash":
        if message.folder != "trash":
            message.previous_folder = message.folder
        message.folder = "trash"
        await message.save()
        safe_folder = "inbox"
    elif action == "restore":
        if message.folder == "trash":
            message.folder = message.previous_folder or "inbox"
            message.previous_folder = None
            await message.save()
        safe_folder = "trash"
    elif action == "delete":
        await delete_message_and_files(message)
        safe_folder = "trash"
    else:
        raise HTTPException(404, "Unknown action")

    return inertia.redirect(request, f"/?folder={safe_folder}")


@mail.post("/labels")
async def create_label(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    data = await request.json()
    name = clean(data, "name", 60)
    if not name:
        return inertia.redirect(request, "/", errors={"name": "Label name required"})
    color = clean(data, "color", 7) or "#6b7280"
    await Label.create(owner=user, name=name, color=color)
    return inertia.redirect(request, "/", flash={"success": "Label created"})


@mail.post("/messages/<int:message_id>/labels")
async def toggle_label(request: Request, message_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    message = await Message.get_or_none(id=message_id, owner=user)
    if not message:
        raise HTTPException(404, "Message not found")
    data = await request.json()
    label_id = data.get("label_id")
    op = data.get("op", "add")
    label = await Label.get_or_none(id=label_id, owner=user)
    if not label:
        raise HTTPException(404, "Label not found")
    existing = await MessageLabel.get_or_none(message=message, label=label)
    if op == "remove":
        if existing:
            await existing.delete()
    else:
        if not existing:
            await MessageLabel.create(message=message, label=label)
    return inertia.redirect(request, "/")
