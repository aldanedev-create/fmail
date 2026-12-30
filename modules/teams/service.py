"""Team domain logic + access helpers used across modules."""

import re
from datetime import datetime, timezone

from models import Message, Team, TeamMember, Thread, User

from tortoise.expressions import Q


def slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.lower()).strip("-")[:60]
    return s or "team"


async def unique_slug(base: str) -> str:
    slug = slugify(base)
    candidate = slug
    n = 2
    while await Team.exists(slug=candidate):
        candidate = f"{slug}-{n}"
        n += 1
    return candidate


async def teams_for(user: User) -> list[dict]:
    """All teams the user is a member of (owner or member role)."""
    memberships = await TeamMember.filter(user=user).prefetch_related("team").all()
    out = []
    for m in memberships:
        t = m.team
        out.append({"id": t.id, "slug": t.slug, "name": t.name, "role": m.role})
    out.sort(key=lambda x: x["name"].lower())
    return out


async def is_member(user: User, team: Team) -> bool:
    return await TeamMember.filter(user=user, team=team).count() > 0


async def is_owner(user: User, team: Team) -> bool:
    return team.owner_id == user.id


async def can_access_message(user: User, message: Message) -> bool:
    if message.owner_id == user.id:
        return True
    if message.team_id:
        return await TeamMember.filter(team_id=message.team_id, user_id=user.id).count() > 0
    return False


async def can_access_thread(user: User, thread: Thread) -> bool:
    if thread.owner_id == user.id:
        return True
    team_ids = [m.team_id for m in await TeamMember.filter(user=user).all()]
    if not team_ids:
        return False
    return await Message.filter(thread=thread, team_id__in=team_ids).count() > 0


async def list_team_messages(team: Team, search: str, page: int, per_page: int = 50):
    """All messages assigned to a team. Any member can see all."""
    base = Message.filter(team=team)
    if search:
        base = base.filter(
            Q(subject__icontains=search)
            | Q(sender__icontains=search)
            | Q(body__icontains=search)
        )
    total = await base.count()
    msgs = await base.order_by("-id").offset((page - 1) * per_page).limit(per_page)

    from models import Attachment, Label, MessageLabel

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
    labels_by_id = {}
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
            "id": m.id, "thread_id": m.thread_id,
            "sender": m.sender, "recipient": m.recipient,
            "subject": m.subject, "body": m.body, "body_html": m.body_html,
            "read": m.read, "starred": m.starred, "important": m.important,
            "folder": m.folder, "status": m.status,
            "created_at": m.created_at.isoformat(),
            "attachments": atts_by_msg.get(m.id, []),
            "labels": labels_by_msg.get(m.id, []),
        })
    return rows, total
