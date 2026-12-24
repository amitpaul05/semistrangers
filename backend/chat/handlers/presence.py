import asyncio

from django.conf import settings

from chat.exceptions import ChatError
from chat.serializers import BackgroundFrameSerializer, FriendFrameSerializer
from chat.services import ChatNotifier
from core.realtime import Groups

from .base import FrameHandler


class VisibilityHandler(FrameHandler):
    """Tells whether this tab is in view, which decides who needs a notification."""

    type = "background"
    serializer_class = BackgroundFrameSerializer

    async def handle(self, consumer, on) -> None:
        consumer.is_watching = not on
        await consumer.refresh()


class FriendFrameHandler(FrameHandler):
    """Frames about one friend, who is named by the id of the friendship."""

    NOT_FRIENDS_MESSAGE = "You're not friends any more."
    GONE_MESSAGE = "They're not here any more."

    serializer_class = FriendFrameSerializer

    async def handle(self, consumer, friend: int) -> None:
        friend_id = await consumer.friends.friend_id(friend)
        if friend_id is None:
            raise ChatError(self.NOT_FRIENDS_MESSAGE)
        await self.handle_friend(consumer, friend, friend_id)

    async def handle_friend(self, consumer, friendship_id: int, friend_id: int) -> None:
        raise NotImplementedError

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

        event = {"type": "room.opened", "room": room_id, "friend": friendship_id}
        # Only the tabs that took part open the chat; the others just drop the invite.
        inviter_tab = await consumer.presence.live_channel(friend_id, inviter_channel)
        await consumer.channel_layer.send(inviter_tab, event)
        await cls.close_invite(consumer, friendship_id, friend_id, "accepted")
        await consumer.room_opened({**event, "notified": notified})

    @staticmethod
    async def _is_here(consumer, friend_id: int) -> bool:
        if await consumer.presence.is_online(friend_id):
            return True
        # They may just be refreshing the page.
        await asyncio.sleep(settings.PRESENCE_OFFLINE_GRACE_SECONDS)
        return await consumer.presence.is_online(friend_id)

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

    OFFLINE_MESSAGE = "They just went offline."
    PENDING_MESSAGE = "You already asked. Give them a moment."
    NOTIFIED_MESSAGE = "They already got a notification. Try again in a few minutes."
    UNREACHABLE_MESSAGE = "They can't be notified right now."

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        # Both asked at the same time: that already is a yes from each side.
        if await consumer.invites.seconds_left(friendship_id, inviter_id=friend_id):
            await self.open_room(consumer, friendship_id, friend_id)
            return
        if await consumer.invites.seconds_left(friendship_id, inviter_id=consumer.user.pk):
            raise ChatError(self.PENDING_MESSAGE)
        for user_id in (consumer.user.pk, friend_id):
            if await consumer.rooms.active_for(user_id):
                raise ChatError(consumer.rooms.BUSY_MESSAGE)

        seconds = await self._create_invite(consumer, friendship_id, friend_id)
        await consumer.channel_layer.group_send(
            Groups.lobby(friend_id),
            {"type": "invite.received", "friend": friendship_id, "expires_in": seconds},
        )
        await consumer.send_json(
            {"type": "invite_sent", "friend": friendship_id, "expires_in": seconds}
        )

    async def _create_invite(self, consumer, friendship_id: int, friend_id: int) -> int:
        """Returns how long it waits: longer for someone who only gets a notification."""
        is_online = await consumer.presence.is_online(friend_id)
        problem = None
        if not await consumer.presence.is_watching(friend_id):
            problem = await self._notify(consumer, friendship_id, friend_id)
            if problem is None:
                return settings.CHAT_AWAY_INVITE_SECONDS
        # A tab in the background still shows the invite, so an online friend can answer.
        if not is_online:
            raise ChatError(problem or self.OFFLINE_MESSAGE)
        await self._save(consumer, friendship_id, settings.CHAT_INVITE_SECONDS)
        return settings.CHAT_INVITE_SECONDS

    async def _notify(self, consumer, friendship_id: int, friend_id: int) -> str | None:
        """Create the invite and send the notification, or return what went wrong."""
        notifier = ChatNotifier(friendship_id, recipient_id=friend_id)
        inviter_id = consumer.user.pk
        if not await notifier.can_reach():
            return self.OFFLINE_MESSAGE
        if not await consumer.invites.claim_notification(friendship_id, inviter_id):
            return self.NOTIFIED_MESSAGE
        # The invite comes first: a quick friend may open the notification right away.
        await self._save(consumer, friendship_id, settings.CHAT_AWAY_INVITE_SECONDS)
        if await notifier.wants_to_chat():
            return None
        await consumer.invites.withdraw(friendship_id, inviter_id)
        await consumer.invites.release_notification(friendship_id, inviter_id)
        return self.UNREACHABLE_MESSAGE

    async def _save(self, consumer, friendship_id: int, seconds: int) -> None:
        if not await consumer.invites.create(
            friendship_id, consumer.user.pk, consumer.channel_name, seconds
        ):
            raise ChatError(self.PENDING_MESSAGE)


class AcceptHandler(FriendFrameHandler):
    type = "accept"

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        await self.open_room(consumer, friendship_id, friend_id)


class DeclineHandler(FriendFrameHandler):
    type = "decline"

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        if await consumer.invites.withdraw(friendship_id, inviter_id=friend_id):
            await self.close_invite(consumer, friendship_id, friend_id, "declined")


class CancelHandler(FriendFrameHandler):
    type = "cancel"

    async def handle_friend(self, consumer, friendship_id, friend_id) -> None:
        if await consumer.invites.withdraw(friendship_id, inviter_id=consumer.user.pk):
            await self.close_invite(consumer, friendship_id, friend_id, "cancelled")
