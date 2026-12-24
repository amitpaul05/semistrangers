from channels.db import database_sync_to_async
from django.conf import settings

from friends.models import Friendship
from notifications.sender import PushSender


class ChatNotifier:
    """Notifications about one friendship, for the person who is not looking."""

    def __init__(self, friendship_id: int, recipient_id: int):
        self.friendship_id = friendship_id
        self.recipient_id = recipient_id
        self.sender = PushSender(recipient_id)

    async def can_reach(self) -> bool:
        return await self.sender.has_devices()

    async def wants_to_chat(self) -> bool:
        seconds = settings.CHAT_AWAY_INVITE_SECONDS
        return await self._send(
            "{name} wants to chat", f"You have {seconds // 60} minutes to answer.", seconds
        )

    async def is_ready(self) -> bool:
        seconds = settings.CHAT_NOTIFIED_GRACE_SECONDS
        return await self._send(
            "{name} is ready to chat", f"You have {seconds // 60} minutes to join.", seconds
        )

    async def cannot_chat(self) -> bool:
        return await self._send(
            "{name} can't chat right now", "Maybe later.", settings.CHAT_ANSWER_SECONDS
        )

    async def _send(self, title: str, body: str, seconds: int) -> bool:
        payload = {
            "title": title.format(name=await self._friend_name()),
            "body": body,
            "friend": self.friendship_id,
        }
        return await self.sender.send(payload, seconds)

    @database_sync_to_async
    def _friend_name(self) -> str:
        friendship = Friendship.objects.select_related("requester", "addressee").get(
            pk=self.friendship_id
        )
        return friendship.name_for(self.recipient_id)
