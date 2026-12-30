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


async def _seed(client: AsyncClient, email: str) -> tuple[User, int]:
    headers = await _register(client, email)
    with orm_bound():
        user = await User.get(email=email)
        msg = await Message.create(
            owner=user, folder="inbox", sender="x@x.com", recipient=email,
            subject="Seeded subject", body="body",
        )
        return user, msg.id


async def test_spam_action_moves_to_spam(client: AsyncClient):
    user, msg_id = await _seed(client, "spam-1@t.com")
    headers = await csrf(client)
    r = await client.post(f"/messages/{msg_id}/spam", headers=headers)
    assert r.status_code == 303
    with orm_bound():
        m = await Message.get(id=msg_id)
    assert m.folder == "spam"
    assert m.previous_folder == "inbox"


async def test_notspam_restores_previous_folder(client: AsyncClient):
    user, msg_id = await _seed(client, "spam-2@t.com")
    headers = await csrf(client)
    await client.post(f"/messages/{msg_id}/spam", headers=headers)
    r = await client.post(f"/messages/{msg_id}/notspam", headers=headers)
    assert r.status_code == 303
    with orm_bound():
        m = await Message.get(id=msg_id)
    assert m.folder == "inbox"
    assert m.previous_folder is None


async def test_spam_folder_filter_excludes_other_folders(client: AsyncClient):
    user, msg_id = await _seed(client, "spam-3@t.com")
    headers = await csrf(client)
    await client.post(f"/messages/{msg_id}/spam", headers=headers)
    r = await client.get("/?folder=inbox")
    assert "Seeded subject" not in r.text
    r = await client.get("/?folder=spam")
    assert "Seeded subject" in r.text


async def test_important_toggle_sets_boolean(client: AsyncClient):
    user, msg_id = await _seed(client, "imp-1@t.com")
    headers = await csrf(client)
    r = await client.post(f"/messages/{msg_id}/important", headers=headers)
    assert r.status_code == 303
    with orm_bound():
        m = await Message.get(id=msg_id)
    assert m.important is True
    await client.post(f"/messages/{msg_id}/important", headers=headers)
    with orm_bound():
        m = await Message.get(id=msg_id)
    assert m.important is False


async def test_important_folder_filter(client: AsyncClient):
    user, imp_id = await _seed(client, "imp-2@t.com")
    with orm_bound():
        await Message.create(
            owner=user, folder="inbox", sender="y@x.com", recipient="imp-2@t.com",
            subject="Not important", body="b",
        )
    headers = await csrf(client)
    await client.post(f"/messages/{imp_id}/important", headers=headers)
    r = await client.get("/?folder=important")
    assert r.status_code == 200
    assert "Seeded subject" in r.text
    assert "Not important" not in r.text


async def test_all_mail_excludes_trash_and_spam(client: AsyncClient):
    user, inbox_id = await _seed(client, "all-1@t.com")
    with orm_bound():
        await Message.create(
            owner=user, folder="trash", sender="t@x.com", recipient="all-1@t.com",
            subject="Trash subject", body="b",
        )
        await Message.create(
            owner=user, folder="spam", sender="s@x.com", recipient="all-1@t.com",
            subject="Spam subject", body="b",
        )
    r = await client.get("/?folder=all")
    assert r.status_code == 200
    assert "Seeded subject" in r.text
    assert "Trash subject" not in r.text
    assert "Spam subject" not in r.text


async def test_cross_user_spam_is_404(client: AsyncClient, second_client: AsyncClient):
    await _register(client, "xa@t.com")
    headers_b = await _register(second_client, "xb@t.com")
    with orm_bound():
        user = await User.get(email="xa@t.com")
        msg = await Message.create(
            owner=user, folder="inbox", sender="x@x.com", recipient="xa@t.com",
            subject="A's", body="b",
        )
        msg_id = msg.id
    r = await second_client.post(f"/messages/{msg_id}/spam", headers=headers_b)
    assert r.status_code == 404


async def test_cross_user_important_is_404(client: AsyncClient, second_client: AsyncClient):
    await _register(client, "ya@t.com")
    headers_b = await _register(second_client, "yb@t.com")
    with orm_bound():
        user = await User.get(email="ya@t.com")
        msg = await Message.create(
            owner=user, folder="inbox", sender="x@x.com", recipient="ya@t.com",
            subject="A's", body="b",
        )
        msg_id = msg.id
    r = await second_client.post(f"/messages/{msg_id}/important", headers=headers_b)
    assert r.status_code == 404


async def test_unread_counts_include_spam_and_important(client: AsyncClient):
    from tests.helpers import page_props
    user, msg_id = await _seed(client, "cnt-1@t.com")
    with orm_bound():
        await Message.create(
            owner=user, folder="spam", sender="s@x.com", recipient="cnt-1@t.com",
            subject="Spam", body="b",
        )
        await Message.create(
            owner=user, folder="inbox", important=True, sender="i@x.com",
            recipient="cnt-1@t.com", subject="Imp", body="b",
        )
    r = await client.get("/")
    assert r.status_code == 200
    counts = page_props(r).get("counts", {})
    assert counts.get("spam") == 1, f"expected spam=1, got {counts}"
    assert counts.get("important") == 1, f"expected important=1, got {counts}"
    # inbox unread: seeded (unread) + important (also unread inbox) = 2
    assert counts.get("inbox") == 2, f"expected inbox=2, got {counts}"
