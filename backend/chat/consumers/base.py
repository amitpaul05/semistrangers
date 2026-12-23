import asyncio
import json
from contextlib import suppress

from channels.exceptions import StopConsumer
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from chat.exceptions import ChatError
from chat.handlers import HandlerRegistry
from chat.limits import FrameLimiter
from core.realtime import Groups


class CloseCode:
    UNAUTHENTICATED = 4401
    ROOM_GONE = 4404
    REPLACED = 4409
    BAD_FRAME = 4400


class LiveConsumer(AsyncJsonWebsocketConsumer):
    """What both sockets share: login check, frame dispatch, rate limit, keep-alive."""

    TOO_FAST_MESSAGE = "Slow down a little."

    handlers = HandlerRegistry()
    refresh_seconds: int
    is_open = False

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        except Exception:
            # Answering a browser that has just gone raises before Channels reads the
            # disconnect, and the keep-alive would hold that person online forever.
            with suppress(StopConsumer):
                await self.websocket_disconnect({"code": 1006})
            raise

    async def connect(self):
        self.user = self.scope["user"]
        self.limiter = FrameLimiter()
        self.background_tasks: set[asyncio.Task] = set()
        # Browsers hide the reason of a refused handshake, so accept first, then close.
        await self.accept()
        if not self.user.is_authenticated:
            await self.close(CloseCode.UNAUTHENTICATED)
            return

        self.groups = [
            Groups.account(self.user.pk),
            Groups.session(self.scope["session"].session_key),
        ]
        for group in self.groups:
            await self.channel_layer.group_add(group, self.channel_name)
        self.is_open = True
        if await self.on_open():
            self.start_task(self._keep_alive())

    async def disconnect(self, code):
        if not self.is_open:
            return
        for task in self.background_tasks:
            task.cancel()
        await self.on_close()

    async def on_open(self) -> bool:
        """Return False when the socket was closed instead of opened."""
        raise NotImplementedError

    async def on_close(self) -> None:
        raise NotImplementedError

    async def refresh(self) -> None:
        raise NotImplementedError

    async def join_group(self, group: str) -> None:
        await self.channel_layer.group_add(group, self.channel_name)
        self.groups.append(group)

    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        try:
            frame = json.loads(text_data or "")
        except ValueError:
            frame = None
        if not isinstance(frame, dict):
            await self.close(CloseCode.BAD_FRAME)
            return

        handler = self.handlers.find(frame.get("type"))
        if handler is None or not self.user.is_authenticated:
            return
        try:
            if not self.limiter.allow():
                raise ChatError(self.TOO_FAST_MESSAGE)
            await handler.run(self, frame)
        except ChatError as exc:
            await self.send_json(
                {
                    "type": "error",
                    "request": handler.type,
                    "id": frame.get("id"),
                    "friend": frame.get("friend"),
                    "message": str(exc),
                }
            )

    async def session_revoked(self, event):
        await self.close(CloseCode.UNAUTHENTICATED)

    def start_task(self, coroutine) -> asyncio.Task:
        task = asyncio.create_task(coroutine)
        self.background_tasks.add(task)
        task.add_done_callback(self.background_tasks.discard)
        return task

    async def _keep_alive(self) -> None:
        while True:
            await asyncio.sleep(self.refresh_seconds)
            await self.refresh()
