import asyncio
import json
import uuid

import pytest
import redis
from asgiref.sync import sync_to_async
from django.conf import settings as django_settings

from accounts.tests.factories import UserFactory

from .base import ChatTestCase


class RoomInspector:
    """Looks straight into Redis to prove what is and is not left behind."""

    @staticmethod
    def keys() -> list[bytes]:
        with redis.Redis.from_url(django_settings.REDIS_URL) as client:
            return [
                key
                for prefix in ("room", "active", "invite")
                for key in client.keys(f"chat:{prefix}:*")
            ]


@pytest.mark.django_db(transaction=True)
class TestMessages(ChatTestCase):
    async def test_a_chat_from_first_message_to_nothing_left(
        self, alex_api, mitu_api, friendship
    ):
        async with self.live_chat(alex_api, mitu_api, friendship) as (room_id, alex, mitu):
            first, answer = str(uuid.uuid4()), str(uuid.uuid4())

            await alex.send(type="message", id=first, text="  hi <b>there</b> ")
            assert (await alex.receive_until("ack"))["id"] == first
            message = await mitu.receive_until("message")
            assert message["text"] == "hi <b>there</b>"

            await mitu.send(type="typing")
            await alex.receive_until("typing")
            await mitu.send(type="seen", id=first)
            assert (await alex.receive_until("seen"))["id"] == first

            await mitu.send(type="message", id=answer, text="hello", reply_to=first)
            assert (await alex.receive_until("message"))["reply_to"] == first
            await alex.send(type="reaction", id=answer, reaction="heart")
            assert (await mitu.receive_until("reaction"))["reaction"] == "heart"

            async with self.chat(mitu_api, room_id) as refreshed:
                assert await mitu.receive_until("replaced")
                hello = await refreshed.receive_until("hello")
                assert [(m["mine"], m["text"]) for m in hello["messages"]] == [
                    (False, "hi <b>there</b>"),
                    (True, "hello"),
                ]
                assert hello["messages"][1]["their_reaction"] == "heart"

                await alex.send(type="reaction", id=answer, reaction="")
                assert (await refreshed.receive_until("reaction"))["reaction"] == ""

                async with self.lobby(mitu_api) as other_tab:
                    assert (await other_tab.receive_until("hello"))["room"]["elsewhere"] is True

                    await alex.send(type="end")
                    assert (await alex.receive_until("ended"))["mine"] is True
                    ended = await refreshed.receive_until("ended")
                    assert (ended["mine"], ended["reason"]) == (False, "left")
                    assert (await other_tab.receive_until("room_closed"))["id"] == room_id

        assert await sync_to_async(RoomInspector.keys)() == []

    async def test_a_resent_message_is_confirmed_but_not_repeated(
        self, alex_api, mitu_api, friendship
    ):
        async with self.live_chat(alex_api, mitu_api, friendship) as (_, alex, mitu):
            message_id = str(uuid.uuid4())
            for _ in range(2):
                await alex.send(type="message", id=message_id, text="once")
                assert (await alex.receive_until("ack"))["id"] == message_id

            await mitu.receive_until("message")
            assert await mitu.is_silent()

            # The resend would count as a repeat, so this is the only chance to deliver it.
            await alex.vanish_before_the_reply(
                type="message", id=str(uuid.uuid4()), text="last words"
            )
            assert (await mitu.receive_until("message"))["text"] == "last words"

    async def test_only_the_newest_fifty_are_kept(
        self, alex_api, mitu_api, friendship, settings
    ):
        settings.CHAT_HISTORY_SIZE = 2
        async with self.live_chat(alex_api, mitu_api, friendship) as (room_id, alex, _):
            for text in ("one", "two", "three"):
                await alex.send(type="message", id=str(uuid.uuid4()), text=text)
                await alex.receive_until("ack")
            async with self.chat(mitu_api, room_id) as refreshed:
                hello = await refreshed.receive_until("hello")

            assert [message["text"] for message in hello["messages"]] == ["two", "three"]

    async def test_bad_frames_never_break_the_chat(self, alex_api, mitu_api, friendship):
        async with self.live_chat(alex_api, mitu_api, friendship) as (_, alex, mitu):
            message_id = str(uuid.uuid4())
            for frame in (
                {"type": "message", "id": message_id, "text": "x" * 501},
                {"type": "message", "id": message_id, "text": "   "},
                {"type": "message", "id": "nope", "text": "hi"},
                {"type": "reaction", "id": message_id, "reaction": "bomb"},
            ):
                await alex.send(**frame)
                assert await alex.receive_until("error")
            await alex.send(type="no_such_type")
            await alex.send(type={"a": 1})
            assert await mitu.is_silent()

            await alex.send_text(json.dumps("not an object"))
            assert await alex.receive() == {"closed": 4400}

    async def test_flooding_is_stopped(self, alex_api, mitu_api, friendship):
        async with self.live_chat(alex_api, mitu_api, friendship) as (_, alex, _mitu):
            for _ in range(41):
                await alex.send(type="ping")

            assert (await alex.receive_until("error"))["message"] == "Slow down a little."

    async def test_outsiders_cannot_enter(self, alex_api, mitu_api, friendship):
        outsider = await sync_to_async(lambda: self.client_for(UserFactory()))()
        async with self.live_chat(alex_api, mitu_api, friendship) as (room_id, alex, _):
            async with self.chat(outsider, room_id) as intruder:
                assert await intruder.receive() == {"closed": 4404}
            assert await alex.is_silent()


@pytest.mark.django_db(transaction=True)
class TestLeaving(ChatTestCase):
    @pytest.mark.parametrize(
        ("frames", "wait"),
        [
            ([], 120),
            ([{"type": "background", "on": True}], 600),
            ([{"type": "background", "on": True}, {"type": "background", "on": False}], 120),
            ([{"type": "background", "on": True}, {"type": "leaving"}], 10),
            ([{"type": "leaving"}, {"type": "background", "on": True}], 10),
        ],
    )
    async def test_the_wait_depends_on_how_someone_left(
        self, alex_api, mitu_api, friendship, frames, wait
    ):
        async with self.live_chat(alex_api, mitu_api, friendship) as (room_id, alex, mitu):
            for frame in frames:
                await mitu.send(**frame)
            await mitu.close()
            assert (await alex.receive_until("away"))["wait"] == wait

            async with self.lobby(mitu_api) as lobby:
                room = (await lobby.receive_until("hello"))["room"]
                assert room == {"id": room_id, "friend": friendship.pk, "elsewhere": False}
            async with self.chat(mitu_api, room_id) as returned:
                await returned.receive_until("hello")
                assert await alex.receive_until("back")

    async def test_the_chat_ends_when_the_wait_is_over(
        self, alex_api, mitu_api, friendship, settings
    ):
        settings.CHAT_LOST_GRACE_SECONDS = 1
        async with self.live_chat(alex_api, mitu_api, friendship) as (_, alex, mitu):
            await mitu.close()
            await alex.receive_until("away")

            assert (await alex.receive_until("ended"))["reason"] == "disconnected"
        assert await sync_to_async(RoomInspector.keys)() == []

    async def test_messages_expire_when_both_people_vanish(
        self, alex_api, mitu_api, friendship, settings
    ):
        settings.CHAT_LOST_GRACE_SECONDS = 1
        async with self.live_chat(alex_api, mitu_api, friendship) as (room_id, alex, mitu):
            await alex.send(type="message", id=str(uuid.uuid4()), text="anyone?")
            await alex.receive_until("ack")
            await mitu.close()
            await alex.close()
            await asyncio.sleep(2.2)

            assert await sync_to_async(RoomInspector.keys)() == []
            async with self.chat(alex_api, room_id) as late:
                assert await late.receive() == {"closed": 4404}

    @pytest.mark.parametrize("action", ["unfriend", "block", "delete_account"])
    async def test_ending_the_friendship_ends_the_chat(
        self, mitu, alex_api, mitu_api, friendship, action
    ):
        url = f"/backend/api/friends/{friendship.pk}/"
        actions = {
            "unfriend": lambda: mitu_api.delete(url),
            "block": lambda: mitu_api.post(f"{url}block/"),
            "delete_account": mitu.delete,
        }
        async with self.live_chat(alex_api, mitu_api, friendship) as (_, alex, mitu_chat):
            await sync_to_async(actions[action])()

            for chat in [alex] if action == "delete_account" else [alex, mitu_chat]:
                ended = await chat.receive_until("ended")
                assert (ended["mine"], ended["reason"]) == (False, "left")
        assert await sync_to_async(RoomInspector.keys)() == []
