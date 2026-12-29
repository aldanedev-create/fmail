from httpx import AsyncClient

from tests.helpers import csrf


async def test_post_without_csrf_token_is_403(client: AsyncClient):
    """A POST to a normal route with no X-XSRF-TOKEN header must be rejected."""
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": "csrf-1@t.com", "password": "password123"},
        headers=headers,
    )
    # Deliberately omit the CSRF header
    r = await client.post(
        "/messages",
        json={"to": "csrf-1@t.com", "subject": "No token", "body": "should be blocked"},
    )
    assert r.status_code == 403, f"expected 403 without CSRF, got {r.status_code}: {r.text[:200]}"


async def test_post_with_csrf_token_succeeds(client: AsyncClient):
    """Same POST with the CSRF header goes through."""
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": "csrf-2@t.com", "password": "password123"},
        headers=headers,
    )
    headers = await csrf(client)
    r = await client.post(
        "/messages",
        json={"to": "csrf-2@t.com", "subject": "With token", "body": "ok"},
        headers=headers,
    )
    assert r.status_code == 303


async def test_webhook_path_still_works_without_browser_csrf(client: AsyncClient):
    """The webhook is injected with a valid token by WebhookCsrfBypass,
    so an external provider without a browser CSRF cookie still reaches the
    handler — and hits the HMAC check instead (401 without signature)."""
    r = await client.post(
        "/webhooks/inbound",
        content=b'{"to":"x@y.com"}',
        headers={"Content-Type": "application/json"},
    )
    # Handler runs (not blocked by CSRF) and returns 401 for missing signature
    assert r.status_code == 401, f"expected handler reached (401), got {r.status_code}"
