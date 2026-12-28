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
