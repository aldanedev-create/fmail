from httpx import AsyncClient

from models import Label, Message, Team, TeamMember, User
from tests.helpers import csrf, orm_bound, page_props


async def test_demo_login_signs_in_and_seeds(client: AsyncClient):
    """POST /demo-login creates the demo user, seeds data, and signs in."""
    headers = await csrf(client)
    r = await client.post("/demo-login", headers=headers)
    assert r.status_code == 303
    assert r.headers["location"] == "/"

    with orm_bound():
        demo = await User.get_or_none(email="demo@fmail.local")
        assert demo is not None
        inbox = await Message.filter(owner=demo, folder="inbox").count()
        sent = await Message.filter(owner=demo, folder="sent").count()
        labels = await Label.filter(owner=demo).count()
        teams = await Team.filter(owner=demo).count()
    assert inbox >= 5
    assert sent >= 2
    assert labels >= 2
    assert teams >= 1


async def test_demo_login_shows_inbox(client: AsyncClient):
    headers = await csrf(client)
    await client.post("/demo-login", headers=headers)
    r = await client.get("/")
    assert r.status_code == 200
    props = page_props(r)
    assert props.get("me") == "demo@fmail.local"
    assert len(props.get("messages", [])) > 0


async def test_demo_login_is_idempotent(client: AsyncClient):
    """Re-logging in resets the demo state but doesn't duplicate."""
    headers = await csrf(client)
    await client.post("/demo-login", headers=headers)
    with orm_bound():
        demo = await User.get(email="demo@fmail.local")
        count1 = await Message.filter(owner=demo, folder="inbox").count()

    await client.post("/logout", headers=headers)
    headers = await csrf(client)
    await client.post("/demo-login", headers=headers)

    with orm_bound():
        demo = await User.get(email="demo@fmail.local")
        count2 = await Message.filter(owner=demo, folder="inbox").count()
    assert count1 == count2


async def test_demo_disabled_when_setting_off(client: AsyncClient, monkeypatch):
    monkeypatch.setattr("app.settings.DEMO_ENABLED", False)
    headers = await csrf(client)
    r = await client.post("/demo-login", headers=headers)
    assert r.status_code == 404
