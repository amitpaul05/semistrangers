from contextlib import asynccontextmanager

import pytest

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

    @staticmethod
    def lobby(api) -> SocketClient:
        return SocketClient(PRESENCE_PATH, api)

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
