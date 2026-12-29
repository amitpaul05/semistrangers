import asyncio

from django.conf import settings

from chat.exceptions import ChatError
from chat.serializers import BackgroundFrameSerializer, FriendFrameSerializer
from chat.services import ChatNotifier
from core.realtime import Groups

from .base import FrameHandler


class VisibilityHandler(FrameHandler):
    """Tells whether this tab is in view, which is what being online means."""

    type = "background"
    serializer_class = BackgroundFrameSerializer

    async def handle(self, consumer, on) -> None:
        await consumer.set_watching(not on)


class FriendFrameHandler(FrameHandler):
    """Frames about one friend, who is named by the id of the friendship."""

    NOT_FRIENDS_MESSAGE = "You're not friends any more."
    GONE_MESSAGE = "They're not here any more."

    serializer_class = FriendFrameSerializer

    async def handle(self, consumer, friend: int) -> None:
        friend_id = await consumer.friends.friend_id(friend)
        if friend_id is not None:
            await self.handle_friend(consumer, friend, friend_id)
            return
        request = await consumer.friends.request(friend)
        if request is None:
            raise ChatError(self.NOT_FRIENDS_MESSAGE)
        await self.handle_request(consumer, request)

    async def handle_friend(self, consumer, friendship_id: int, friend_id: int) -> None:
        raise NotImplementedError

    async def handle_request(self, consumer, request) -> None:
        """They are not friends yet, so an answer must not tell who is around."""
        await self.handle_friend(consumer, request.pk, request.other_id(consumer.user.pk))

    @classmethod
    async def open_room(cls, consumer, friendship_id: int, friend_id: int) -> None:
        notifier = ChatNotifier(friendship_id, recipient_id=friend_id)
        is_watching = await consumer.presence.is_watching(friend_id)
        should_notify = not is_watching and await notifier.can_reach()
        if not should_notify and not await cls._is_here(consumer, friend_id):
            await cls._give_up(consumer, friendship_id, friend_id)

        room_id, inviter_channel = await consumer.rooms.open(
            friendship_id,
            inviter_id=friend_id,
            guest_id=consumer.user.pk,
            inviter_wait=(
                settings.CHAT_NOTIFIED_GRACE_SECONDS
                if should_notify
                else settings.CHAT_JOIN_GRACE_SECONDS
            ),
        )
        notified = should_notify and await notifier.is_ready()
        if should_notify and not notified and not await cls._is_here(consumer, friend_id):
            await consumer.rooms.end(room_id)
            await cls._give_up(consumer, friendship_id, friend_id)
        for user_id in (friend_id, consumer.user.pk):
            await consumer.invites.forget_answer(friendship_id, inviter_id=user_id)
        await consumer.friends.settle_chat_requests(friendship_id)

        event = {"type": "room.opened", "room": room_id, "friend": friendship_id}
        # Only the tabs that took part open the chat; the others just drop the invite.
        inviter_tab = await consumer.presence.live_channel(friend_id, inviter_channel)
        await consumer.channel_layer.send(inviter_tab, event)
        await cls.close_invite(consumer, friendship_id, friend_id, "accepted")
        await consumer.room_opened({**event, "notified": notified})

    @staticmethod
    async def _is_here(consumer, friend_id: int) -> bool:
        if await consumer.presence.is_connected(friend_id):
            return True
        # They may just be refreshing the page.
        await asyncio.sleep(settings.PRESENCE_OFFLINE_GRACE_SECONDS)
        return await consumer.presence.is_connected(friend_id)

    @classmethod
    async def _give_up(cls, consumer, friendship_id: int, friend_id: int) -> None:
        await consumer.invites.withdraw(friendship_id, inviter_id=friend_id)
        await cls.close_invite(consumer, friendship_id, friend_id, "gone")
        raise ChatError(cls.GONE_MESSAGE)

    @staticmethod
    async def close_invite(consumer, friendship_id: int, friend_id: int, reason: str) -> None:
        for user_id in (friend_id, consumer.user.pk):
            await consumer.channel_layer.group_send(
                Groups.lobby(user_id),
                {"type": "invite.closed", "friend": friendship_id, "reason": reason},
            )


class InviteHandler(FriendFrameHandler):
    type = "invite"

    PENDING_MESSAGE = "You already asked. Give them a moment."
    ACCEPT_FIRST_MESSAGE = "Accept their request first."

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        # Both asked at the same time: that already is a yes from each side.
        if await consumer.invites.seconds_left(friendship_id, inviter_id=friend_id):
            await self.open_room(consumer, friendship_id, friend_id)
            return
        if await consumer.invites.seconds_left(friendship_id, inviter_id=consumer.user.pk):
            raise ChatError(self.PENDING_MESSAGE)
        if await consumer.rooms.active_for(consumer.user.pk):
            raise ChatError(consumer.rooms.BUSY_MESSAGE)
        if await consumer.rooms.active_for(friend_id):
            await self._leave_request(consumer, friendship_id)
            return
        if await self._answers_earlier_request(consumer, friendship_id, friend_id):
            await self.open_room(consumer, friendship_id, friend_id)
            return

        notifier = ChatNotifier(friendship_id, recipient_id=friend_id)
        is_connected = await consumer.presence.is_connected(friend_id)
        should_notify = await notifier.can_reach() and await consumer.invites.claim_notification(
            friendship_id, consumer.user.pk
        )
        if not should_notify and not is_connected:
            await self._leave_request(consumer, friendship_id)
            return

        # The invite comes first: a friend who is here should not wait for the push service.
        await self._create_invite(
            consumer,
            friendship_id,
            friend_id,
            settings.CHAT_AWAY_INVITE_SECONDS if should_notify else settings.CHAT_INVITE_SECONDS,
        )
        if should_notify and not await notifier.wants_to_chat():
            await consumer.invites.release_notification(friendship_id, consumer.user.pk)
            if not is_connected:
                await self._stop_waiting(consumer, friendship_id, friend_id)

    async def handle_request(self, consumer, request) -> None:
        user_id, friend_id = consumer.user.pk, request.addressee_id
        if request.requester_id != user_id:
            raise ChatError(self.ACCEPT_FIRST_MESSAGE)
        if await consumer.invites.seconds_left(request.pk, inviter_id=user_id):
            raise ChatError(self.PENDING_MESSAGE)
        if await consumer.rooms.active_for(user_id):
            raise ChatError(consumer.rooms.BUSY_MESSAGE)

        # Offline, busy or blocked: whoever asks always sees the same.
        is_welcome = not (
            await consumer.friends.is_blocked_by(friend_id)
            or await consumer.rooms.active_for(friend_id)
        )
        await self._create_invite(
            consumer, request.pk, friend_id, settings.CHAT_AWAY_INVITE_SECONDS, is_welcome
        )
        notifier = ChatNotifier(request.pk, recipient_id=friend_id)
        if not is_welcome or not await notifier.can_reach():
            return
        if not await consumer.invites.claim_request_notification(request.pk, user_id, friend_id):
            return
        if not await notifier.wants_to_chat():
            await consumer.invites.release_notification(request.pk, user_id)

    async def _create_invite(
        self, consumer, friendship_id: int, friend_id: int, seconds: int, tell_friend: bool = True
    ) -> None:
        if not await consumer.invites.create(
            friendship_id, consumer.user.pk, consumer.channel_name, seconds
        ):
            raise ChatError(self.PENDING_MESSAGE)
        await consumer.friends.ask_to_chat(friendship_id)
        if tell_friend:
            await consumer.channel_layer.group_send(
                Groups.lobby(friend_id),
                {"type": "invite.received", "friend": friendship_id, "expires_in": seconds},
            )
        await consumer.send_json(
            {"type": "invite_sent", "friend": friendship_id, "expires_in": seconds}
        )

    async def _answers_earlier_request(
        self, consumer, friendship_id: int, friend_id: int
    ) -> bool:
        """They asked while this person was away, and are looking at the site right now."""
        if not await consumer.friends.was_asked_to_chat(friendship_id):
            return False
        if not await consumer.presence.is_watching(friend_id):
            return False
        channel = await consumer.presence.live_channel(friend_id, "")
        return await consumer.invites.create(
            friendship_id, friend_id, channel, settings.CHAT_INVITE_SECONDS
        )

    async def _leave_request(self, consumer, friendship_id: int) -> None:
        """Nobody can answer now, so it waits in their notifications."""
        if not await consumer.friends.ask_to_chat(friendship_id):
            raise ChatError(self.PENDING_MESSAGE)
        await consumer.send_json({"type": "request_left", "friend": friendship_id})

    async def _stop_waiting(self, consumer, friendship_id: int, friend_id: int) -> None:
        """No notification went out, unless they came and answered already."""
        if await consumer.invites.withdraw(friendship_id, consumer.user.pk):
            await self.close_invite(consumer, friendship_id, friend_id, "unreachable")
            await consumer.send_json({"type": "request_left", "friend": friendship_id})


class AcceptHandler(FriendFrameHandler):
    type = "accept"

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        await self.open_room(consumer, friendship_id, friend_id)

    async def handle_request(self, consumer, request) -> None:
        """One tap makes them friends and opens the chat."""
        if not await consumer.invites.seconds_left(request.pk, inviter_id=request.requester_id):
            raise ChatError(consumer.rooms.EXPIRED_MESSAGE)
        if request.requester_id == consumer.user.pk:
            raise ChatError(self.NOT_FRIENDS_MESSAGE)
        await consumer.friends.accept(request)
        await self.open_room(consumer, request.pk, request.requester_id)


class DeclineHandler(FriendFrameHandler):
    type = "decline"

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        if not await consumer.invites.decline(friendship_id, inviter_id=friend_id):
            return
        await consumer.friends.dismiss_chat_request(friendship_id)
        await self.close_invite(consumer, friendship_id, friend_id, "declined")
        if not await consumer.presence.is_watching(friend_id):
            await ChatNotifier(friendship_id, recipient_id=friend_id).cannot_chat()


class CancelHandler(FriendFrameHandler):
    type = "cancel"

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        await consumer.friends.take_back_chat_request(friendship_id)
        if await consumer.invites.withdraw(friendship_id, inviter_id=consumer.user.pk):
            await self.close_invite(consumer, friendship_id, friend_id, "cancelled")
