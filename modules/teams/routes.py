from flaxon import Request
from flaxon.exceptions import HTTPException

from core.app_setup import get_app, get_inertia
from core.auth import current_user
from core.ws_auth import make_ws_token
from models import Team, TeamMember, User
from modules.mail.service import labels_for, unread_counts
from modules.teams.service import (
    is_member, is_owner, list_team_messages, teams_for, unique_slug,
)

from .module import teams


def _int_param(value, default=1):
    try:
        n = int(value)
        return n if n >= 1 else default
    except (TypeError, ValueError):
        return default


@teams.post("/teams")
async def create_team(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    data = await request.json()
    name = (data.get("name") or "").strip()[:80]
    if not name:
        return inertia.redirect(request, "/settings", errors={"team_name": "Team name required"})
    slug = await unique_slug(name)
    team = await Team.create(owner=user, name=name, slug=slug)
    await TeamMember.create(team=team, user=user, role="owner")
    return inertia.redirect(request, "/settings", flash={"success": f"Team '{name}' created"})


@teams.post("/teams/<slug>/members")
async def add_member(request: Request, slug: str):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    team = await Team.get_or_none(slug=slug)
    if not team:
        raise HTTPException(404, "Team not found")
    if not await is_owner(user, team):
        raise HTTPException(403, "Only the team owner can add members")
    data = await request.json()
    email = (data.get("email") or "").strip().lower()[:190]
    invitee = await User.get_or_none(email=email)
    if not invitee:
        return inertia.redirect(request, "/settings", errors={"team_member": "No user with that email"})
    existing = await TeamMember.get_or_none(team=team, user=invitee)
    if existing:
        return inertia.redirect(request, "/settings", flash={"success": "Already a member"})
    await TeamMember.create(team=team, user=invitee, role="member")
    return inertia.redirect(request, "/settings", flash={"success": f"Added {email}"})


@teams.post("/teams/<slug>/members/<int:user_id>/remove")
async def remove_member(request: Request, slug: str, user_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    team = await Team.get_or_none(slug=slug)
    if not team:
        raise HTTPException(404, "Team not found")
    if not await is_owner(user, team):
        raise HTTPException(403, "Only the team owner can remove members")
    member = await TeamMember.get_or_none(team=team, user_id=user_id)
    if not member:
        raise HTTPException(404, "Member not found")
    if member.user_id == team.owner_id:
        return inertia.redirect(request, "/settings", errors={"team_member": "Cannot remove the owner"})
    await member.delete()
    return inertia.redirect(request, "/settings", flash={"success": "Member removed"})


@teams.post("/teams/<slug>/leave")
async def leave_team(request: Request, slug: str):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    team = await Team.get_or_none(slug=slug)
    if not team:
        raise HTTPException(404, "Team not found")
    if team.owner_id == user.id:
        return inertia.redirect(request, "/settings", errors={"team_member": "Owner cannot leave"})
    member = await TeamMember.get_or_none(team=team, user=user)
    if member:
        await member.delete()
    return inertia.redirect(request, "/settings", flash={"success": "Left team"})


@teams.post("/messages/<int:message_id>/assign/<slug>")
async def assign_message(request: Request, message_id: int, slug: str):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    from models import Message
    message = await Message.get_or_none(id=message_id, owner=user)
    if not message:
        raise HTTPException(404, "Message not found")
    team = await Team.get_or_none(slug=slug)
    if not team:
        raise HTTPException(404, "Team not found")
    if not await is_member(user, team):
        raise HTTPException(403, "You are not a member of that team")
    message.team = team
    await message.save()
    return inertia.redirect(request, f"/?team={team.slug}", flash={"success": f"Assigned to {team.name}"})


@teams.post("/messages/<int:message_id>/unassign")
async def unassign_message(request: Request, message_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")
    from models import Message
    message = await Message.get_or_none(id=message_id, owner=user)
    if not message:
        raise HTTPException(404, "Message not found")
    message.team = None
    await message.save()
    return inertia.redirect(request, "/", flash={"success": "Unassigned"})
