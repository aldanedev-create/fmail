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


async def test_settings_get_defaults(client: AsyncClient):
    await _register(client, "set-1@t.com")
    r = await client.get("/settings")
    assert r.status_code == 200
    props = page_props(r)
    us = props.get("user_settings", {})
    assert us.get("signature_enabled") is False
    assert us.get("signature_html") == ""


async def test_settings_save_and_load(client: AsyncClient):
    headers = await _register(client, "set-2@t.com")
    r = await client.post(
        "/settings",
        json={"signature_html": "<p>Regards, Alice</p>", "signature_enabled": True},
        headers=headers,
    )
    assert r.status_code == 303

    r = await client.get("/settings")
    us = page_props(r).get("user_settings", {})
    assert us["signature_enabled"] is True
    assert "Regards, Alice" in us["signature_html"]


async def test_settings_strips_script_tags(client: AsyncClient):
    """nh3 should strip <script> from the signature before storage."""
    headers = await _register(client, "set-3@t.com")
    r = await client.post(
        "/settings",
        json={
            "signature_html": '<p>Safe</p><script>alert(1)</script>',
            "signature_enabled": True,
        },
        headers=headers,
    )
    assert r.status_code == 303

    r = await client.get("/settings")
    us = page_props(r).get("user_settings", {})
    assert "Safe" in us["signature_html"]
    assert "<script>" not in us["signature_html"]
    assert "alert" not in us["signature_html"]


async def test_compose_applies_signature_when_enabled(client: AsyncClient):
    headers = await _register(client, "set-4@t.com")
    await client.post(
        "/settings",
        json={"signature_html": "<p>--Alice</p>", "signature_enabled": True},
        headers=headers,
    )
    r = await client.get("/compose")
    assert r.status_code == 200
    prefill = page_props(r).get("prefill", {})
    assert "--Alice" in prefill.get("body_html", "")


async def test_compose_skips_signature_when_disabled(client: AsyncClient):
    headers = await _register(client, "set-5@t.com")
    await client.post(
        "/settings",
        json={"signature_html": "<p>--Alice</p>", "signature_enabled": False},
        headers=headers,
    )
    r = await client.get("/compose")
    prefill = page_props(r).get("prefill", {})
    assert "--Alice" not in prefill.get("body_html", "")


async def test_compose_reply_puts_signature_above_quote(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "set-6a@t.com")
    await _register(second_client, "set-6b@t.com")

    # A sends a message to B
    await client.post(
        "/messages",
        json={"to": "set-6b@t.com", "subject": "Hello", "body": "Original body"},
        headers=headers_a,
    )

    with orm_bound():
        from models import Message, User
        b = await User.get(email="set-6b@t.com")
        msg = await Message.filter(owner=b, folder="inbox").first()
        msg_id = msg.id

    # B sets a signature and opens reply
    headers_b = await csrf(second_client)
    await second_client.post(
        "/settings",
        json={"signature_html": "<p>--Bob</p>", "signature_enabled": True},
        headers=headers_b,
    )
    r = await second_client.get(f"/compose?reply={msg_id}")
    prefill = page_props(r).get("prefill", {})
    body = prefill.get("body_html", "")
    assert "--Bob" in body
    assert "<blockquote>" in body
    # Signature before the quote
    assert body.index("--Bob") < body.index("<blockquote>")


async def test_compose_draft_skips_signature(client: AsyncClient):
    """Resuming a saved draft must not re-append the signature."""
    headers = await _register(client, "set-7@t.com")
    await client.post(
        "/settings",
        json={"signature_html": "<p>--Sig</p>", "signature_enabled": True},
        headers=headers,
    )
    # Save a draft
    await client.post(
        "/drafts",
        json={"to": "x@x.com", "subject": "Draft", "body": "my draft body"},
        headers=headers,
    )
    with orm_bound():
        from models import Message, User
        u = await User.get(email="set-7@t.com")
        draft = await Message.filter(owner=u, folder="draft").first()
        draft_id = draft.id

    r = await client.get(f"/compose?draft={draft_id}")
    body = page_props(r).get("prefill", {}).get("body_html", "")
    # Draft mode: body is the draft itself, no signature appended
    assert "my draft body" in body
    assert "--Sig" not in body

async def test_settings_page_includes_gmail_props(client: AsyncClient):
    """The settings page should return gmail_accounts and gmail_configured."""
    await _register(client, "set-gmail-1@t.com")
    r = await client.get("/settings")
    assert r.status_code == 200
    props = page_props(r)
    assert "gmail_accounts" in props
    assert "gmail_configured" in props
    assert isinstance(props["gmail_accounts"], list)


async def test_settings_page_lists_connected_account(client: AsyncClient):
    """A connected GmailAccount is returned in the gmail_accounts prop."""
    from datetime import datetime, timezone
    await _register(client, "set-gmail-2@t.com")
    with orm_bound():
        from models import GmailAccount, User
        user = await User.get(email="set-gmail-2@t.com")
        await GmailAccount.create(
            user=user, email="connected@gmail.com",
            access_token="x", refresh_token="y",
            token_expires_at=datetime.now(timezone.utc),
        )
    r = await client.get("/settings")
    props = page_props(r)
    assert len(props["gmail_accounts"]) == 1
    assert props["gmail_accounts"][0]["email"] == "connected@gmail.com"
