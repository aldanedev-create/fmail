from httpx import AsyncClient

from models import Message, Thread, User
from tests.helpers import csrf, orm_bound, page_props


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


async def test_reply_joins_existing_thread(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "a@t.com")
    await _register(second_client, "b@t.com")

    await client.post(
        "/messages",
        json={"to": "b@t.com", "subject": "Hi", "body": "first"},
        headers=headers_a,
    )
    headers_b = await csrf(second_client)
    await second_client.post(
        "/messages",
        json={"to": "a@t.com", "subject": "Re: Hi", "body": "reply"},
        headers=headers_b,
    )

    with orm_bound():
        a = await User.get(email="a@t.com")
        a_threads = await Thread.filter(owner=a).all()
        a_msgs = await Message.filter(owner=a, subject__icontains="hi").all()
    assert len(a_threads) == 1
    assert len(a_msgs) == 2
    thread_ids = {m.thread_id for m in a_msgs}
    assert len(thread_ids) == 1


async def test_new_subject_creates_new_thread(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "c@t.com")
    await _register(second_client, "d@t.com")

    await client.post("/messages", json={"to": "d@t.com", "subject": "One", "body": "x"}, headers=headers_a)
    await client.post("/messages", json={"to": "d@t.com", "subject": "Two", "body": "y"}, headers=headers_a)

    with orm_bound():
        c = await User.get(email="c@t.com")
        threads = await Thread.filter(owner=c).all()
    assert len(threads) == 2


async def test_cross_user_thread_page_is_404(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "e@t.com")
    await _register(second_client, "f@t.com")

    await client.post("/messages", json={"to": "f@t.com", "subject": "Hi", "body": "x"}, headers=headers_a)

    with orm_bound():
        e = await User.get(email="e@t.com")
        thread = await Thread.filter(owner=e).first()

    r = await second_client.get(f"/threads/{thread.id}")
    assert r.status_code == 404
