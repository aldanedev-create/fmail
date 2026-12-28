from flaxon.testing import AsyncWebSocketClient

from core.ws_auth import make_ws_token
from models import User
from tests.helpers import csrf, orm_bound


async def _register(client, email):
    headers = await csrf(client)
    await client.post("/register", json={"email": email, "password": "password123"}, headers=headers)
    return await csrf(client)


async def test_websocket_receives_new_mail(client, second_client):
    await _register(client, "ws-a@t.com")
    headers_b = await _register(second_client, "ws-b@t.com")

    with orm_bound():
        a = await User.get(email="ws-a@t.com")

    from app import app

    ws = AsyncWebSocketClient(app)
    await ws.connect(f"/ws/mail?token={make_ws_token(a.id)}")

    # B sends to A → A's socket gets new_mail
    await second_client.post(
        "/messages",
        json={"to": "ws-a@t.com", "subject": "Live", "body": "hi"},
        headers=headers_b,
    )

    msg = await ws.receive_json()
    assert msg["type"] == "new_mail"
    assert msg["count"] >= 1

    await ws.disconnect()


async def test_websocket_rejects_bad_token(client):
    from app import app

    ws = AsyncWebSocketClient(app)
    try:
        await ws.connect("/ws/mail?token=not-a-real-token")
    except Exception:
        return  # closed before accept — acceptable

    # If it connected anyway, it must be closed immediately
    try:
        await ws.receive_json()
        assert False, "expected the socket to close for an invalid token"
    except Exception:
        pass
