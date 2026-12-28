from httpx import AsyncClient

from models import Message, User
from tests.helpers import csrf, orm_bound


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


async def test_search_by_subject_and_sender_and_body(client: AsyncClient):
    await _register(client, "s1@t.com")
    with orm_bound():
        user = await User.get(email="s1@t.com")
        await Message.create(owner=user, folder="inbox", sender="alpha@x.com", recipient="s1@t.com",
                             subject="Invoice 42", body="Please pay")
        await Message.create(owner=user, folder="inbox", sender="beta@x.com", recipient="s1@t.com",
                             subject="Meeting notes", body="Quarterly")
        await Message.create(owner=user, folder="inbox", sender="gamma@x.com", recipient="s1@t.com",
                             subject="Spam", body="Unsubscribe quarterly")

    r = await client.get("/?q=invoice")
    assert r.status_code == 200
    assert "Invoice 42" in r.text
    assert "Meeting notes" not in r.text

    r = await client.get("/?q=beta")
    assert "Meeting notes" in r.text
    assert "Invoice 42" not in r.text

    r = await client.get("/?q=quarterly")
    assert "Meeting notes" in r.text
    assert "Spam" in r.text


async def test_pagination(client: AsyncClient):
    await _register(client, "p1@t.com")
    with orm_bound():
        user = await User.get(email="p1@t.com")
        for i in range(60):
            await Message.create(owner=user, folder="inbox", sender="x@x.com",
                                 recipient="p1@t.com", subject=f"Msg {i}", body="b")

    r = await client.get("/?page=1")
    assert r.status_code == 200
    r = await client.get("/?page=2")
    assert r.status_code == 200
