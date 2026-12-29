from httpx import AsyncClient

from tests.helpers import csrf, page_props


async def test_login_rate_limited_by_account(client: AsyncClient):
    """After 10 wrong attempts for the same account, the 11th is rate limited."""
    for i in range(10):
        headers = await csrf(client)
        r = await client.post(
            "/login",
            json={"email": "ratelimit@t.com", "password": "wrong"},
            headers=headers,
            follow_redirects=True,
        )
        assert page_props(r).get("errors", {}).get("email") == "Wrong email or password", f"attempt {i+1}"

    # 11th attempt — should hit the per-account limiter
    headers = await csrf(client)
    r = await client.post(
        "/login",
        json={"email": "ratelimit@t.com", "password": "wrong"},
        headers=headers,
        follow_redirects=True,
    )
    assert "Too many" in page_props(r).get("errors", {}).get("email", "")


async def test_register_rate_limited_by_ip(client: AsyncClient):
    """After 10 register attempts from the same IP, the 11th is rate limited."""
    for i in range(10):
        headers = await csrf(client)
        r = await client.post(
            "/register",
            json={"email": f"spam{i}@t.com", "password": "password123"},
            headers=headers,
            follow_redirects=True,
        )
        # Each should either succeed (redirect to inbox) or be limited
        assert r.status_code in (200, 303)

    headers = await csrf(client)
    r = await client.post(
        "/register",
        json={"email": "spam99@t.com", "password": "password123"},
        headers=headers,
        follow_redirects=True,
    )
    assert "Too many" in page_props(r).get("errors", {}).get("email", "")


async def test_webhook_disabled_when_secret_unset(client: AsyncClient, monkeypatch):
    """With no INBOUND_WEBHOOK_SECRET configured, the webhook returns 503."""
    from app import app

    monkeypatch.setattr(app.settings, "INBOUND_WEBHOOK_SECRET", "")
    body = b'{"to":"x@y.com"}'
    r = await client.post(
        "/webhooks/inbound",
        content=body,
        headers={"Content-Type": "application/json", "X-Inbound-Signature": "anything"},
    )
    assert r.status_code == 503, f"got {r.status_code}: {r.text[:300]}"
