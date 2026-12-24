from django.conf import settings

from chat.redis import ChatKeys, RedisConnection


class InviteService:
    """An invite is one expiring key: the tab that should open the chat, and its full length."""

    def __init__(self):
        self.redis = RedisConnection.get()

    @staticmethod
    def channel_of(invite: str) -> str:
        return invite.partition(" ")[0]

    async def create(
        self, friendship_id: int, inviter_id: int, channel: str, seconds: int
    ) -> bool:
        created = await self.redis.set(
            ChatKeys.invite(friendship_id, inviter_id), f"{channel} {seconds}", nx=True, ex=seconds
        )
        return bool(created)

    async def seconds_left(self, friendship_id: int, inviter_id: int) -> int:
        return max(0, await self.redis.ttl(ChatKeys.invite(friendship_id, inviter_id)))

    async def withdraw(self, friendship_id: int, inviter_id: int) -> bool:
        return bool(await self.redis.delete(ChatKeys.invite(friendship_id, inviter_id)))

    async def claim_notification(self, friendship_id: int, inviter_id: int) -> bool:
        """False when this friend was notified a moment ago, whatever came of it."""
        claimed = await self.redis.set(
            ChatKeys.notified(friendship_id, inviter_id),
            1,
            nx=True,
            ex=settings.CHAT_AWAY_INVITE_SECONDS,
        )
        return bool(claimed)

    async def release_notification(self, friendship_id: int, inviter_id: int) -> None:
        await self.redis.delete(ChatKeys.notified(friendship_id, inviter_id))

    async def pending(self, user_id: int, friends: dict[int, int]) -> list[dict]:
        invites = []
        for friendship_id, friend_id in friends.items():
            for direction, inviter_id in (("incoming", friend_id), ("outgoing", user_id)):
                seconds = await self.seconds_left(friendship_id, inviter_id)
                if seconds:
                    invites.append(
                        {
                            "friend": friendship_id,
                            "direction": direction,
                            "expires_in": seconds,
                            "lasts": await self._full_length(friendship_id, inviter_id) or seconds,
                        }
                    )
        return invites

    async def _full_length(self, friendship_id: int, inviter_id: int) -> int:
        """0 when it ran out just now."""
        invite = await self.redis.get(ChatKeys.invite(friendship_id, inviter_id))
        return int((invite or "").partition(" ")[2] or 0)
