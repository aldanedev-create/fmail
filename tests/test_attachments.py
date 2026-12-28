from tests.helpers import csrf, orm_bound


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
    assert r.status_code == 200, f"got {r.status_code}: {r.text}"
    data = r.json()
    assert data["filename"] == "hello.txt"
    assert data["size"] == 11
    assert "storage_key" in data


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
            "attachments": [meta],
        },
        headers=headers,
    )
    assert r.status_code == 303

    with orm_bound():
        from models import Attachment, Message, User
        rcpt = await User.get(email="att-rcpt-1@t.com")
        msg = await Message.filter(owner=rcpt, subject="With file").first()
        atts = await Attachment.filter(message=msg).all()
    assert len(atts) == 1
    assert atts[0].filename == "doc.txt"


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
        json={"to": "att-dl-rcpt@t.com", "subject": "DL", "body": "x", "attachments": [meta]},
        headers=headers,
    )

    with orm_bound():
        from models import Attachment, Message, User
        rcpt = await User.get(email="att-dl-rcpt@t.com")
        msg = await Message.filter(owner=rcpt, subject="DL").first()
        att = await Attachment.filter(message=msg).first()
        att_id = att.id

    r = await second_client.get(f"/attachments/{att_id}")
    if r.status_code != 200:
        print("DOWNLOAD BODY:", r.text[:1500])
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
        json={"to": "att-x-rcpt@t.com", "subject": "X", "body": "x", "attachments": [meta]},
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
    big = b"x" * (11 * 1024 * 1024)  # 11 MB > 10 MB limit
    r = await client.post(
        "/attachments",
        files={"file": ("big.bin", big, "application/octet-stream")},
        headers=headers,
    )
    assert r.status_code == 413
