"""WebSocket endpoint. Registered directly on the app because FlaxonModule
exposes HTTP verb decorators only, not .websocket()."""

from urllib.parse import parse_qs

from flaxon import WebSocket, WebSocketDisconnect

from core.ws_auth import verify_ws_token
from models import User


def register(app) -> None:
    @app.websocket("/ws/mail")
    async def ws_mail(socket: WebSocket):
        qs = socket.scope.get("query_string", b"").decode()
        token = (parse_qs(qs).get("token") or [""])[0]
        user_id = verify_ws_token(token)
        if not user_id:
            await socket.close(code=4401, reason="Unauthorized")
            return
        user = await User.get_or_none(id=user_id)
        if not user:
            await socket.close(code=4401, reason="Unauthorized")
            return

        await socket.accept()
        room = f"user:{user.id}"
        await socket.join(room)
        try:
            async for _ in socket.iter_json():
                pass  # client does not send commands; socket is push-only
        except WebSocketDisconnect:
            pass
        finally:
            await socket.leave(room)
