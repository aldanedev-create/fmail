import hashlib
import hmac
import json

from tests.helpers import csrf, orm_bound

SECRET = "test-webhook-secret"


def _sign(body: bytes) -> str:
    return hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()


async def _register(client, email):
    headers = await csrf(client)
    await client.post("/register", json={"email": email, "password": "password123"}, headers=headers)
    return await csrf(client)


async def test_inbound_valid_delivers(client, second_client):
    await _register(second_client, "ib-rcpt-1@t.com")

    payload = {
        "to": "ib-rcpt-1@t.com",
        "from": "external@example.org",
        "subject": "Hello from outside",
        "text": "External body",
        "external_id": "ext-001",
    }
    body = json.dumps(payload).encode()

    r = await client.post(
        "/webhooks/inbound",
        content=body,
        headers={"Content-Type": "application/json", "X-Inbound-Signature": _sign(body)},
    )
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"

    with orm_bound():
        from models import Message, User
        u = await User.get(email="ib-rcpt-1@t.com")
        msgs = await Message.filter(owner=u, external_id="ext-001").all()
    assert len(msgs) == 1
    assert msgs[0].subject == "Hello from outside"


async def test_inbound_no_signature_rejected(client):
    body = b'{"to":"x@y.com"}'
    r = await client.post(
        "/webhooks/inbound", content=body,
        headers={"Content-Type": "application/json"},
    )
    assert r.status_code == 401


async def test_inbound_invalid_signature_rejected(client):
    body = b'{"to":"x@y.com"}'
    r = await client.post(
        "/webhooks/inbound", content=body,
        headers={"Content-Type": "application/json", "X-Inbound-Signature": "wrong"},
    )
    assert r.status_code == 403


async def test_inbound_unknown_recipient(client):
    payload = {"to": "unknown@nowhere.com", "from": "x@y.com", "subject": "T", "text": "b"}
    body = json.dumps(payload).encode()
    r = await client.post(
        "/webhooks/inbound", content=body,
        headers={"Content-Type": "application/json", "X-Inbound-Signature": _sign(body)},
    )
    assert r.status_code == 200


async def test_inbound_dedupe(client, second_client):
    await _register(second_client, "ib-dedupe-1@t.com")
    payload = {
        "to": "ib-dedupe-1@t.com", "from": "x@y.com",
        "subject": "Dedupe", "text": "body", "external_id": "ext-dedupe-1",
    }
    body = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json", "X-Inbound-Signature": _sign(body)}

    r1 = await client.post("/webhooks/inbound", content=body, headers=headers)
    assert r1.status_code == 200
    r2 = await client.post("/webhooks/inbound", content=body, headers=headers)
    assert r2.status_code == 200

    with orm_bound():
        from models import Message, User
        u = await User.get(email="ib-dedupe-1@t.com")
        msgs = await Message.filter(owner=u, external_id="ext-dedupe-1").all()
    assert len(msgs) == 1


async def test_inbound_sanitizes_html(client, second_client):
    await _register(second_client, "ib-xss-1@t.com")
    payload = {
        "to": "ib-xss-1@t.com", "from": "evil@x.com", "subject": "XSS", "text": "body",
        "html": '<p>ok</p><script>alert(1)</script><img src=x onerror=alert(2)>',
        "external_id": "ext-xss-1",
    }
    body = json.dumps(payload).encode()
    r = await client.post(
        "/webhooks/inbound", content=body,
        headers={"Content-Type": "application/json", "X-Inbound-Signature": _sign(body)},
    )
    assert r.status_code == 200

    with orm_bound():
        from models import Message, User
        u = await User.get(email="ib-xss-1@t.com")
        msg = await Message.filter(owner=u, external_id="ext-xss-1").first()
    html = (msg.body_html or "").lower()
    assert "<script>" not in html
    assert "onerror" not in html
    assert "alert" not in html
    assert "<img" not in html
    # nh3 disallows <img> to block tracking pixels
    assert "<img" not in html
