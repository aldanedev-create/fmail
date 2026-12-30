"""Session helpers shared by the accounts and mail modules."""

from __future__ import annotations

from flaxon import Request

from core import app_setup
from models import User


async def current_user(request: Request) -> User | None:
    user_id = request.session.get("user_id")
    return await User.get_or_none(id=user_id) if user_id else None


async def sign_in(request: Request, user_id: int) -> None:
    """Start an authenticated session, rotating the session id first."""
    old_id = request.session.regenerate()  # prevents session fixation
    await app_setup.get_app().sessions.delete(old_id)
    request.session["user_id"] = user_id


def client_ip(request: Request) -> str:
    """Best-effort client IP for rate limiting keys."""
    # The header is client-controlled unless a trusted proxy appends to it.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded and app_setup.get_app().settings.TRUST_PROXY:
        return forwarded.split(",")[-1].strip()
    client = getattr(request, "client", None)
    host = getattr(client, "host", None)
    if host:
        return host
    scope_client = (request.scope.get("client") or (None,))[0] if hasattr(request, "scope") else None
    return scope_client or "unknown"
