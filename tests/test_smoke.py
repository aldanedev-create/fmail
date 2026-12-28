from httpx import AsyncClient

from tests.helpers import csrf


async def test_register_and_view_mailbox(client: AsyncClient):
    headers = await csrf(client)
    r = await client.post(
        "/register",
        json={"email": "smoke@example.com", "password": "password123"},
        headers=headers,
    )
    assert r.status_code == 303, f"register failed: {r.status_code} {r.text[:300]}"

    r = await client.get("/")
    assert r.status_code == 200
