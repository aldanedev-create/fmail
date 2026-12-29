from tests.helpers import csrf, orm_bound, page_props


async def _register(client, email):
    headers = await csrf(client)
    await client.post("/register", json={"email": email, "password": "password123"}, headers=headers)
    return await csrf(client)


async def test_local_send_does_not_call_smtp(client, second_client, monkeypatch):
    """Local delivery is via DB — SMTP is not invoked."""
    calls = []

    async def fake_send(**kwargs):
        calls.append(kwargs)

    monkeypatch.setattr("modules.mail.routes.send_mail", fake_send)

    await _register(second_client, "local-rcpt-35@t.com")
    headers = await _register(client, "local-sender-35@t.com")

    r = await client.post(
        "/messages",
        json={"to": "local-rcpt-35@t.com", "subject": "Local", "body": "hi"},
        headers=headers,
    )
    assert r.status_code == 303
    assert len(calls) == 0, f"expected no SMTP for local, got {len(calls)}"


async def test_external_send_calls_smtp(client, monkeypatch):
    """External recipient triggers SMTP and stores a sent copy."""
    calls = []

    async def fake_send(**kwargs):
        calls.append(kwargs)

    monkeypatch.setattr("modules.mail.routes.send_mail", fake_send)

    headers = await _register(client, "ext-sender-35@t.com")
    r = await client.post(
        "/messages",
        json={"to": "external-35@outside.com", "subject": "Hi out 35", "body": "hello"},
        headers=headers,
    )
    assert r.status_code == 303
    assert len(calls) == 1
    assert calls[0]["to"] == "external-35@outside.com"
    assert calls[0]["subject"] == "Hi out 35"

    with orm_bound():
        from models import Message
        msgs = await Message.filter(subject="Hi out 35").all()
    assert len(msgs) == 1
    assert msgs[0].folder == "sent"
    assert msgs[0].status == "sent"


async def test_external_smtp_failure_marks_failed(client, monkeypatch):
    """External SMTP failure keeps a sent row with status='failed' and shows error flash."""
    async def fail_send(**kwargs):
        raise RuntimeError("SMTP is down")

    monkeypatch.setattr("modules.mail.routes.send_mail", fail_send)

    headers = await _register(client, "ext-fail-35@t.com")
    r = await client.post(
        "/messages",
        json={"to": "ext-fail-35@outside.com", "subject": "Will fail 35", "body": "x"},
        headers=headers,
        follow_redirects=True,
    )
    props = page_props(r)
    assert props.get("flash", {}).get("error"), f"expected error flash, got {props.get('flash')}"

    with orm_bound():
        from models import Message
        msg = await Message.filter(subject="Will fail 35").first()
    assert msg is not None
    assert msg.status == "failed"


async def test_save_first_record_exists_before_smtp(client, monkeypatch):
    """The message row must exist by the time send_mail is called."""
    observed = []

    async def capture(**kwargs):
        with orm_bound():
            from models import Message
            observed.append(await Message.filter(subject="Order-35").count())

    monkeypatch.setattr("modules.mail.routes.send_mail", capture)

    headers = await _register(client, "order-sender-35@t.com")
    await client.post(
        "/messages",
        json={"to": "order-ext-35@outside.com", "subject": "Order-35", "body": "x"},
        headers=headers,
    )
    assert observed and observed[0] == 1, f"expected 1 row before SMTP, got {observed}"


async def test_invalid_email_redirects_to_compose(client):
    headers = await _register(client, "bad-email-35@t.com")
    r = await client.post(
        "/messages",
        json={"to": "not-an-email", "subject": "Bad", "body": "x"},
        headers=headers,
        follow_redirects=True,
    )
    props = page_props(r)
    assert "to" in props.get("errors", {})
