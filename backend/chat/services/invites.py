from django.conf import settings

from chat.redis import ChatKeys, RedisConnection


class InviteService:
    """An invite is one expiring key: the tab that should open the chat, and its full length.

    A second key outlives it, so whoever asked and left can see how it ended.
    """

    UNANSWERED = "unanswered"
    DECLINED = "declined"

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
        if created:
            # True from the moment the invite runs out, unless something else happens first.
            await self._remember(
                friendship_id, inviter_id, self.UNANSWERED, seconds + settings.CHAT_ANSWER_SECONDS
            )
        return bool(created)

    async def seconds_left(self, friendship_id: int, inviter_id: int) -> int:
        return max(0, await self.redis.ttl(ChatKeys.invite(friendship_id, inviter_id)))

    async def withdraw(self, friendship_id: int, inviter_id: int) -> bool:
        if not await self.redis.delete(ChatKeys.invite(friendship_id, inviter_id)):
            return False
        await self.forget_answer(friendship_id, inviter_id)
        return True

    async def decline(self, friendship_id: int, inviter_id: int) -> bool:
        if not await self.withdraw(friendship_id, inviter_id):
            return False
        await self._remember(
            friendship_id, inviter_id, self.DECLINED, settings.CHAT_ANSWER_SECONDS
        )
        return True

    async def forget_answer(self, friendship_id: int, inviter_id: int) -> None:
        await self.redis.delete(ChatKeys.answer(friendship_id, inviter_id))

    async def claim_notification(self, friendship_id: int, inviter_id: int) -> bool:
        """False when this friend was notified a moment ago, whatever came of it."""
        claimed = await self.redis.set(
            ChatKeys.notified(friendship_id, inviter_id),
            1,
            nx=True,
            ex=settings.CHAT_AWAY_INVITE_SECONDS,
        )
        return bool(claimed)

    async def claim_request_notification(
        self, friendship_id: int, inviter_id: int, recipient_id: int
    ) -> bool:
        """A new request is a new friendship, so these are also counted per recipient."""
        if not await self.claim_notification(friendship_id, inviter_id):
            return False
        claimed = await self.redis.set(
            ChatKeys.request_notified(recipient_id),
            1,
            nx=True,
            ex=settings.CHAT_REQUEST_NOTIFICATION_SECONDS,
        )
        if not claimed:
            await self.release_notification(friendship_id, inviter_id)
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

    async def answers(self, user_id: int, friends: dict[int, int]) -> list[dict]:
        """What became of the invites this user sent, once they are over."""
        answers = []
        for friendship_id in friends:
            key = ChatKeys.answer(friendship_id, user_id)
            reason = await self.redis.get(key)
            if not reason or await self.seconds_left(friendship_id, user_id):
                continue
            seconds = max(0, await self.redis.ttl(key))
            answers.append({"friend": friendship_id, "reason": reason, "expires_in": seconds})
        return answers

    async def _remember(
        self, friendship_id: int, inviter_id: int, reason: str, seconds: int
    ) -> None:
        await self.redis.set(ChatKeys.answer(friendship_id, inviter_id), reason, ex=seconds)

    async def _full_length(self, friendship_id: int, inviter_id: int) -> int:
        """0 when it ran out just now."""
        invite = await self.redis.get(ChatKeys.invite(friendship_id, inviter_id))
        return int((invite or "").partition(" ")[2] or 0)
