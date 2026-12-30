"""Google OAuth 2.0 flow helpers.

Sync functions here call the Google client libs; `exchange_code_for_tokens`
runs them in a thread so it doesn't block the event loop. Tests mock
`exchange_code_for_tokens` and `fetch_user_email` directly.
"""

import asyncio
import secrets
from datetime import datetime, timezone

import httpx
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from core.app_setup import get_app

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/userinfo.email",
    "openid",
]

AUTH_URI = "https://accounts.google.com/o/oauth2/auth"
TOKEN_URI = "https://oauth2.googleapis.com/token"
USERINFO_URI = "https://www.googleapis.com/oauth2/v2/userinfo"


def _flow(redirect_uri: str) -> Flow:
    settings = get_app().settings
    return Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "auth_uri": AUTH_URI,
                "token_uri": TOKEN_URI,
                "redirect_uris": [redirect_uri],
            }
        },
        scopes=SCOPES,
        redirect_uri=redirect_uri,
    )


def build_auth_url(state: str) -> str:
    """Build the Google consent-screen URL. Returns (url, state) — state is
    supplied by the caller (must be saved in the session for CSRF)."""
    settings = get_app().settings
    flow = _flow(settings.GOOGLE_REDIRECT_URI)
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",  # force consent so we always get a refresh_token
        state=state,
    )
    return auth_url


def _exchange_sync(code: str) -> dict:
    settings = get_app().settings
    flow = _flow(settings.GOOGLE_REDIRECT_URI)
    flow.fetch_token(code=code)
    creds = flow.credentials
    return {
        "access_token": creds.token,
        "refresh_token": creds.refresh_token or "",
        "expires_at": creds.expiry or datetime.now(timezone.utc),
    }


async def exchange_code_for_tokens(code: str) -> dict:
    """Exchange the OAuth code for tokens. Returns {access_token, refresh_token, expires_at}."""
    return await asyncio.to_thread(_exchange_sync, code)


async def fetch_user_email(access_token: str) -> str:
    """Fetch the Gmail account email tied to the access token."""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            USERINFO_URI,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        r.raise_for_status()
        data = r.json()
    return data["email"]


def fresh_credentials(account) -> Credentials:
    """Build a Credentials object for an account, refreshing if expired."""
    creds = Credentials(
        token=account.access_token,
        refresh_token=account.refresh_token,
        token_uri=TOKEN_URI,
        client_id=get_app().settings.GOOGLE_CLIENT_ID,
        client_secret=get_app().settings.GOOGLE_CLIENT_SECRET,
        scopes=SCOPES,
    )
    if not creds.valid:
        creds.refresh(GoogleRequest())
    return creds


def generate_state() -> str:
    return secrets.token_urlsafe(32)
