from httpx import AsyncClient

from models import Message, Team, TeamMember, Thread, User
from tests.helpers import csrf, orm_bound, page_props


async def _register(client: AsyncClient, email: str) -> dict[str, str]:
    headers = await csrf(client)
    await client.post(
        "/register",
        json={"email": email, "password": "password123"},
        headers=headers,
    )
    return await csrf(client)


async def test_create_team_and_auto_join(client: AsyncClient):
    headers = await _register(client, "team-1@t.com")
    r = await client.post("/teams", json={"name": "Support"}, headers=headers)
    assert r.status_code == 303

    with orm_bound():
        team = await Team.get_or_none(slug="support")
        assert team is not None
        user = await User.get(email="team-1@t.com")
        membership = await TeamMember.get_or_none(team=team, user=user)
    assert membership is not None
    assert membership.role == "owner"


async def test_add_member_by_email(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "team-2a@t.com")
    await _register(second_client, "team-2b@t.com")

    await client.post("/teams", json={"name": "Ops"}, headers=headers_a)
    r = await client.post(
        "/teams/ops/members",
        json={"email": "team-2b@t.com"},
        headers=headers_a,
    )
    assert r.status_code == 303

    with orm_bound():
        team = await Team.get(slug="ops")
        b = await User.get(email="team-2b@t.com")
        m = await TeamMember.get_or_none(team=team, user=b)
    assert m is not None
    assert m.role == "member"


async def test_add_member_requires_owner(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "team-3a@t.com")
    headers_b = await _register(second_client, "team-3b@t.com")

    await client.post("/teams", json={"name": "Sales"}, headers=headers_a)
    await client.post("/teams/sales/members", json={"email": "team-3b@t.com"}, headers=headers_a)

    # B tries to add a third user as non-owner
    r = await second_client.post(
        "/teams/sales/members",
        json={"email": "nobody@t.com"},
        headers=headers_b,
    )
    assert r.status_code == 403


async def test_team_inbox_visible_to_members(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "team-4a@t.com")
    headers_b = await _register(second_client, "team-4b@t.com")

    await client.post("/teams", json={"name": "Helpdesk"}, headers=headers_a)
    await client.post("/teams/helpdesk/members", json={"email": "team-4b@t.com"}, headers=headers_a)

    # A creates a message and assigns to team
    with orm_bound():
        a = await User.get(email="team-4a@t.com")
        thread = await Thread.create(owner=a, subject="Customer question")
        msg = await Message.create(
            owner=a, thread=thread, folder="inbox",
            sender="customer@x.com", recipient="team-4a@t.com",
            subject="Customer question", body="help!",
        )
        msg_id = msg.id
    await client.post(f"/messages/{msg_id}/assign/helpdesk", headers=headers_a)

    # B (member) sees the team inbox
    r = await second_client.get("/?team=helpdesk")
    assert r.status_code == 200
    props = page_props(r)
    assert len(props.get("messages", [])) == 1
    assert props["messages"][0]["subject"] == "Customer question"


async def test_team_inbox_hidden_from_non_member(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "team-5a@t.com")
    await _register(second_client, "team-5b@t.com")
    await client.post("/teams", json={"name": "Private"}, headers=headers_a)

    # B (non-member) is redirected away
    r = await second_client.get("/?team=private", follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/"


async def test_assign_requires_membership(client: AsyncClient, second_client: AsyncClient):
    """A user cannot assign a message to a team they're not in."""
    await _register(client, "team-6a@t.com")
    headers_b = await _register(second_client, "team-6b@t.com")
    await client.post("/teams", json={"name": "Other"}, headers=await csrf(client))

    with orm_bound():
        b = await User.get(email="team-6b@t.com")
        thread = await Thread.create(owner=b, subject="Test")
        msg = await Message.create(
            owner=b, thread=thread, folder="inbox",
            sender="x@x.com", recipient="team-6b@t.com",
            subject="Test", body="b",
        )
        msg_id = msg.id
    r = await second_client.post(f"/messages/{msg_id}/assign/other", headers=headers_b)
    assert r.status_code == 403


async def test_unassign_removes_from_team(client: AsyncClient):
    headers = await _register(client, "team-7@t.com")
    await client.post("/teams", json={"name": "Triage"}, headers=headers)

    with orm_bound():
        user = await User.get(email="team-7@t.com")
        thread = await Thread.create(owner=user, subject="Triage item")
        msg = await Message.create(
            owner=user, thread=thread, folder="inbox",
            sender="x@x.com", recipient="team-7@t.com",
            subject="Triage item", body="b",
        )
        msg_id = msg.id
    await client.post(f"/messages/{msg_id}/assign/triage", headers=headers)
    with orm_bound():
        m = await Message.get(id=msg_id)
        assert m.team_id is not None

    await client.post(f"/messages/{msg_id}/unassign", headers=headers)
    with orm_bound():
        m = await Message.get(id=msg_id)
        assert m.team_id is None


async def test_team_member_can_star_team_message(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "team-8a@t.com")
    headers_b = await _register(second_client, "team-8b@t.com")
    await client.post("/teams", json={"name": "Shared"}, headers=headers_a)
    await client.post("/teams/shared/members", json={"email": "team-8b@t.com"}, headers=headers_a)

    with orm_bound():
        a = await User.get(email="team-8a@t.com")
        team = await Team.get(slug="shared")
        thread = await Thread.create(owner=a, subject="X")
        msg = await Message.create(
            owner=a, thread=thread, team=team, folder="inbox",
            sender="x@x.com", recipient="team-8a@t.com",
            subject="X", body="b",
        )
        msg_id = msg.id

    # B (member, not owner) can star
    r = await second_client.post(f"/messages/{msg_id}/star", headers=headers_b)
    assert r.status_code == 303
    with orm_bound():
        m = await Message.get(id=msg_id)
        assert m.starred is True


async def test_team_member_can_view_thread(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "team-9a@t.com")
    await _register(second_client, "team-9b@t.com")
    await client.post("/teams", json={"name": "Visible"}, headers=headers_a)
    await client.post("/teams/visible/members", json={"email": "team-9b@t.com"}, headers=headers_a)

    with orm_bound():
        a = await User.get(email="team-9a@t.com")
        team = await Team.get(slug="visible")
        thread = await Thread.create(owner=a, subject="Visible thread")
        msg = await Message.create(
            owner=a, thread=thread, team=team, folder="inbox",
            sender="x@x.com", recipient="team-9a@t.com",
            subject="Visible thread", body="b",
        )
        thread_id = thread.id

    r = await second_client.get(f"/threads/{thread_id}")
    assert r.status_code == 200


async def test_non_member_cannot_view_team_thread(client: AsyncClient, second_client: AsyncClient):
    headers_a = await _register(client, "team-10a@t.com")
    await _register(second_client, "team-10b@t.com")
    await client.post("/teams", json={"name": "Secret"}, headers=headers_a)

    with orm_bound():
        a = await User.get(email="team-10a@t.com")
        team = await Team.get(slug="secret")
        thread = await Thread.create(owner=a, subject="Secret thread")
        await Message.create(
            owner=a, thread=thread, team=team, folder="inbox",
            sender="x@x.com", recipient="team-10a@t.com",
            subject="Secret thread", body="b",
        )
        thread_id = thread.id

    r = await second_client.get(f"/threads/{thread_id}")
    assert r.status_code == 404


async def test_outsider_cannot_add_themselves(client: AsyncClient, second_client: AsyncClient):
    owner = await _register(client, "team-11a@t.com")
    intruder = await _register(second_client, "team-11b@t.com")
    await client.post("/teams", json={"name": "Vault"}, headers=owner)

    r = await second_client.post(
        "/teams/vault/members", json={"email": "team-11b@t.com"}, headers=intruder
    )
    assert r.status_code == 403
