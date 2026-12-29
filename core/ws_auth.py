"""Short-lived signed tokens for WebSocket authentication.

Browsers send cookies on the WS handshake, but Flaxon's session is an HTTP-layer
construct; rather than reach into session internals we mint a 1-hour JWT and put
it in the WS query string (the docs' accepted browser pattern).
"""

from datetime import datetime, timedelta, timezone

from flaxon.security import JWT

from core.app_setup import get_app


def _jwt() -> JWT:
    return JWT(get_app().settings.SECRET_KEY)


def make_ws_token(user_id: int) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=5)
    return _jwt().encode({"user_id": user_id, "exp": exp})


def verify_ws_token(token: str) -> int | None:
    if not token:
        return None
    try:
        claims = _jwt().decode(token)
    except Exception:
        return None
    uid = claims.get("user_id")
    try:
        return int(uid) if uid is not None else None
    except (TypeError, ValueError):
        return None
