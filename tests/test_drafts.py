from tests.helpers import csrf, orm_bound


async def _register(client, email):
    headers = await csrf(client)
    await client.post("/register", json={"email": email, "password": "password123"}, headers=headers)
    return await csrf(client)


async def test_draft_save_and_list(client):
    headers = await _register(client, "dr-1@t.com")
    r = await client.post(
        "/drafts",
        json={"to": "x@x.com", "subject": "Draft", "body": "content"},
        headers=headers,
    )
    assert r.status_code == 303

    with orm_bound():
        from models import Message, User
        u = await User.get(email="dr-1@t.com")
        drafts = await Message.filter(owner=u, folder="draft").all()
    assert len(drafts) == 1


async def test_draft_update(client):
    headers = await _register(client, "dr-2@t.com")
    await client.post(
        "/drafts",
        json={"to": "x@x.com", "subject": "Old", "body": "old"},
        headers=headers,
    )
    with orm_bound():
        from models import Message, User
        u = await User.get(email="dr-2@t.com")
        draft = await Message.filter(owner=u, folder="draft").first()
        draft_id = draft.id

    await client.post(
        "/drafts",
        json={"id": draft_id, "to": "y@y.com", "subject": "New", "body": "new"},
        headers=headers,
    )
    with orm_bound():
        draft = await Message.get(id=draft_id)
    assert draft.recipient == "y@y.com"
    assert draft.subject == "New"


async def test_send_draft_deletes_draft(client, second_client):
    await _register(second_client, "dr-3-to@t.com")
    headers = await _register(client, "dr-3-from@t.com")
    await client.post(
        "/drafts",
        json={"to": "dr-3-to@t.com", "subject": "Hi", "body": "body"},
        headers=headers,
    )
    with orm_bound():
        from models import Message, User
        u = await User.get(email="dr-3-from@t.com")
        draft = await Message.filter(owner=u, folder="draft").first()
        draft_id = draft.id

    r = await client.post(
        "/messages",
        json={"to": "dr-3-to@t.com", "subject": "Hi", "body": "body", "draft_id": draft_id},
        headers=headers,
    )
    assert r.status_code == 303

    with orm_bound():
        from models import Message
        draft = await Message.get_or_none(id=draft_id)
    assert draft is None


async def test_trash_then_restore(client):
    headers = await _register(client, "trr-1@t.com")
    with orm_bound():
        from models import Message, User
        u = await User.get(email="trr-1@t.com")
        msg = await Message.create(
            owner=u, folder="inbox", sender="x@x.com", recipient="trr-1@t.com",
            subject="Test", body="body",
        )
        msg_id = msg.id

    await client.post(f"/messages/{msg_id}/trash", headers=headers)
    with orm_bound():
        m = await Message.get(id=msg_id)
        assert m.folder == "trash"
        assert m.previous_folder == "inbox"

    await client.post(f"/messages/{msg_id}/restore", headers=headers)
    with orm_bound():
        m = await Message.get(id=msg_id)
        assert m.folder == "inbox"
        assert m.previous_folder is None


async def test_permanent_delete(client):
    headers = await _register(client, "del-1@t.com")
    with orm_bound():
        from models import Message, User
        u = await User.get(email="del-1@t.com")
        msg = await Message.create(
            owner=u, folder="trash", sender="x@x.com", recipient="del-1@t.com",
            subject="Delete", body="",
        )
        msg_id = msg.id

    await client.post(f"/messages/{msg_id}/delete", headers=headers)
    with orm_bound():
        from models import Message
        assert await Message.get_or_none(id=msg_id) is None
