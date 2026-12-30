from flaxon import Request
from flaxon.exceptions import HTTPException

from core.app_setup import get_app, get_inertia
from core.auth import current_user
from core.demo import is_demo_email
from models import GmailAccount
from modules.gmail import oauth

from .module import gmail

STATE_KEY = "gmail_oauth_state"


@gmail.get("/auth/google")
async def connect_gmail(request: Request):
    settings = get_app().settings
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(503, "Gmail OAuth is not configured (GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET)")

    user = await current_user(request)
    if not user:
        return get_inertia().redirect(request, "/login")
    if is_demo_email(user.email):
        return get_inertia().redirect(
            request, "/settings", flash={"error": "Gmail cannot be connected to the demo account"}
        )

    state = oauth.generate_state()
    request.session[STATE_KEY] = state
    url = oauth.build_auth_url(state)

    from flaxon.http import RedirectResponse
    return RedirectResponse(url, status_code=302)


@gmail.get("/auth/google/callback")
async def gmail_callback(request: Request):
    settings = get_app().settings
    inertia = get_inertia()

    # State CSRF check
    received = request.query.get("state", "")
    saved = request.session.get(STATE_KEY, "")
    if not received or received != saved:
        raise HTTPException(400, "Invalid OAuth state")
    request.session.pop(STATE_KEY, None)

    code = request.query.get("code", "")
    if not code:
        # User denied consent or Google returned an error
        error = request.query.get("error", "consent denied")
        return inertia.redirect(request, "/settings", flash={"error": f"Gmail connect failed: {error}"})

    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    try:
        tokens = await oauth.exchange_code_for_tokens(code)
        gmail_email = await oauth.fetch_user_email(tokens["access_token"])
    except Exception as exc:  # noqa: BLE001
        return inertia.redirect(request, "/settings", flash={"error": "Gmail connect failed. Please try again."})

    await GmailAccount.update_or_create(
        defaults={
            "access_token": tokens["access_token"],
            "refresh_token": tokens["refresh_token"],
            "token_expires_at": tokens["expires_at"],
        },
        user=user,
        email=gmail_email,
    )

    return inertia.redirect(request, "/settings", flash={"success": f"Connected {gmail_email}"})


@gmail.post("/settings/gmail/<int:account_id>/disconnect")
async def disconnect_gmail(request: Request, account_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    account = await GmailAccount.get_or_none(id=account_id, user=user)
    if not account:
        raise HTTPException(404, "Gmail account not found")

    email = account.email
    await account.delete()
    return inertia.redirect(request, "/settings", flash={"success": f"Disconnected {email}"})

@gmail.post("/settings/gmail/<int:account_id>/sync")
async def sync_gmail(request: Request, account_id: int):
    inertia = get_inertia()
    user = await current_user(request)
    if not user:
        return inertia.redirect(request, "/login")

    account = await GmailAccount.get_or_none(id=account_id, user=user)
    if not account:
        raise HTTPException(404, "Gmail account not found")

    try:
        from modules.gmail.sync import sync_account
        stats = await sync_account(account)
    except Exception as exc:  # noqa: BLE001
        return inertia.redirect(request, "/settings", flash={"error": "Sync failed. Please try again."})

    return inertia.redirect(
        request, "/settings",
        flash={"success": f"Synced {account.email}: {stats['new']} new, {stats['updated']} updated"},
    )
