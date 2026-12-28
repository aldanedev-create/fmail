"""Broadcast helpers callable from HTTP handlers."""

from core.app_setup import get_app
from models import Message


async def broadcast_new_mail(user_id: int) -> None:
    app = get_app()
    count = await Message.filter(owner_id=user_id, folder="inbox", read=False).count()
    await app.websocket_manager.broadcast_json(
        f"user:{user_id}", {"type": "new_mail", "count": count}
    )
