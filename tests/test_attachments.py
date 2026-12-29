from tests.helpers import csrf, orm_bound, page_props


async def _register(client, email):
    headers = await csrf(client)
    await client.post("/register", json={"email": email, "password": "password123"}, headers=headers)
    return await csrf(client)


async def test_upload_returns_metadata(client):
    headers = await _register(client, "att-up-1@t.com")
    r = await client.post(
        "/attachments",
        files={"file": ("hello.txt", b"hello world", "text/plain")},
        headers=headers,
    )
    assert r.status_code == 200
    data = r.json()
    assert data["filename"] == "hello.txt"
    assert data["size"] == 11
    assert "id" in data
    assert "storage_key" not in data, "storage_key must never leak to the client"


async def test_send_with_attachment_links_both_copies(client, second_client):
    await _register(second_client, "att-rcpt-1@t.com")
    headers = await _register(client, "att-send-1@t.com")

    r = await client.post(
        "/attachments",
        files={"file": ("doc.txt", b"content", "text/plain")},
        headers=headers,
    )
    meta = r.json()

    r = await client.post(
        "/messages",
        json={
            "to": "att-rcpt-1@t.com", "subject": "With file", "body": "see attached",
            "attachment_ids": [meta["id"]],
        },
        headers=headers,
    )
    assert r.status_code == 303

    with orm_bound():
        from models import Attachment, Message, User
        rcpt = await User.get(email="att-rcpt-1@t.com")
        sender = await User.get(email="att-send-1@t.com")
        inbox_msg = await Message.filter(owner=rcpt, subject="With file").first()
        sent_msg = await Message.filter(owner=sender, subject="With file").first()
        inbox_atts = await Attachment.filter(message=inbox_msg).all()
        sent_atts = await Attachment.filter(message=sent_msg).all()
    assert len(inbox_atts) == 1
    assert len(sent_atts) == 1


async def test_owner_can_download(client, second_client):
    await _register(second_client, "att-dl-rcpt@t.com")
    headers = await _register(client, "att-dl-send@t.com")

    r = await client.post(
        "/attachments",
        files={"file": ("a.txt", b"secret content", "text/plain")},
        headers=headers,
    )
    meta = r.json()

    await client.post(
        "/messages",
        json={"to": "att-dl-rcpt@t.com", "subject": "DL", "body": "x", "attachment_ids": [meta["id"]]},
        headers=headers,
    )

    with orm_bound():
        from models import Attachment, Message, User
        rcpt = await User.get(email="att-dl-rcpt@t.com")
        msg = await Message.filter(owner=rcpt, subject="DL").first()
        att = await Attachment.filter(message=msg).first()
        att_id = att.id

    r = await second_client.get(f"/attachments/{att_id}")
    assert r.status_code == 200
    assert r.content == b"secret content"


async def test_cross_user_download_is_404(client, second_client):
    await _register(second_client, "att-x-rcpt@t.com")
    headers = await _register(client, "att-x-send@t.com")

    r = await client.post(
        "/attachments",
        files={"file": ("a.txt", b"data", "text/plain")},
        headers=headers,
    )
    meta = r.json()

    await client.post(
        "/messages",
        json={"to": "att-x-rcpt@t.com", "subject": "X", "body": "x", "attachment_ids": [meta["id"]]},
        headers=headers,
    )

    with orm_bound():
        from models import Attachment, Message, User
        rcpt = await User.get(email="att-x-rcpt@t.com")
        msg = await Message.filter(owner=rcpt, subject="X").first()
        att = await Attachment.filter(message=msg).first()
        att_id = att.id

    r = await client.get(f"/attachments/{att_id}")
    assert r.status_code == 404


async def test_oversize_rejected(client):
    headers = await _register(client, "att-big-1@t.com")
    big = b"x" * (11 * 1024 * 1024)
    r = await client.post(
        "/attachments",
        files={"file": ("big.bin", big, "application/octet-stream")},
        headers=headers,
    )
    assert r.status_code == 413


async def test_cross_user_attachment_send_rejected(client, second_client):
    """User B tries to send with user A's pending attachment id — must be rejected."""
    await _register(client, "att-xa@t.com")
    headers_b = await _register(second_client, "att-xb@t.com")

    # A uploads
    r = await client.post(
        "/attachments",
        files={"file": ("secret.txt", b"top secret", "text/plain")},
        headers=await csrf(client),
    )
    meta = r.json()

    # B tries to send using A's attachment id
    r = await second_client.post(
        "/messages",
        json={"to": "att-xa@t.com", "subject": "Steal", "body": "x", "attachment_ids": [meta["id"]]},
        headers=headers_b,
        follow_redirects=True,
    )
    errors = page_props(r).get("errors", {})
    assert "attachments" in errors, f"expected attachment error, got {errors}"
    # And no message was sent
    with orm_bound():
        from models import Message, User
        b = await User.get(email="att-xb@t.com")
        sent = await Message.filter(owner=b, subject="Steal").count()
    assert sent == 0


async def test_attachment_path_traversal_rejected(client, second_client):
    """Non-integer attachment ids (like path traversal) must be rejected."""
    await _register(second_client, "pt-recv@t.com")
    headers = await _register(client, "pt-send@t.com")

    r = await client.post(
        "/messages",
        json={"to": "pt-recv@t.com", "subject": "Path", "body": "x", "attachment_ids": ["../etc/passwd"]},
        headers=headers,
        follow_redirects=True,
    )
    errors = page_props(r).get("errors", {})
    assert "attachments" in errors, f"expected attachment error, got {errors}"
