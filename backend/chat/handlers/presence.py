from django.conf import settings

from chat.exceptions import ChatError
from chat.serializers import FriendFrameSerializer
from chat.services import ChatNotifier
from core.realtime import Groups

from .base import FrameHandler


class FriendFrameHandler(FrameHandler):
    """Frames about one friend, who is named by the id of the friendship."""

    NOT_FRIENDS_MESSAGE = "You're not friends any more."

    serializer_class = FriendFrameSerializer

    async def handle(self, consumer, friend: int) -> None:
        friend_id = await consumer.friends.friend_id(friend)
        if friend_id is None:
            raise ChatError(self.NOT_FRIENDS_MESSAGE)
        await self.handle_friend(consumer, friend, friend_id)

    async def handle_friend(self, consumer, friendship_id: int, friend_id: int) -> None:
        raise NotImplementedError

    @staticmethod
    async def open_room(consumer, friendship_id: int, friend_id: int) -> None:
        room_id, inviter_channel = await consumer.rooms.open(
            friendship_id, inviter_id=friend_id, guest_id=consumer.user.pk
        )
        event = {"type": "room.opened", "room": room_id, "friend": friendship_id}
        # Only the tabs that took part open the chat; the others just drop the invite.
        inviter_tab = await consumer.presence.live_channel(friend_id, inviter_channel)
        await consumer.channel_layer.send(inviter_tab, event)
        await FriendFrameHandler.close_invite(consumer, friendship_id, friend_id, "accepted")
        await consumer.room_opened(event)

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
        notifier = ChatNotifier(friendship_id, recipient_id=friend_id)
        is_away = not await consumer.presence.is_online(friend_id)
        if is_away and not await notifier.can_reach():
            raise ChatError(self.OFFLINE_MESSAGE)
        for user_id in (consumer.user.pk, friend_id):
            if await consumer.rooms.active_for(user_id):
                raise ChatError(consumer.rooms.BUSY_MESSAGE)

        seconds = settings.CHAT_AWAY_INVITE_SECONDS if is_away else settings.CHAT_INVITE_SECONDS
        if not await consumer.invites.create(
            friendship_id, consumer.user.pk, consumer.channel_name, seconds
        ):
            raise ChatError(self.PENDING_MESSAGE)
        if is_away:
            await self._notify(consumer, notifier, friendship_id)

        await consumer.channel_layer.group_send(
            Groups.lobby(friend_id),
            {"type": "invite.received", "friend": friendship_id, "expires_in": seconds},
        )
        await consumer.send_json(
            {"type": "invite_sent", "friend": friendship_id, "expires_in": seconds}
        )

    async def _notify(self, consumer, notifier: ChatNotifier, friendship_id: int) -> None:
        """An invite nobody hears about is worse than none, so it goes when this fails."""
        inviter_id = consumer.user.pk
        if not await consumer.invites.claim_notification(friendship_id, inviter_id):
            await consumer.invites.withdraw(friendship_id, inviter_id)
            raise ChatError(self.NOTIFIED_MESSAGE)
        if not await notifier.wants_to_chat():
            await consumer.invites.withdraw(friendship_id, inviter_id)
            await consumer.invites.release_notification(friendship_id, inviter_id)
            raise ChatError(self.UNREACHABLE_MESSAGE)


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
