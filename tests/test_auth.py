from httpx import AsyncClient

from tests.helpers import csrf, page_props


async def test_register_success(client: AsyncClient):
    headers = await csrf(client)
    r = await client.post(
        "/register",
        json={"email": "alice@example.com", "password": "password123"},
        headers=headers,
    )
    assert r.status_code == 303
    assert r.headers["location"] == "/"


async def test_register_duplicate_email(client: AsyncClient):
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": "bob@example.com", "password": "password123"},
        headers=headers,
    )
    await client.post("/logout", headers=headers)
    headers = await csrf(client)
    r = await client.post(
        "/register",
        json={"email": "bob@example.com", "password": "password123"},
        headers=headers,
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert page_props(r).get("errors", {}).get("email") == "That email is taken"


async def test_register_invalid_input(client: AsyncClient):
    headers = await csrf(client)
    r = await client.post(
        "/register",
        json={"email": "notanemail", "password": "short"},
        headers=headers,
        follow_redirects=True,
    )
    assert "email" in page_props(r).get("errors", {})


async def test_login_wrong_password(client: AsyncClient):
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": "carol@example.com", "password": "password123"},
        headers=headers,
    )
    await client.post("/logout", headers=headers)
    headers = await csrf(client)
    r = await client.post(
        "/login",
        json={"email": "carol@example.com", "password": "wrongpassword"},
        headers=headers,
        follow_redirects=True,
    )
    assert page_props(r).get("errors", {}).get("email") == "Wrong email or password"


async def test_logout_clears_session(client: AsyncClient):
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": "dave@example.com", "password": "password123"},
        headers=headers,
    )
    r = await client.get("/")
    assert r.status_code == 200

    await client.post("/logout", headers=headers)
    r = await client.get("/", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login"
