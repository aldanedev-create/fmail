"""Retry sent messages stuck in status='failed'. Run inside the app venv.

Usage: python scripts/retry_failed.py
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app  # noqa: E402
from core.mailer import send_mail  # noqa: E402
from models import Attachment, Message  # noqa: E402
from modules.mail.service import attachments_dir  # noqa: E402


async def main() -> int:
    sent = 0
    failed = 0
    with app.db.bind():
        rows = await Message.filter(folder="sent", status="failed").all()
        print(f"failed messages: {len(rows)}")
        for m in rows:
            atts = await Attachment.filter(message=m).all()
            files = []
            for a in atts:
                p = attachments_dir() / a.storage_key
                if p.exists():
                    files.append({
                        "filename": a.filename,
                        "content_bytes": p.read_bytes(),
                        "content_type": a.content_type,
                    })
            try:
                await send_mail(
                    to=m.recipient, subject=m.subject,
                    body_text=m.body, body_html=m.body_html,
                    attachments=files,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"FAIL id={m.id} to={m.recipient}: {exc}")
                failed += 1
                continue
            m.status = "sent"
            await m.save()
            print(f"SENT id={m.id} to={m.recipient}")
            sent += 1
    print(f"done: sent={sent} failed={failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
