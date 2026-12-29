from httpx import AsyncClient

from models import Label, Message, MessageLabel, User
from tests.helpers import csrf, orm_bound


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


async def test_create_and_assign_label(client: AsyncClient):
    await _register(client, "l1@t.com")
    with orm_bound():
        user = await User.get(email="l1@t.com")
        msg = await Message.create(
            owner=user, folder="inbox", sender="x@x.com", recipient="l1@t.com",
            subject="Test", body="Body",
        )
        msg_id = msg.id

    headers = await csrf(client)
    r = await client.post("/labels", json={"name": "Important"}, headers=headers)
    assert r.status_code == 303

    with orm_bound():
        label = await Label.filter(owner=user, name="Important").first()
        label_id = label.id

    r = await client.post(
        f"/messages/{msg_id}/labels",
        json={"label_id": label_id, "op": "add"},
        headers=headers,
    )
    assert r.status_code == 303

    with orm_bound():
        links = await MessageLabel.filter(message_id=msg_id).all()
    assert len(links) == 1

    r = await client.post(
        f"/messages/{msg_id}/labels",
        json={"label_id": label_id, "op": "remove"},
        headers=headers,
    )
    assert r.status_code == 303

    with orm_bound():
        links = await MessageLabel.filter(message_id=msg_id).all()
    assert len(links) == 0


async def test_cross_user_label_is_404(client: AsyncClient, second_client: AsyncClient):
    await _register(client, "l2@t.com")
    headers_b = await _register(second_client, "l3@t.com")

    with orm_bound():
        l2 = await User.get(email="l2@t.com")
        msg = await Message.create(
            owner=l2, folder="inbox", sender="x@x.com", recipient="l2@t.com",
            subject="Test", body="Body",
        )
        msg_id = msg.id

    r = await second_client.post(
        f"/messages/{msg_id}/labels",
        json={"label_id": 999, "op": "add"},
        headers=headers_b,
    )
    assert r.status_code == 404


async def test_filter_by_label(client):
    """GET /?label=<id> shows only messages with that label."""
    headers = await _register(client, "lf-1@t.com")
    with orm_bound():
        from models import Label, Message, MessageLabel, User
        user = await User.get(email="lf-1@t.com")
        m1 = await Message.create(owner=user, folder="inbox", sender="a@x.com",
                                  recipient="lf-1@t.com", subject="Labeled message", body="b1")
        m2 = await Message.create(owner=user, folder="inbox", sender="b@x.com",
                                  recipient="lf-1@t.com", subject="Unlabeled message", body="b2")
        lbl = await Label.create(owner=user, name="Star", color="#f00")
        await MessageLabel.create(message=m1, label=lbl)
        lbl_id = lbl.id

    r = await client.get(f"/?label={lbl_id}")
    assert r.status_code == 200
    assert "Labeled message" in r.text
    assert "Unlabeled message" not in r.text


async def test_filter_by_label_empty(client):
    """A label with no messages returns an empty list."""
    headers = await _register(client, "lf-2@t.com")
    with orm_bound():
        from models import Label, User
        user = await User.get(email="lf-2@t.com")
        lbl = await Label.create(owner=user, name="Empty", color="#00f")
        lbl_id = lbl.id

    r = await client.get(f"/?label={lbl_id}")
    assert r.status_code == 200
    from tests.helpers import page_props
    props = page_props(r)
    assert props.get("messages") == [], f"expected empty messages, got {props.get('messages')}"
