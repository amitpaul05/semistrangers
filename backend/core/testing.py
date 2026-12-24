import json
from contextlib import nullcontext, suppress

import pytest
import redis
from asgiref.testing import ApplicationCommunicator
from channels.layers import channel_layers
from django.conf import settings
from django.core.cache import cache
from django.db.models import TextField
from django.db.models.functions import Cast
from rest_framework.test import APIClient

from accounts.tests.factories import UserFactory
from core.asgi import application
from notifications.keys import PushKeys


class ApiTestCase:
    """Shared fixtures; test classes inherit from it."""

    PUSH_DEVICE_URL = "/backend/api/notifications/device/"

    @pytest.fixture(autouse=True)
    def clean_redis(self):
        client = redis.Redis.from_url(settings.REDIS_URL)
        client.flushdb()
        cache.clear()
        # A layer holds locks of the event loop that built it, and each test has its own.
        channel_layers.backends.clear()
        yield
        client.flushdb()
        client.close()

    @pytest.fixture
    def api(self):
        return APIClient()

    @pytest.fixture
    def alex(self, db):
        return UserFactory(display_name="Alex")

    @pytest.fixture
    def mitu(self, db):
        return UserFactory(display_name="Mitu")

    @staticmethod
    def saved_value(instance, field) -> str:
        """What the database itself holds, before anything decrypts it."""
        rows = type(instance).objects.filter(pk=instance.pk)
        return rows.values_list(Cast(field, TextField()), flat=True).get()

    @classmethod
    def allow_notifications(cls, client, name="phone"):
        """What a browser sends once its owner said yes."""
        device = {
            "endpoint": f"https://fcm.googleapis.com/fcm/send/{name}",
            "p256dh": PushKeys.public_key(),
            "auth": "A" * 22,
        }
        response = client.post(cls.PUSH_DEVICE_URL, device)
        assert response.status_code == 204, response.data
        return device

    @staticmethod
    def client_for(user) -> APIClient:
        client = APIClient()
        client.force_login(user)
        return client


class SocketClient:
    """A browser's side of a WebSocket, using the cookies of a logged-in APIClient."""

    TIMEOUT = 3

    def __init__(self, path: str, api: APIClient | None = None, origin="http://localhost:3009"):
        cookies = "; ".join(
            f"{name}={morsel.value}" for name, morsel in (api.cookies if api else {}).items()
        )
        path, _, query = path.partition("?")
        self.is_gone = False
        self.communicator = ApplicationCommunicator(
            self._run,
            {
                "type": "websocket",
                "path": path,
                "query_string": query.encode(),
                "headers": [(b"origin", origin.encode()), (b"cookie", cookies.encode())],
                "subprotocols": [],
            },
        )

    async def _run(self, scope, receive, send):
        async def send_while_here(message):
            if self.is_gone:
                raise OSError("The browser is gone.")
            await send(message)

        await application(scope, receive, send_while_here)

    async def __aenter__(self):
        await self.communicator.send_input({"type": "websocket.connect"})
        self.handshake = await self.communicator.receive_output(self.TIMEOUT)
        return self

    async def __aexit__(self, *exc_info):
        await self.close()

    async def send(self, **frame):
        await self.send_text(json.dumps(frame))

    async def send_text(self, text: str):
        await self.communicator.send_input({"type": "websocket.receive", "text": text})

    async def receive(self) -> dict:
        """The next frame, or {"closed": code} once the server hung up."""
        output = await self.communicator.receive_output(self.TIMEOUT)
        if output["type"] == "websocket.close":
            return {"closed": output["code"]}
        return json.loads(output["text"])

    async def receive_until(self, frame_type: str) -> dict:
        while (frame := await self.receive()).get("type") != frame_type:
            assert "closed" not in frame, f"closed while waiting for {frame_type}"
        return frame

    async def is_silent(self, seconds: float = 0.2) -> bool:
        return await self.communicator.receive_nothing(seconds)

    async def vanish_before_the_reply(self, **frame):
        """Lose the connection so that the server only notices while answering."""
        self.is_gone = True
        await self.send(**frame)

    async def close(self):
        if not self.communicator.future.done():
            await self.communicator.send_input({"type": "websocket.disconnect", "code": 1001})
            # The server may still be noticing that this browser vanished on purpose.
            with suppress(OSError) if self.is_gone else nullcontext():
                await self.communicator.wait(self.TIMEOUT)
