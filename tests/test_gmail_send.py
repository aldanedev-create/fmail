"""Send via Gmail API — mocked."""

from datetime import datetime, timezone
from unittest.mock import MagicMock

from httpx import AsyncClient

from models import GmailAccount, Message, User
from tests.helpers import csrf, orm_bound


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


def _make_gmail_send_service(new_gmail_id="sent-gm-1", thread_id="thread-1"):
    svc = MagicMock()
    svc.users().messages().send().execute.return_value = {
        "id": new_gmail_id,
        "threadId": thread_id,
    }
    return svc


async def test_send_uses_gmail_when_connected(client: AsyncClient, monkeypatch):
    """When the sender has a GmailAccount, external send uses the Gmail API."""
    headers = await _register(client, "gsend-1@t.com")
    with orm_bound():
        user = await User.get(email="gsend-1@t.com")
        await GmailAccount.create(
            user=user, email="me@gmail.com",
            access_token="tok", refresh_token="ref",
            token_expires_at=datetime.now(timezone.utc),
        )

    fake_svc = _make_gmail_send_service("sent-gm-x", "thread-x")
    monkeypatch.setattr("modules.gmail.sync._gmail_service", lambda a: fake_svc)

    r = await client.post(
        "/messages",
        json={"to": "external@outside.com", "subject": "Via Gmail", "body": "hi"},
        headers=headers,
    )
    assert r.status_code == 303

    with orm_bound():
        sent = await Message.filter(subject="Via Gmail", folder="sent").first()
    assert sent is not None
    assert sent.source == "gmail"
    assert sent.gmail_id == "sent-gm-x"
    assert sent.status == "sent"


async def test_send_via_gmail_failure_marks_failed(client: AsyncClient, monkeypatch):
    """A Gmail send exception leaves status=failed on the sent copy."""
    headers = await _register(client, "gsend-2@t.com")
    with orm_bound():
        user = await User.get(email="gsend-2@t.com")
        await GmailAccount.create(
            user=user, email="me@gmail.com",
            access_token="tok", refresh_token="ref",
            token_expires_at=datetime.now(timezone.utc),
        )

    def boom(account):
        raise RuntimeError("Gmail down")

    monkeypatch.setattr("modules.gmail.sync._gmail_service", boom)

    r = await client.post(
        "/messages",
        json={"to": "external@outside.com", "subject": "Will fail", "body": "x"},
        headers=headers,
        follow_redirects=True,
    )
    assert r.status_code in (200, 303)

    with orm_bound():
        sent = await Message.filter(subject="Will fail", folder="sent").first()
    assert sent is not None
    assert sent.status == "failed"


async def test_send_without_gmail_falls_back_to_smtp(client: AsyncClient, monkeypatch):
    """No GmailAccount → SMTP path is used (mocked via send_mail)."""
    calls = []

    async def fake_send(**kwargs):
        calls.append(kwargs)
        return None

    monkeypatch.setattr("modules.mail.routes.send_mail", fake_send)
    headers = await _register(client, "gsend-3@t.com")

    await client.post(
        "/messages",
        json={"to": "external@outside.com", "subject": "SMTP path", "body": "hi"},
        headers=headers,
    )
    assert len(calls) == 1
    assert calls[0]["to"] == "external@outside.com"
