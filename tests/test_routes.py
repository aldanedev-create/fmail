from httpx import AsyncClient


async def test_login_page_renders(client: AsyncClient):
    r = await client.get("/login")
    assert r.status_code == 200
    # Inertia writes page data to a data-page attribute on the root element.
    assert "data-page" in r.text


async def test_mailbox_requires_login(client: AsyncClient):
    r = await client.get("/", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/login"
