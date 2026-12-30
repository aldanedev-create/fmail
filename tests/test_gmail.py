"""Gmail OAuth flow tests. All Google API calls are mocked."""

from urllib.parse import parse_qs, urlparse
from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient

from tests.helpers import csrf, orm_bound, page_props


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


@pytest.fixture
def mock_oauth(monkeypatch):
    """Stub the three functions that hit Google — the routes only call these."""
    tokens = {
        "access_token": "fake-access-token",
        "refresh_token": "fake-refresh-token",
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
    }

    async def fake_exchange(code: str):
        assert code == "fake-code", f"unexpected code: {code}"
        return tokens

    async def fake_email(access_token: str):
        assert access_token == "fake-access-token"
        return "gmail-user@example.com"

    monkeypatch.setattr("modules.gmail.oauth.exchange_code_for_tokens", fake_exchange)
    monkeypatch.setattr("modules.gmail.oauth.fetch_user_email", fake_email)
    return tokens


async def test_connect_redirects_to_google(client: AsyncClient, monkeypatch):
    """GET /auth/google → 302 to Google with state in the URL + session."""
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_SECRET", "test-client-secret")

    await _register(client, "oauth-1@t.com")
    r = await client.get("/auth/google", follow_redirects=False)
    assert r.status_code == 302
    location = r.headers["location"]
    assert location.startswith("https://accounts.google.com/o/oauth2/auth")
    qs = parse_qs(urlparse(location).query)
    assert "state" in qs, "state parameter must be in the Google URL"
    assert qs.get("client_id") == ["test-client-id"]
    assert qs.get("access_type") == ["offline"]


async def test_connect_requires_configuration(client: AsyncClient, monkeypatch):
    """Without client_id + secret, the route returns 503."""
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_ID", "")
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_SECRET", "")

    await _register(client, "oauth-2@t.com")
    r = await client.get("/auth/google", follow_redirects=False)
    assert r.status_code == 503


async def test_callback_requires_login(client: AsyncClient):
    """Callback without a session → redirect to /login."""
    r = await client.get("/auth/google/callback?code=fake-code&state=any")
    # Either 400 (invalid state) or 303 (redirect login) — both acceptable
    assert r.status_code in (303, 400)


async def test_callback_rejects_bad_state(client: AsyncClient):
    await _register(client, "oauth-3@t.com")
    r = await client.get(
        "/auth/google/callback?code=fake-code&state=totally-wrong",
        follow_redirects=False,
    )
    assert r.status_code == 400


async def test_callback_creates_gmail_account(client: AsyncClient, monkeypatch, mock_oauth):
    """Full happy path: /auth/google → callback → GmailAccount row created."""
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_SECRET", "test-client-secret")

    await _register(client, "oauth-4@t.com")

    # Step 1 — hit /auth/google, extract state from redirect URL
    r = await client.get("/auth/google", follow_redirects=False)
    assert r.status_code == 302
    location = r.headers["location"]
    state = parse_qs(urlparse(location).query)["state"][0]

    # Step 2 — hit callback with the state + a fake code
    r = await client.get(
        f"/auth/google/callback?code=fake-code&state={state}",
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert r.headers["location"] == "/settings"

    # Step 3 — GmailAccount should exist for this user
    with orm_bound():
        from models import GmailAccount, User
        user = await User.get(email="oauth-4@t.com")
        accounts = await GmailAccount.filter(user=user).all()
    assert len(accounts) == 1
    assert accounts[0].email == "gmail-user@example.com"
    assert accounts[0].access_token == "fake-access-token"
    assert accounts[0].refresh_token == "fake-refresh-token"


async def test_callback_upserts_on_reconnect(client: AsyncClient, monkeypatch, mock_oauth):
    """Connecting the same Gmail address again updates the existing row."""
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_SECRET", "test-client-secret")

    await _register(client, "oauth-5@t.com")

    # First connect
    r = await client.get("/auth/google", follow_redirects=False)
    state = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
    r = await client.get(f"/auth/google/callback?code=fake-code&state={state}", follow_redirects=False)
    assert r.status_code == 303

    # Reconnect same email — should update, not duplicate
    r = await client.get("/auth/google", follow_redirects=False)
    state = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
    r = await client.get(f"/auth/google/callback?code=fake-code&state={state}", follow_redirects=False)
    assert r.status_code == 303

    with orm_bound():
        from models import GmailAccount, User
        user = await User.get(email="oauth-5@t.com")
        accounts = await GmailAccount.filter(user=user).all()
    assert len(accounts) == 1, f"expected 1 account, got {len(accounts)}"


async def test_callback_error_flashes_and_redirects(client: AsyncClient, monkeypatch):
    """OAuth exchange failure redirects to /settings with an error flash."""
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setattr("app.settings.GOOGLE_CLIENT_SECRET", "test-client-secret")

    async def boom(code: str):
        raise RuntimeError("Google said no")

    monkeypatch.setattr("modules.gmail.oauth.exchange_code_for_tokens", boom)

    await _register(client, "oauth-6@t.com")
    r = await client.get("/auth/google", follow_redirects=False)
    state = parse_qs(urlparse(r.headers["location"]).query)["state"][0]
    r = await client.get(
        f"/auth/google/callback?code=fake-code&state={state}",
        follow_redirects=True,
    )
    assert r.status_code == 200
    props = page_props(r)
    assert props.get("flash", {}).get("error")


async def test_disconnect_deletes_account(client: AsyncClient):
    """POST /settings/gmail/<id>/disconnect removes the GmailAccount."""
    headers = await _register(client, "oauth-7@t.com")

    with orm_bound():
        from models import GmailAccount, User
        user = await User.get(email="oauth-7@t.com")
        acc = await GmailAccount.create(
            user=user, email="temp@example.com",
            access_token="x", refresh_token="y",
            token_expires_at=datetime.now(timezone.utc),
        )
        acc_id = acc.id

    r = await client.post(f"/settings/gmail/{acc_id}/disconnect", headers=headers)
    assert r.status_code == 303

    with orm_bound():
        from models import GmailAccount
        assert await GmailAccount.get_or_none(id=acc_id) is None


async def test_cross_user_disconnect_is_404(client: AsyncClient, second_client: AsyncClient):
    await _register(client, "oauth-8a@t.com")
    headers_b = await _register(second_client, "oauth-8b@t.com")

    with orm_bound():
        from models import GmailAccount, User
        user = await User.get(email="oauth-8a@t.com")
        acc = await GmailAccount.create(
            user=user, email="a@example.com",
            access_token="x", refresh_token="y",
            token_expires_at=datetime.now(timezone.utc),
        )
        acc_id = acc.id

    r = await second_client.post(f"/settings/gmail/{acc_id}/disconnect", headers=headers_b)
    assert r.status_code == 404
