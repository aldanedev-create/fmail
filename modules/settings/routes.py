import nh3
from flaxon import Request

from core.app_setup import get_app, get_inertia
from core.auth import current_user
from core.ws_auth import make_ws_token
from models import GmailAccount, Team, TeamMember, UserSettings
from modules.mail.service import labels_for, unread_counts

from .module import settings_module

ALLOWED_SIGNATURE_TAGS = {
    "p", "br", "strong", "b", "em", "i", "u", "s",
    "ul", "ol", "li", "blockquote",
    "h1", "h2", "h3", "h4", "h5", "h6",
    "a", "code", "pre", "span",
}
ALLOWED_SIGNATURE_ATTRS = {"a": {"href", "title"}}


@settings_module.get("/settings")
async def settings_page(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    counts = await unread_counts(user)
    labels = await labels_for(user)
    user_settings = await UserSettings.get_or_none(user=user)

    gmail_accounts = await GmailAccount.filter(user=user).order_by("id").all()
    gmail_payload = [
        {
            "id": a.id,
            "email": a.email,
            "last_sync_at": a.last_sync_at.isoformat() if a.last_sync_at else None,
        }
        for a in gmail_accounts
    ]

    from modules.teams.service import teams_for
    teams_list = await teams_for(user)

    team_members: dict[str, list[dict]] = {}
    for t in teams_list:
        team_obj = await Team.get_or_none(id=t["id"])
        if not team_obj:
            continue
        members = await TeamMember.filter(team=team_obj).prefetch_related("user").all()
        team_members[t["slug"]] = [
            {"id": m.user.id, "email": m.user.email, "role": m.role}
            for m in members
        ]

    return await inertia.render(
        "Settings",
        {
            "me": user.email,
            "folder": "settings",
            "counts": counts,
            "labels": labels,
            "ws_token": make_ws_token(user.id),
            "user_settings": {
                "signature_html": user_settings.signature_html if user_settings else "",
                "signature_enabled": user_settings.signature_enabled if user_settings else False,
            },
            "gmail_accounts": gmail_payload,
            "gmail_configured": bool(
                get_app().settings.GOOGLE_CLIENT_ID
                and get_app().settings.GOOGLE_CLIENT_SECRET
            ),
            "teams": teams_list,
            "team_members": team_members,
        },
        request,
    )


@settings_module.post("/settings")
async def save_settings(request: Request):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    data = await request.json()
    raw_html = str(data.get("signature_html", ""))[:20000]
    signature_html = nh3.clean(
        raw_html,
        tags=ALLOWED_SIGNATURE_TAGS,
        attributes=ALLOWED_SIGNATURE_ATTRS,
    )
    signature_enabled = bool(data.get("signature_enabled", False))

    await UserSettings.update_or_create(
        defaults={
            "signature_html": signature_html,
            "signature_enabled": signature_enabled,
        },
        user=user,
    )

    return inertia.redirect(request, "/settings", flash={"success": "Settings saved"})
