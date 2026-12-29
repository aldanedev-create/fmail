import asyncio

from tests.helpers import csrf, orm_bound


async def _register(client, email):
    headers = await csrf(client)
    await client.post("/register", json={"email": email, "password": "password123"}, headers=headers)
    return await csrf(client)


async def test_cleanup_orphan_attachments_removes_old_pending(client):
    headers = await _register(client, "orphan-35@t.com")
    r = await client.post(
        "/attachments",
        files={"file": ("orphan.txt", b"data", "text/plain")},
        headers=headers,
    )
    att_id = r.json()["id"]
    await asyncio.sleep(0.01)

    from modules.mail.service import cleanup_orphan_attachments
    with orm_bound():
        removed = await cleanup_orphan_attachments(max_age_hours=0)
    assert removed >= 1

    with orm_bound():
        from models import Attachment
        assert await Attachment.get_or_none(id=att_id) is None
