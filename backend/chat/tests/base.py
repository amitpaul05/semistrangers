import asyncio
import json
from contextlib import asynccontextmanager
from types import SimpleNamespace

import pytest
from pywebpush import WebPushException

from core.testing import ApiTestCase, SocketClient
from friends.tests.factories import FriendshipFactory

PRESENCE_PATH = "/backend/ws/presence/"


class ChatTestCase(ApiTestCase):
    @pytest.fixture
    def friendship(self, alex, mitu):
        return FriendshipFactory(requester=alex, addressee=mitu)

    @pytest.fixture
    def alex_api(self, alex):
        return self.client_for(alex)

    @pytest.fixture
    def mitu_api(self, mitu):
        return self.client_for(mitu)

    @pytest.fixture
    def push_service(self, monkeypatch):
        """Stands in for Google and Apple. Set `status` to make it refuse."""
        service = SimpleNamespace(sent=[], status=201)

        def webpush(subscription, data, **options):
            if service.status != 201:
                response = SimpleNamespace(status_code=service.status, text="")
                raise WebPushException("refused", response=response)
            service.sent.append({**json.loads(data), "ttl": options["ttl"]})

        monkeypatch.setattr("notifications.sender.webpush", webpush)
        return service

    @staticmethod
    async def pushed(push_service):
        """The invite is confirmed before its notification leaves, so give that a moment."""
        async with asyncio.timeout(SocketClient.TIMEOUT):
            while not push_service.sent:
                await asyncio.sleep(0.01)
        return push_service.sent

    @staticmethod
    def lobby(api) -> SocketClient:
        return SocketClient(PRESENCE_PATH, api)

    @staticmethod
    async def hide(*lobbies, on=True):
        for lobby in lobbies:
            await lobby.send(type="background", on=on)
            # Answered in order, so the server knows by the time this returns.
            await lobby.send(type="ping")
            await lobby.receive_until("pong")

    @staticmethod
    def chat(api, room_id: str) -> SocketClient:
        return SocketClient(f"/backend/ws/chat/{room_id}/", api)

    async def open_room(self, alex_api, mitu_api, friendship) -> str:
        async with self.lobby(alex_api) as alex, self.lobby(mitu_api) as mitu:
            await alex.receive_until("presence")
            await alex.send(type="invite", friend=friendship.pk)
            await mitu.receive_until("invite")
            await mitu.send(type="accept", friend=friendship.pk)
            room = await mitu.receive_until("room")
            assert (await alex.receive_until("room"))["id"] == room["id"]
        return room["id"]

    @asynccontextmanager
    async def live_chat(self, alex_api, mitu_api, friendship):
        room_id = await self.open_room(alex_api, mitu_api, friendship)
        # One after the other, so it is always Alex who sees the other side arrive.
        async with self.chat(alex_api, room_id) as alex:
            await alex.receive_until("hello")
            async with self.chat(mitu_api, room_id) as mitu:
                await mitu.receive_until("hello")
                await alex.receive_until("back")
                yield room_id, alex, mitu
