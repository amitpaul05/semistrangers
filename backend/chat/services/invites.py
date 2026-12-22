from django.conf import settings

from chat.redis import ChatKeys, RedisConnection


class InviteService:
    """An invite is one expiring key holding the tab that should open the chat."""

    def __init__(self):
        self.redis = RedisConnection.get()

    async def create(self, friendship_id: int, inviter_id: int, channel: str) -> bool:
        created = await self.redis.set(
            ChatKeys.invite(friendship_id, inviter_id),
            channel,
            nx=True,
            ex=settings.CHAT_INVITE_SECONDS,
        )
        return bool(created)

    async def seconds_left(self, friendship_id: int, inviter_id: int) -> int:
        return max(0, await self.redis.ttl(ChatKeys.invite(friendship_id, inviter_id)))

    async def withdraw(self, friendship_id: int, inviter_id: int) -> bool:
        return bool(await self.redis.delete(ChatKeys.invite(friendship_id, inviter_id)))

    async def incoming(self, friends: dict[int, int]) -> list[dict]:
        invites = []
        for friendship_id, friend_id in friends.items():
            seconds = await self.seconds_left(friendship_id, friend_id)
            if seconds:
                invites.append({"friend": friendship_id, "expires_in": seconds})
        return invites
