import asyncio

import pytest
from asgiref.sync import sync_to_async

from chat.redis import ChatKeys, RedisConnection
from core.testing import SocketClient
from friends.models import Block, ChatRequest, Friendship
from friends.tests.factories import FriendshipFactory

from .base import PRESENCE_PATH, ChatTestCase


@pytest.mark.django_db(transaction=True)
class TestPresence(ChatTestCase):
    async def test_friends_see_each_other_until_the_last_tab_closes(
        self, alex_api, mitu_api, friendship, settings
    ):
        settings.PRESENCE_AWAY_GRACE_SECONDS = 1
        async with self.lobby(alex_api) as alex:
            assert (await alex.receive_until("hello"))["online"] == []

            async with self.lobby(mitu_api) as tab:
                assert (await tab.receive_until("hello"))["online"] == [friendship.pk]
                assert (await alex.receive_until("presence"))["online"] is True

                async with self.lobby(mitu_api):
                    pass
                # Longer than any Redis read timeout: a quiet socket has to stay open.
                assert await alex.is_silent(seconds=6)

            left = await alex.receive_until("presence")
            assert left["online"] is False
            (mitu,) = (await sync_to_async(alex_api.get)("/backend/api/friends/")).data
            assert mitu["last_online"].isoformat() == left["last_online"]

            async with self.lobby(mitu_api) as phone:
                assert (await alex.receive_until("presence"))["online"] is True
                await phone.vanish_before_the_reply(type="ping")
                assert (await alex.receive_until("presence"))["online"] is False

            # A phone that keeps the page open in the background is not online.
            async with self.lobby(mitu_api) as phone:
                assert (await alex.receive_until("presence"))["online"] is True
                await self.hide(phone)
                async with self.lobby(alex_api) as glance:
                    assert (await glance.receive_until("hello"))["online"] == [friendship.pk]
                away = await alex.receive_until("presence")
                assert away["online"] is False
                async with SocketClient(f"{PRESENCE_PATH}?background=1", mitu_api) as again:
                    await again.receive_until("hello")
                async with self.lobby(alex_api) as other:
                    assert (await other.receive_until("hello"))["online"] == []
                await self.hide(phone, on=False)
                assert (await alex.receive_until("presence"))["online"] is True
                await self.hide(phone)
                away = await alex.receive_until("presence")
            assert await alex.is_silent(seconds=3.5)
            (mitu,) = (await sync_to_async(alex_api.get)("/backend/api/friends/")).data
            assert mitu["last_online"].isoformat() == away["last_online"]

    async def test_strangers_learn_nothing(self, alex_api, mitu_api):
        async with self.lobby(alex_api) as alex:
            await alex.receive_until("hello")
            async with self.lobby(mitu_api) as mitu:
                assert (await mitu.receive_until("hello"))["online"] == []
                assert await alex.is_silent()

    async def test_only_logged_in_users_from_our_own_site_connect(self, api, alex_api):
        async with SocketClient(PRESENCE_PATH, api) as anonymous:
            assert await anonymous.receive() == {"closed": 4401}
        async with SocketClient(PRESENCE_PATH, alex_api, origin="https://evil.example") as evil:
            assert evil.handshake["type"] == "websocket.close"

    async def test_logging_out_closes_that_sessions_sockets(self, alex, alex_api, api):
        await sync_to_async(api.force_login)(alex)
        async with self.lobby(alex_api) as leaving, self.lobby(api) as staying:
            await leaving.receive_until("hello")
            await staying.receive_until("hello")
            await sync_to_async(alex_api.post)("/backend/api/accounts/logout/")

            assert await leaving.receive() == {"closed": 4401}
            assert await staying.is_silent()

    async def test_a_password_change_from_anywhere_closes_every_socket(self, alex, alex_api):
        async with self.lobby(alex_api) as lobby:
            await lobby.receive_until("hello")
            alex.set_password("changed-by-shell-1")
            await alex.asave()

            assert await lobby.receive() == {"closed": 4401}

    async def test_a_new_friendship_reaches_open_tabs(self, alex, mitu, alex_api):
        async with self.lobby(alex_api) as lobby:
            await lobby.receive_until("hello")
            await sync_to_async(FriendshipFactory)(requester=mitu, addressee=alex)

            assert (await lobby.receive_until("friends_changed"))["online"] == []


@pytest.mark.django_db(transaction=True)
class TestInvites(ChatTestCase):
    async def test_two_accepting_tabs_still_make_one_room(
        self, alex_api, mitu_api, friendship, push_service
    ):
        async with (
            self.lobby(mitu_api) as phone,
            self.lobby(mitu_api) as laptop,
            self.lobby(alex_api) as alex,
        ):
            await alex.receive_until("hello")
            await self.hide(phone, laptop)
            await alex.send(type="invite", friend=friendship.pk)
            assert (await alex.receive_until("invite_sent"))["expires_in"] == 30
            await alex.send(type="cancel", friend=friendship.pk)

            # Someone looking at the site gets the notification too, once.
            await sync_to_async(self.allow_notifications)(mitu_api)
            await self.hide(laptop, on=False)
            await alex.send(type="invite", friend=friendship.pk)
            assert (await alex.receive_until("invite_sent"))["expires_in"] == 600
            assert len(await self.pushed(push_service)) == 1
            await alex.send(type="cancel", friend=friendship.pk)

            await self.hide(laptop)
            await alex.send(type="invite", friend=friendship.pk)
            assert (await alex.receive_until("invite_sent"))["expires_in"] == 30
            assert len(push_service.sent) == 1
            await phone.receive_until("invite")
            await laptop.receive_until("invite")

            await phone.send(type="accept", friend=friendship.pk)
            room = await phone.receive_until("room")
            await laptop.send(type="accept", friend=friendship.pk)

            assert (await alex.receive_until("room"))["id"] == room["id"]
            assert (await laptop.receive_until("error"))["message"] == "That invite has expired."

    async def test_asking_each_other_opens_the_chat(self, alex_api, mitu_api, friendship):
        async with self.lobby(mitu_api) as mitu, self.lobby(alex_api) as alex:
            await alex.receive_until("hello")
            await alex.send(type="invite", friend=friendship.pk)
            await mitu.receive_until("invite")
            await mitu.send(type="invite", friend=friendship.pk)

            assert await mitu.receive_until("room")
            assert await alex.receive_until("room")

    async def test_declining_tells_the_inviter(
        self, alex_api, mitu_api, friendship, push_service
    ):
        await sync_to_async(self.allow_notifications)(alex_api)
        async with self.lobby(mitu_api) as mitu, self.lobby(alex_api) as alex:
            await alex.receive_until("hello")
            await alex.send(type="invite", friend=friendship.pk)
            await mitu.receive_until("invite")
            await mitu.send(type="decline", friend=friendship.pk)

            assert (await alex.receive_until("invite_closed"))["reason"] == "declined"
            await mitu.send(type="accept", friend=friendship.pk)
            assert (await mitu.receive_until("error"))["request"] == "accept"
            assert push_service.sent == []

            # Someone who asked and left gets a notification, and sees it when they return.
            await alex.send(type="invite", friend=friendship.pk)
            await mitu.receive_until("invite")
            await self.hide(alex)
            await mitu.send(type="decline", friend=friendship.pk)
            assert await self.pushed(push_service) == [
                {
                    "title": "Mitu can't chat right now",
                    "body": "Maybe later.",
                    "friend": friendship.pk,
                    "ttl": 600,
                }
            ]
            async with self.lobby(alex_api) as back:
                (answer,) = (await back.receive_until("hello"))["answers"]
                assert (answer["friend"], answer["reason"]) == (friendship.pk, "declined")

            # Asking again starts over, and a chat leaves nothing behind.
            await alex.send(type="invite", friend=friendship.pk)
            await mitu.receive_until("invite")
            async with self.lobby(alex_api) as back:
                assert (await back.receive_until("hello"))["answers"] == []
            await mitu.send(type="accept", friend=friendship.pk)
            await mitu.receive_until("room")
            async with self.lobby(alex_api) as back:
                assert (await back.receive_until("hello"))["answers"] == []

    async def test_an_invite_survives_a_refresh_and_then_expires(
        self, alex_api, mitu_api, friendship, settings
    ):
        settings.CHAT_INVITE_SECONDS = 3
        async with self.lobby(mitu_api) as mitu, self.lobby(alex_api) as alex:
            await alex.receive_until("hello")
            await alex.send(type="invite", friend=friendship.pk)
            await mitu.receive_until("invite")
            for api, direction in ((mitu_api, "incoming"), (alex_api, "outgoing")):
                async with self.lobby(api) as refreshed:
                    (invite,) = (await refreshed.receive_until("hello"))["invites"]
                    assert (invite["friend"], invite["direction"]) == (friendship.pk, direction)
                    assert 1 <= invite["expires_in"] <= invite["lasts"] == 3

            await asyncio.sleep(3.2)
            await mitu.send(type="accept", friend=friendship.pk)
            assert (await mitu.receive_until("error"))["message"] == "That invite has expired."
            for api, reasons in ((alex_api, ["unanswered"]), (mitu_api, [])):
                async with self.lobby(api) as back:
                    answers = (await back.receive_until("hello"))["answers"]
                    assert [answer["reason"] for answer in answers] == reasons

            # Someone who is not a friend yet can ask too, and accepting does both.
            row = Friendship.objects.filter(pk=friendship.pk)
            await row.aupdate(status=Friendship.Status.PENDING)
            await mitu.send(type="invite", friend=friendship.pk)
            assert "Accept" in (await mitu.receive_until("error"))["message"]
            await alex.send(type="invite", friend=friendship.pk)
            assert (await mitu.receive_until("invite"))["expires_in"] == 600
            await alex.send(type="accept", friend=friendship.pk)
            assert (await alex.receive_until("error"))["request"] == "accept"
            async with self.lobby(mitu_api) as refreshed:
                hello = await refreshed.receive_until("hello")
                assert (len(hello["invites"]), hello["online"]) == (1, [])
                await refreshed.send(type="accept", friend=friendship.pk)
                room = await refreshed.receive_until("room")
            assert (await alex.receive_until("room"))["id"] == room["id"]
            assert await row.filter(status=Friendship.Status.ACCEPTED).aexists()

    async def test_a_request_reaches_friends_who_are_away(
        self, alex_api, mitu_api, friendship, push_service
    ):
        async with self.lobby(alex_api) as alex:
            await alex.receive_until("hello")
            await alex.send(type="invite", friend=friendship.pk + 1)
            assert (await alex.receive_until("error"))["friend"] == friendship.pk + 1

            # Without notifications it waits on the site, until they come back.
            await alex.send(type="invite", friend=friendship.pk)
            await alex.receive_until("request_left")
            await alex.send(type="invite", friend=friendship.pk)
            assert "already asked" in (await alex.receive_until("error"))["message"]
            # Looking at another tab does not stop the chat from opening.
            await self.hide(alex)
            async with self.lobby(mitu_api) as mitu:
                assert (await mitu.receive_until("hello"))["invites"] == []
                await mitu.send(type="invite", friend=friendship.pk)
                room = await mitu.receive_until("room")
                assert (await alex.receive_until("room"))["id"] == room["id"]
            await self.hide(alex, on=False)
            assert not await ChatRequest.objects.aexists()
            async with self.chat(mitu_api, room["id"]) as chat:
                await chat.receive_until("hello")
                await chat.send(type="end")
                await chat.receive_until("ended")

            # With them they hear about it right away.
            await sync_to_async(self.allow_notifications)(mitu_api)
            await alex.send(type="invite", friend=friendship.pk)
            assert (await alex.receive_until("invite_sent"))["expires_in"] == 600
            assert await self.pushed(push_service) == [
                {
                    "title": "Alex wants to chat",
                    "body": "You have 10 minutes to answer.",
                    "friend": friendship.pk,
                    "ttl": 600,
                }
            ]
            await alex.send(type="cancel", friend=friendship.pk)
            await alex.receive_until("invite_closed")
            assert not await ChatRequest.objects.aexists()
            await alex.send(type="invite", friend=friendship.pk)
            await alex.receive_until("request_left")
            assert len(push_service.sent) == 1

            await alex.send(type="cancel", friend=friendship.pk)
            async with self.lobby(mitu_api) as mitu:
                await mitu.receive_until("hello")
                await alex.send(type="invite", friend=friendship.pk)
                await mitu.receive_until("invite")
                await sync_to_async(self.allow_notifications)(alex_api, "laptop")
                await alex.close()
                await mitu.send(type="accept", friend=friendship.pk)

                room = await mitu.receive_until("room")
                assert room["notified"] is True
                assert push_service.sent[-1]["title"] == "Mitu is ready to chat"
                assert push_service.sent[-1]["ttl"] == 120
                async with self.chat(mitu_api, room["id"]) as chat:
                    assert (await chat.receive_until("hello"))["away"] is True
                    async with self.lobby(alex_api) as back:
                        hello = await back.receive_until("hello")
                        assert hello["room"]["id"] == room["id"]
                    await chat.send(type="end")
                    await chat.receive_until("ended")

            async with self.lobby(alex_api) as alex:
                async with self.lobby(mitu_api) as mitu:
                    await alex.receive_until("presence")
                    await alex.send(type="invite", friend=friendship.pk)
                    await mitu.receive_until("invite")
                    await sync_to_async(alex_api.delete)(self.PUSH_DEVICE_URL)
                    await alex.close()
                    await mitu.send(type="accept", friend=friendship.pk)
                    assert "not here" in (await mitu.receive_until("error"))["message"]

        async with self.lobby(alex_api) as alex:
            await alex.receive_until("hello")
            notified = ChatKeys.notified(friendship.pk, friendship.requester_id)
            await RedisConnection.get().delete(notified)
            push_service.status = 410
            await alex.send(type="invite", friend=friendship.pk)
            await alex.receive_until("request_left")
            assert await ChatRequest.objects.filter(sender=friendship.requester).aexists()

        # Before a request is accepted the answer is always the same, and one of them notifies.
        mitu = friendship.addressee
        push_service.status = 201
        push_service.sent.clear()
        await sync_to_async(self.allow_notifications)(mitu_api)
        for _ in range(2):
            request = await sync_to_async(FriendshipFactory)(addressee=mitu, status="PENDING")
            stranger_api = await sync_to_async(self.client_for)(request.requester)
            async with self.lobby(stranger_api) as stranger:
                await stranger.receive_until("hello")
                await stranger.send(type="invite", friend=request.pk)
                assert (await stranger.receive_until("invite_sent"))["expires_in"] == 600
                await self.pushed(push_service)
                await stranger.send(type="cancel", friend=request.pk)
                await stranger.receive_until("invite_closed")
                await Block.objects.aget_or_create(blocker=mitu, blocked=request.requester)
                await stranger.send(type="invite", friend=request.pk)
                assert (await stranger.receive_until("invite_sent"))["expires_in"] == 600
                async with self.lobby(mitu_api) as lobby:
                    assert (await lobby.receive_until("hello"))["invites"] == []
        assert len(push_service.sent) == 1

    async def test_one_chat_at_a_time(self, mitu, alex_api, mitu_api, friendship):
        rafi_friendship = await sync_to_async(FriendshipFactory)(addressee=mitu)
        rafi_api = await sync_to_async(self.client_for)(rafi_friendship.requester)
        async with (
            self.live_chat(alex_api, mitu_api, friendship),
            self.lobby(mitu_api) as mitu_lobby,
            self.lobby(rafi_api) as rafi,
        ):
            await rafi.receive_until("hello")
            await rafi.send(type="invite", friend=rafi_friendship.pk)

            await rafi.receive_until("request_left")

            # Someone not accepted yet must not learn that, and the chat is not disturbed.
            await Friendship.objects.filter(pk=rafi_friendship.pk).aupdate(status="PENDING")
            await rafi.send(type="invite", friend=rafi_friendship.pk)
            assert (await rafi.receive_until("invite_sent"))["expires_in"] == 600
            await mitu_lobby.send(type="ping")
            while (frame := await mitu_lobby.receive())["type"] != "pong":
                assert frame["type"] != "invite"
