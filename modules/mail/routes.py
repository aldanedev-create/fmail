import logging
import logging
from datetime import datetime, timezone
from pathlib import Path

from flaxon import Request
from flaxon.db import in_transaction
from flaxon.exceptions import HTTPException

from core.app_setup import get_app, get_inertia
from core.auth import current_user
from core.demo import is_demo_email
from core.mailer import send_mail
from core.validation import clean
from core.ws_auth import make_ws_token
from models import Attachment, Label, Message, MessageLabel, Thread, User, UserSettings
from modules.realtime.service import broadcast_new_mail

from .module import mail
log = logging.getLogger("fmail.mail")

log = logging.getLogger("fmail.mail")

from .service import (
    thread_messages as _thread_messages_raw,
    MAX_ATTACHMENT_SIZE,
    cleanup_orphan_attachments,
    cleanup_orphan_attachments,
    attachments_dir,
    delete_message_and_files,
    find_or_create_thread,
    labels_for,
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


async def _teams_prop(user) -> list[dict]:
    from modules.teams.service import teams_for
    return await teams_for(user)


def _body_as_html(data: dict) -> str:
    """Return the HTML body for prefill; wrap plain-text body when body_html is missing."""
    html = data.get("body_html")
    if html:
        return html
    text = (data.get("body") or "").strip()
    if not text:
        return "<p></p>"
    # minimal escape so a re-render doesn't interpret typed markup as HTML
    escaped = (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    )
    return "<p>" + escaped.replace("\n", "<br>") + "</p>"


async def _signature_html_for(user) -> str:
    """Return the user's signature HTML if enabled and non-empty."""
    settings_row = await UserSettings.get_or_none(user=user)
    if settings_row and settings_row.signature_enabled and settings_row.signature_html:
        return settings_row.signature_html
    return ""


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


async def _readable_message(user, message_id: int):
    from modules.teams.service import can_access_message
    message = await Message.get_or_none(id=message_id)
    return message if message and await can_access_message(user, message) else None


def _quote(text: str) -> str:
    return f"<blockquote>{_body_as_html({'body': text})}</blockquote>"


@mail.get("/")
async def mailbox(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    # Team inbox mode — ?team=<slug>
    team_slug = request.query.get("team", "")
    if team_slug:
        from modules.teams.service import is_member, list_team_messages, teams_for
        from models import Team
        team = await Team.get_or_none(slug=team_slug)
        if team and await is_member(user, team):
            search = request.query.get("q", "") or ""
            page = _int_param(request.query.get("page"), 1)
            rows, total = await list_team_messages(team, search, page)
            counts = await unread_counts(user)
            labels = await labels_for(user)
            return await inertia.render(
                "Mailbox",
                {
                    "me": user.email,
                    "folder": "team",
                    "team": {"slug": team.slug, "name": team.name},
                    "messages": rows, "page": page, "total": total,
                    "per_page": 50, "search": search,
                    "counts": counts, "labels": labels,
                    "ws_token": make_ws_token(user.id),
                    "active_label_id": None,
                    "teams": await teams_for(user),
                },
                request,
            )
        return inertia.redirect(request, "/")

    folder = request.query.get("folder", "inbox")
    if folder not in {"inbox", "sent", "starred", "trash", "draft", "spam", "all", "important"}:
        folder = "inbox"
    search = request.query.get("q", "") or ""
    page = _int_param(request.query.get("page"), 1)
    label_raw = request.query.get("label", "")
    label_id = int(label_raw) if label_raw.isdigit() else None
    rows, total = await list_messages(user, folder, search, page, label_id=label_id)
    counts = await unread_counts(user)
    labels = await labels_for(user)
    return await inertia.render(
        "Mailbox",
        {
            "me": user.email, "folder": folder, "messages": rows,
            "page": page, "total": total, "per_page": 50, "search": search,
            "counts": counts, "labels": labels, "ws_token": make_ws_token(user.id),
            "active_label_id": label_id,
            "teams": await _teams_prop(user),
        },
        request,
    )


@mail.get("/threads/<int:thread_id>")
async def thread_page(request: Request, thread_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    from models import Team, TeamMember
    from modules.teams.service import can_access_thread, teams_for

    thread = await Thread.get_or_none(id=thread_id, owner=user)
    if not thread or not await can_access_thread(user, thread):
        thread = await Thread.get_or_none(id=thread_id)
        if not thread or not await can_access_thread(user, thread):
            raise HTTPException(404, "Thread not found")

    # Mark readable messages as read
    await Message.filter(thread=thread, owner=user, read=False).update(read=True)

    rows = await thread_messages(user, thread)
    counts = await unread_counts(user)
    labels = await labels_for(user)

    # Detect team context for Reply/Forward URLs
    team_context = None
    first_msg = await Message.filter(thread=thread).first()
    if first_msg and first_msg.team_id:
        t = await Team.get_or_none(id=first_msg.team_id)
        if t:
            team_context = {"slug": t.slug, "name": t.name}

    return await inertia.render(
        "Thread",
        {
            "me": user.email,
            "thread": {"id": thread.id, "subject": thread.subject},
            "messages": rows, "counts": counts, "labels": labels,
            "folder": "thread",
            "team_context": team_context,
            "teams": await teams_for(user),
        },
        request,
    )


@mail.get("/compose")
async def compose_page(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    team_slug = request.query.get("team", "")
    reply_id = request.query.get("reply", "")
    forward_id = request.query.get("forward", "")
    draft_id = request.query.get("draft", "")
    mode = "new"
    prefill = {"to": "", "subject": "", "body_html": "<p></p>", "draft_id": None, "team_slug": None}

    # Check session prefill first (populated when a send fails) so the user's text
    # isn't lost on a validation error.
    from_session = request.session.pop("compose_prefill", None)
    if from_session:
        mode = "draft" if from_session.get("draft_id") else "new"
        prefill = {
            "to": from_session.get("to", ""),
            "subject": from_session.get("subject", ""),
            "body_html": from_session.get("body_html") or "<p></p>",
            "draft_id": from_session.get("draft_id"),
        }
    elif draft_id.isdigit():
        msg = await Message.get_or_none(id=int(draft_id), owner=user, folder="draft")
        if msg:
            mode = "draft"
            prefill = {
                "to": msg.recipient, "subject": msg.subject,
                "body_html": msg.body_html or f"<p>{msg.body}</p>",
                "draft_id": msg.id,
            }
    elif reply_id.isdigit():
        msg = await _readable_message(user, int(reply_id))
        if msg:
            mode = "reply"
            subj = msg.subject if msg.subject.lower().startswith("re:") else f"Re: {msg.subject}"
            prefill = {
                "to": msg.sender, "subject": subj,
                "body_html": _quote(msg.body), "draft_id": None,
            }
    elif forward_id.isdigit():
        msg = await _readable_message(user, int(forward_id))
        if msg:
            mode = "forward"
            subj = msg.subject if msg.subject.lower().startswith("fwd:") else f"Fwd: {msg.subject}"
            prefill = {
                "to": "", "subject": subj,
                "body_html": _quote(msg.body), "draft_id": None,
            }

    # Team context — attach to prefill so send can set team on the sent copy
    if team_slug:
        from models import Team
        from modules.teams.service import is_member
        t = await Team.get_or_none(slug=team_slug)
        if t and await is_member(user, t):
            prefill["team_slug"] = t.slug

    # Apply the user's signature on fresh / reply / forward composes — never
    # on resumed drafts or error-redirect prefills (the body already contains it).
    if not from_session and mode != "draft":
        sig = await _signature_html_for(user)
        if sig:
            if mode == "new":
                prefill["body_html"] = f"<p></p>{sig}"
            else:  # reply / forward — signature goes above the quoted text
                prefill["body_html"] = f"<p></p>{sig}{prefill['body_html']}"

    counts = await unread_counts(user)
    labels = await labels_for(user)
    return await inertia.render(
        "Compose",
        {
            "me": user.email, "mode": mode, "prefill": prefill,
            "counts": counts, "labels": labels, "folder": "compose",
            "teams": await _teams_prop(user),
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

    to_email = clean(data, "to", 190).lower()
    if not to_email or "@" not in to_email:
        return _compose_prefill_redirect(request, inertia, data,
                                          errors={"to": "Enter a valid email address"})

    to = await User.get_or_none(email=to_email)
    if to is None and is_demo_email(user.email):
        return _compose_prefill_redirect(
            request, inertia, data,
            errors={"to": "The demo can only email support@fmail.local"},
        )

    subject = clean(data, "subject", 200)
    body_text = clean(data, "body", 20000)
    body_html = data.get("body_html")
    draft_id = data.get("draft_id")
    attachment_ids_raw = data.get("attachment_ids") or []
    team_slug = data.get("team_slug")

    team_obj = None
    if team_slug:
        from models import Team
        from modules.teams.service import is_member
        t = await Team.get_or_none(slug=team_slug)
        if t and await is_member(user, t):
            team_obj = t

    draft = None
    if draft_id:
        draft = await Message.get_or_none(id=int(draft_id), owner=user, folder="draft")
        if not draft:
            return _compose_prefill_redirect(request, inertia, data,
                                              errors={"to": "Draft not found"}, drop_draft_id=True)

    pending = []
    for raw in attachment_ids_raw:
        try:
            aid = int(raw)
        except (TypeError, ValueError):
            return _compose_prefill_redirect(request, inertia, data,
                                              errors={"attachments": "Invalid attachment reference"})
        att = await Attachment.get_or_none(id=aid, owner=user, message=None)
        if not att:
            return _compose_prefill_redirect(request, inertia, data,
                                              errors={"attachments": "Attachment not found or already used"})
        pending.append(att)

    now = datetime.now(timezone.utc)
    content = {
        "sender": user.email,
        "recipient": to_email,
        "subject": subject,
        "body": body_text,
        "body_html": body_html,
    }
    initial_status = "sent" if to else "pending"
    inbox_msg = None
    sent_msg = None

    async with in_transaction():
        if draft:
            await draft.delete()
        thread_from = await find_or_create_thread(user, subject, now)
        sent_msg = await Message.create(
            owner=user, thread=thread_from, folder="sent", read=True,
            status=initial_status, team=team_obj, **content,
        )
        if to:
            thread_to = await find_or_create_thread(to, subject, now)
            inbox_msg = await Message.create(
                owner=to, thread=thread_to, folder="inbox",
                status="sent", team=team_obj, **content,
            )
        for att in pending:
            if inbox_msg:
                att.message = inbox_msg
                att.owner = to
                await att.save()
            await Attachment.create(
                owner=user,
                message=sent_msg,
                filename=att.filename,
                content_type=att.content_type,
                size=att.size,
                storage_key=att.storage_key,
            )

    smtp_ok = True
    gmail_result = None
    if not to:
        smtp_attachments = []
        for att in pending:
            path = attachments_dir() / att.storage_key
            if path.exists():
                smtp_attachments.append({
                    "filename": att.filename,
                    "content_bytes": path.read_bytes(),
                    "content_type": att.content_type,
                })
        try:
            gmail_result = await send_mail(
                user=user,
                to=to_email, subject=subject, body_text=body_text,
                body_html=body_html, attachments=smtp_attachments,
            )
        except Exception:
            log.exception("send failed")
            smtp_ok = False

    if sent_msg:
        if smtp_ok and sent_msg.status == "pending":
            sent_msg.status = "sent"
        elif (not smtp_ok) and (not to):
            sent_msg.status = "failed"
        if gmail_result and gmail_result.get("gmail_id"):
            sent_msg.source = "gmail"
            sent_msg.gmail_id = gmail_result["gmail_id"]
            sent_msg.gmail_thread_id = gmail_result.get("gmail_thread_id")
        await sent_msg.save()

    if to:
        await broadcast_new_mail(to.id)

    try:
        await cleanup_orphan_attachments()
    except Exception:
        log.exception("Orphan cleanup failed")

    if (not smtp_ok) and (not to):
        return inertia.redirect(request, "/", flash={"error": "Message saved but send failed"})
    return inertia.redirect(request, "/", flash={"success": "Message sent"})


def _compose_prefill_redirect(request, inertia, data, errors, drop_draft_id=False):
    request.session["compose_prefill"] = {
        "to": clean(data, "to", 190).lower(),
        "subject": clean(data, "subject", 200),
        "body_html": _body_as_html(data),
        "draft_id": None if drop_draft_id else data.get("draft_id"),
    }
    return inertia.redirect(request, "/compose", errors=errors)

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

    att = await Attachment.create(
        owner=user,
        message=None,
        filename=meta["filename"],
        content_type=meta["content_type"],
        size=meta["size"],
        storage_key=meta["storage_key"],
    )
    # Return only public metadata — storage_key stays server-side
    return {
        "id": att.id,
        "filename": att.filename,
        "content_type": att.content_type,
        "size": att.size,
    }


@mail.get("/attachments/<int:attachment_id>")
async def download_attachment(request: Request, attachment_id: int):
    user = await current_user(request)
    if not user:
        raise HTTPException(401, "Not authenticated")
    att = await Attachment.get_or_none(id=attachment_id)
    if not att or not att.message_id:
        raise HTTPException(404, "Attachment not found")
    msg = await Message.get_or_none(id=att.message_id)
    from modules.teams.service import can_access_message
    if not msg or not await can_access_message(user, msg):
        raise HTTPException(404, "Attachment not found")
    path = attachments_dir() / att.storage_key
    if not path.exists():
        raise HTTPException(404, "File missing")

    # Strip characters that could break or inject into Content-Disposition
    safe_name = (
        att.filename.replace("\\", "").replace('"', "")
        .replace("\r", "").replace("\n", "")
    )
    from flaxon.http import Response as FlaxonResponse
    headers = {"Content-Disposition": f'attachment; filename="{safe_name}"'}
    return FlaxonResponse(
        content=path.read_bytes(), media_type=att.content_type, headers=headers,
    )


@mail.post("/messages/<int:message_id>/<action>")
async def update(request: Request, message_id: int, action: str):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    from modules.teams.service import can_access_message
    message = await Message.get_or_none(id=message_id)
    if not message or not await can_access_message(user, message):
        raise HTTPException(404, "Message not found")

    if action == "read":
        message.read = True
    elif action == "star":
        message.starred = not message.starred
    elif action == "important":
        message.important = not message.important
    elif action in ("trash", "spam"):
        if message.folder != action:
            message.previous_folder = message.folder
        message.folder = action
    elif action in ("restore", "notspam"):
        if message.folder == ("trash" if action == "restore" else "spam"):
            message.folder = message.previous_folder or "inbox"
            message.previous_folder = None
    elif action == "delete":
        if message.owner_id != user.id:
            raise HTTPException(403, "Only the mailbox owner can delete this permanently")
        await delete_message_and_files(message)
    else:
        raise HTTPException(404, "Unknown action")

    if action != "delete":
        await message.save()

    # Moving a message out of an open thread returns to the inbox.
    referer = request.headers.get("referer") or ""
    if "/threads/" in referer and action in ("trash", "spam", "delete"):
        return inertia.redirect(request, "/")
    return inertia.back(request)


@mail.get("/labels")
async def labels_page(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    counts = await unread_counts(user)
    labels = await labels_for(user)
    # Include message counts per label
    from models import MessageLabel
    for l in labels:
        l["message_count"] = await MessageLabel.filter(label_id=l["id"]).count()
    return await inertia.render(
        "Labels",
        {
            "me": user.email,
            "folder": "labels",
            "counts": counts,
            "labels": labels,
            "ws_token": make_ws_token(user.id),
            "teams": await _teams_prop(user),
        },
        request,
    )


@mail.post("/labels")
async def create_label(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    data = await request.json()
    name = clean(data, "name", 60)
    if not name:
        return inertia.back(request, errors={"name": "Label name required"})
    color = clean(data, "color", 7) or "#6b7280"
    await Label.create(owner=user, name=name, color=color)
    return inertia.back(request, flash={"success": "Label created"})


@mail.post("/labels/<int:label_id>")
async def update_label(request: Request, label_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    label = await Label.get_or_none(id=label_id, owner=user)
    if not label:
        raise HTTPException(404, "Label not found")
    data = await request.json()
    name = clean(data, "name", 60)
    if not name:
        return inertia.redirect(request, "/labels", errors={"name": "Label name required"})
    label.name = name
    label.color = clean(data, "color", 7) or label.color
    await label.save()
    return inertia.redirect(request, "/labels", flash={"success": "Label updated"})


@mail.post("/labels/<int:label_id>/delete")
async def delete_label(request: Request, label_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    label = await Label.get_or_none(id=label_id, owner=user)
    if not label:
        raise HTTPException(404, "Label not found")
    # Cascade — remove all message-label links first
    await MessageLabel.filter(label=label).delete()
    await label.delete()
    return inertia.redirect(request, "/labels", flash={"success": "Label deleted"})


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
    return inertia.back(request)
