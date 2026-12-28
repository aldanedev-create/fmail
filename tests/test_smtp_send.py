from tests.helpers import csrf, orm_bound


async def _register(client, email):
    headers = await csrf(client)
    await client.post("/register", json={"email": email, "password": "password123"}, headers=headers)
    return await csrf(client)


async def test_smtp_called_on_send(client, second_client, monkeypatch):
    calls = []

    async def fake_send(**kwargs):
        calls.append(kwargs)

    monkeypatch.setattr("modules.mail.routes.send_mail", fake_send)

    await _register(second_client, "smtp-to-1@t.com")
    headers = await _register(client, "smtp-from-1@t.com")

    r = await client.post(
        "/messages",
        json={"to": "smtp-to-1@t.com", "subject": "Hello", "body": "Body"},
        headers=headers,
    )
    assert r.status_code == 303
    assert len(calls) == 1
    assert calls[0]["to"] == "smtp-to-1@t.com"
    assert calls[0]["subject"] == "Hello"


async def test_smtp_failure_prevents_message_creation(client, second_client, monkeypatch):
    async def fail_send(**kwargs):
        raise RuntimeError("SMTP error")

    monkeypatch.setattr("modules.mail.routes.send_mail", fail_send)

    await _register(second_client, "smtp-to-2@t.com")
    headers = await _register(client, "smtp-from-2@t.com")

    try:
        await client.post(
            "/messages",
            json={"to": "smtp-to-2@t.com", "subject": "Hello", "body": "Body"},
            headers=headers,
        )
    except Exception:
        pass

    with orm_bound():
        from models import Message, User
        u = await User.get(email="smtp-to-2@t.com")
        msgs = await Message.filter(owner=u).all()
    assert len(msgs) == 0


async def test_smtp_failure_preserves_draft(client, second_client, monkeypatch):
    await _register(second_client, "smtp-dr-to@t.com")
    headers = await _register(client, "smtp-dr-from@t.com")
    await client.post(
        "/drafts",
        json={"to": "smtp-dr-to@t.com", "subject": "Draft Subject", "body": "Draft body"},
        headers=headers,
    )

    with orm_bound():
        from models import Message, User
        u = await User.get(email="smtp-dr-from@t.com")
        draft = await Message.filter(owner=u, folder="draft").first()
        draft_id = draft.id

    async def fail_send(**kwargs):
        raise RuntimeError("SMTP error")

    monkeypatch.setattr("modules.mail.routes.send_mail", fail_send)

    try:
        await client.post(
            "/messages",
            json={
                "to": "smtp-dr-to@t.com",
                "subject": "Draft Subject",
                "body": "Draft body",
                "draft_id": draft_id,
            },
            headers=headers,
        )
    except Exception:
        pass

    with orm_bound():
        from models import Message
        draft = await Message.get_or_none(id=draft_id, folder="draft")
    assert draft is not None
