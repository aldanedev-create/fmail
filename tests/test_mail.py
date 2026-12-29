from httpx import AsyncClient

from models import Message, User
from tests.helpers import csrf, orm_bound, page_props


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


async def test_send_creates_inbox_and_sent(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "alice@t.com")
    await _register(second_client, "bob@t.com")

    r = await client.post(
        "/messages",
        json={"to": "bob@t.com", "subject": "Hi", "body": "Hello there"},
        headers=headers_a,
    )
    assert r.status_code == 303

    with orm_bound():
        a = await User.get(email="alice@t.com")
        b = await User.get(email="bob@t.com")
        sent = await Message.filter(owner=a, folder="sent", subject="Hi").all()
        inbox = await Message.filter(owner=b, folder="inbox", subject="Hi").all()

    assert len(sent) == 1
    assert len(inbox) == 1
    assert sent[0].owner_id == a.id
    assert inbox[0].owner_id == b.id


async def test_send_external_recipient_allowed(client: AsyncClient, monkeypatch):
    """External addresses are allowed — SMTP delivers them."""
    async def fake_send(**kwargs):
        pass
    monkeypatch.setattr("modules.mail.routes.send_mail", fake_send)

    headers = await _register(client, "sender-ext-35@t.com")
    r = await client.post(
        "/messages",
        json={"to": "nobody@outside.com", "subject": "Hi ext", "body": "x"},
        headers=headers,
    )
    assert r.status_code == 303


async def test_star_toggles(client: AsyncClient):
    await _register(client, "eve@t.com")
    with orm_bound():
        eve = await User.get(email="eve@t.com")
        msg = await Message.create(
            owner=eve, folder="inbox", sender="x@x.com", recipient="eve@t.com",
            subject="Test", body="Body",
        )
        msg_id = msg.id

    headers = await csrf(client)
    r = await client.post(f"/messages/{msg_id}/star", headers=headers)
    assert r.status_code == 303
    with orm_bound():
        msg = await Message.get(id=msg_id)
        assert msg.starred is True

    r = await client.post(f"/messages/{msg_id}/star", headers=headers)
    with orm_bound():
        msg = await Message.get(id=msg_id)
        assert msg.starred is False


async def test_trash_moves_to_trash(client: AsyncClient):
    await _register(client, "trashuser@t.com")
    with orm_bound():
        u = await User.get(email="trashuser@t.com")
        msg = await Message.create(
            owner=u, folder="inbox", sender="x@x.com", recipient="trashuser@t.com",
            subject="Trash me", body="",
        )
        msg_id = msg.id

    headers = await csrf(client)
    r = await client.post(f"/messages/{msg_id}/trash", headers=headers)
    assert r.status_code == 303
    with orm_bound():
        msg = await Message.get(id=msg_id)
        assert msg.folder == "trash"


async def test_cross_user_star_is_404(client: AsyncClient, second_client: AsyncClient):
    await _register(client, "frank@t.com")
    headers_b = await _register(second_client, "grace@t.com")

    with orm_bound():
        frank = await User.get(email="frank@t.com")
        msg = await Message.create(
            owner=frank, folder="inbox", sender="x@x.com", recipient="frank@t.com",
            subject="A's", body="Secret",
        )
        msg_id = msg.id

    r = await second_client.post(f"/messages/{msg_id}/star", headers=headers_b)
    assert r.status_code == 404


async def test_cross_user_trash_is_404(client: AsyncClient, second_client: AsyncClient):
    await _register(client, "heidi@t.com")
    headers_b = await _register(second_client, "ivan@t.com")

    with orm_bound():
        heidi = await User.get(email="heidi@t.com")
        msg = await Message.create(
            owner=heidi, folder="inbox", sender="x@x.com", recipient="heidi@t.com",
            subject="A's", body="Secret",
        )
        msg_id = msg.id

    r = await second_client.post(f"/messages/{msg_id}/trash", headers=headers_b)
    assert r.status_code == 404


async def test_send_error_preserves_prefill(client):
    """An invalid email redirects to /compose and preserves what the user wrote."""
    headers = await _register(client, "preserve-1@t.com")
    r = await client.post(
        "/messages",
        json={"to": "not-an-email", "subject": "Important subject", "body": "Important body"},
        headers=headers,
        follow_redirects=True,
    )
    props = page_props(r)
    assert "to" in props.get("errors", {})
    assert props.get("prefill", {}).get("subject") == "Important subject"
    assert "Important body" in props.get("prefill", {}).get("body_html", "")


async def test_send_error_preserves_draft_id(client):
    """A send failure from a draft preserves draft_id so the draft isn't lost."""
    headers = await _register(client, "preserve-2@t.com")
    await client.post(
        "/drafts",
        json={"to": "x@x.com", "subject": "My Draft", "body": "draft body"},
        headers=headers,
    )
    with orm_bound():
        from models import Message, User
        u = await User.get(email="preserve-2@t.com")
        draft = await Message.filter(owner=u, folder="draft").first()
        draft_id = draft.id

    r = await client.post(
        "/messages",
        json={"to": "not-an-email", "subject": "My Draft", "body": "draft body", "draft_id": draft_id},
        headers=headers,
        follow_redirects=True,
    )
    props = page_props(r)
    assert "to" in props.get("errors", {})
    assert props.get("prefill", {}).get("draft_id") == draft_id


async def test_attachment_error_preserves_prefill(client, second_client):
    """Cross-user attachment error also redirects to /compose with prefill preserved."""
    await _register(client, "preserve-3-a@t.com")
    headers_b = await _register(second_client, "preserve-3-b@t.com")

    # A uploads an attachment
    r = await client.post(
        "/attachments",
        files={"file": ("secret.txt", b"secret", "text/plain")},
        headers=await csrf(client),
    )
    meta = r.json()

    # B tries to send using A's attachment id
    r = await second_client.post(
        "/messages",
        json={
            "to": "preserve-3-a@t.com",
            "subject": "Steal attempt",
            "body": "my stolen text",
            "attachment_ids": [meta["id"]],
        },
        headers=headers_b,
        follow_redirects=True,
    )
    props = page_props(r)
    assert "attachments" in props.get("errors", {})
    assert props.get("prefill", {}).get("subject") == "Steal attempt"
    assert "my stolen text" in props.get("prefill", {}).get("body_html", "")
