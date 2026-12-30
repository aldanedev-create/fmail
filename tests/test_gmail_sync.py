"""Gmail sync tests — `_gmail_service` is mocked."""

import base64
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from httpx import AsyncClient

from models import GmailAccount, Label, Message, Thread, User
from tests.helpers import csrf, orm_bound, page_props


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


def _b64(body: str) -> str:
    return base64.urlsafe_b64encode(body.encode()).decode().rstrip("=")


def _make_service(message_data: dict, labels_data: list | None = None):
    """Build a MagicMock that mimics the Gmail API chain."""
    svc = MagicMock()
    svc.users().messages().list().execute.return_value = {
        "messages": [{"id": m["id"]} for m in message_data.values()],
    }

    def get_side_effect(userId=None, id=None, format=None):
        mock = MagicMock()
        mock.execute.return_value = message_data[id]
        return mock

    svc.users().messages().get.side_effect = get_side_effect
    svc.users().labels().list().execute.return_value = {
        "labels": labels_data or [],
    }
    return svc


def _make_message_data(gmail_id, subject, body="body", labels=None,
                       sender="sender@gmail.com", recipient="me@gmail.com"):
    return {
        "id": gmail_id,
        "threadId": f"thread-{gmail_id}",
        "labelIds": labels or ["INBOX", "UNREAD"],
        "payload": {
            "mimeType": "text/plain",
            "headers": [
                {"name": "From", "value": sender},
                {"name": "To", "value": recipient},
                {"name": "Subject", "value": subject},
            ],
            "body": {"data": _b64(body)},
        },
    }


async def _make_account(client: AsyncClient, email: str) -> int:
    headers = await _register(client, email)
    with orm_bound():
        user = await User.get(email=email)
        acc = await GmailAccount.create(
            user=user, email="me@gmail.com",
            access_token="tok", refresh_token="ref",
            token_expires_at=datetime.now(timezone.utc),
        )
        return acc.id


async def test_sync_creates_messages(client: AsyncClient, monkeypatch):
    acc_id = await _make_account(client, "sync-1@t.com")

    msg_data = {
        "gm-1": _make_message_data("gm-1", "Hello from Gmail", "Body text"),
        "gm-2": _make_message_data("gm-2", "Second message", "More body"),
    }
    fake_svc = _make_service(msg_data)

    monkeypatch.setattr("modules.gmail.sync._gmail_service", lambda a: fake_svc)

    with orm_bound():
        from models import GmailAccount
        acc = await GmailAccount.get(id=acc_id)
        from modules.gmail.sync import sync_account
        stats = await sync_account(acc)

    assert stats["new"] == 2
    with orm_bound():
        msgs = await Message.filter(source="gmail", gmail_id__in=["gm-1", "gm-2"]).all()
    assert len(msgs) == 2
    assert any(m.subject == "Hello from Gmail" for m in msgs)
    assert any(m.subject == "Second message" for m in msgs)


async def test_sync_dedupes_by_gmail_id(client: AsyncClient, monkeypatch):
    acc_id = await _make_account(client, "sync-2@t.com")

    msg_data = {"gm-x": _make_message_data("gm-x", "Dup test", "body")}
    fake_svc = _make_service(msg_data)
    monkeypatch.setattr("modules.gmail.sync._gmail_service", lambda a: fake_svc)

    with orm_bound():
        from models import GmailAccount
        acc = await GmailAccount.get(id=acc_id)
        from modules.gmail.sync import sync_account
        stats1 = await sync_account(acc)
        stats2 = await sync_account(acc)

    assert stats1["new"] == 1
    assert stats2["new"] == 0
    with orm_bound():
        msgs = await Message.filter(source="gmail", gmail_id="gm-x").all()
    assert len(msgs) == 1


async def test_sync_maps_folders(client: AsyncClient, monkeypatch):
    acc_id = await _make_account(client, "sync-3@t.com")

    msg_data = {
        "g-inbox": _make_message_data("g-inbox", "Inbox msg", labels=["INBOX", "UNREAD"]),
        "g-sent": _make_message_data("g-sent", "Sent msg", labels=["SENT"]),
        "g-trash": _make_message_data("g-trash", "Trash msg", labels=["TRASH"]),
        "g-spam": _make_message_data("g-spam", "Spam msg", labels=["SPAM", "UNREAD"]),
    }
    fake_svc = _make_service(msg_data)
    monkeypatch.setattr("modules.gmail.sync._gmail_service", lambda a: fake_svc)

    with orm_bound():
        from models import GmailAccount
        acc = await GmailAccount.get(id=acc_id)
        from modules.gmail.sync import sync_account
        await sync_account(acc)

    with orm_bound():
        m = await Message.get(gmail_id="g-inbox")
        assert m.folder == "inbox"
        assert m.read is False
        assert m.starred is False
        m = await Message.get(gmail_id="g-sent")
        assert m.folder == "sent"
        m = await Message.get(gmail_id="g-trash")
        assert m.folder == "trash"
        m = await Message.get(gmail_id="g-spam")
        assert m.folder == "spam"


async def test_sync_marks_starred_and_important(client: AsyncClient, monkeypatch):
    acc_id = await _make_account(client, "sync-4@t.com")

    msg_data = {
        "g-star": _make_message_data(
            "g-star", "Star msg",
            labels=["INBOX", "STARRED", "IMPORTANT", "UNREAD"],
        ),
    }
    fake_svc = _make_service(msg_data)
    monkeypatch.setattr("modules.gmail.sync._gmail_service", lambda a: fake_svc)

    with orm_bound():
        from models import GmailAccount
        acc = await GmailAccount.get(id=acc_id)
        from modules.gmail.sync import sync_account
        await sync_account(acc)

    with orm_bound():
        m = await Message.get(gmail_id="g-star")
        assert m.starred is True
        assert m.important is True
        assert m.read is False


async def test_sync_creates_labels(client: AsyncClient, monkeypatch):
    acc_id = await _make_account(client, "sync-5@t.com")

    labels_data = [
        {"id": "Label_1", "name": "Work"},
        {"id": "Label_2", "name": "Personal"},
    ]
    fake_svc = _make_service({}, labels_data)
    monkeypatch.setattr("modules.gmail.sync._gmail_service", lambda a: fake_svc)

    with orm_bound():
        from models import GmailAccount
        acc = await GmailAccount.get(id=acc_id)
        from modules.gmail.sync import sync_account
        await sync_account(acc)

    with orm_bound():
        labels = await Label.filter(source="gmail").all()
    assert len(labels) == 2
    assert any(l.name == "Work" for l in labels)
    assert any(l.gmail_label_id == "Label_1" for l in labels)


async def test_sync_route_calls_sync_account(client: AsyncClient, monkeypatch):
    headers = await _register(client, "sync-route-1@t.com")
    with orm_bound():
        user = await User.get(email="sync-route-1@t.com")
        acc = await GmailAccount.create(
            user=user, email="me@gmail.com",
            access_token="tok", refresh_token="ref",
            token_expires_at=datetime.now(timezone.utc),
        )
        acc_id = acc.id

    called = []

    async def fake_sync(account):
        called.append(account.id)
        return {"new": 3, "updated": 1, "skipped": 0}

    monkeypatch.setattr("modules.gmail.sync.sync_account", fake_sync)

    r = await client.post(f"/settings/gmail/{acc_id}/sync", headers=headers)
    assert r.status_code == 303
    assert called == [acc_id]


async def test_sync_route_cross_user_404(client: AsyncClient, second_client: AsyncClient):
    await _register(client, "sync-xa@t.com")
    headers_b = await _register(second_client, "sync-xb@t.com")
    with orm_bound():
        user = await User.get(email="sync-xa@t.com")
        acc = await GmailAccount.create(
            user=user, email="me@gmail.com",
            access_token="tok", refresh_token="ref",
            token_expires_at=datetime.now(timezone.utc),
        )
        acc_id = acc.id

    r = await second_client.post(f"/settings/gmail/{acc_id}/sync", headers=headers_b)
    assert r.status_code == 404
