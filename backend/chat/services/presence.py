import time
from collections.abc import Iterable

from channels.db import database_sync_to_async
from django.conf import settings
from django.utils import timezone

from accounts.models import User
from chat.redis import ChatKeys, RedisConnection


class PresenceService:
    """Someone is online while at least one of their tabs is in view.

    Phones keep pages connected in the background, so a connection alone says little.
    Tabs carry their own expiry, so a crashed server cannot leave anyone online forever.
    """

    def __init__(self):
        self.redis = RedisConnection.get()

    async def connect(self, user_id: int, channel: str, watching: bool = True) -> None:
        connected, visible = ChatKeys.presence(user_id), ChatKeys.watching(user_id)
        now = time.time()
        async with self.redis.pipeline() as pipe:
            for key in (connected, visible):
                pipe.zremrangebyscore(key, "-inf", now)
                pipe.zadd(key, {channel: now + settings.PRESENCE_TTL_SECONDS})
                pipe.expire(key, settings.PRESENCE_TTL_SECONDS)
            if not watching:
                pipe.zrem(visible, channel)
            await pipe.execute()

    async def disconnect(self, user_id: int, channel: str) -> None:
        async with self.redis.pipeline() as pipe:
            pipe.zrem(ChatKeys.presence(user_id), channel)
            pipe.zrem(ChatKeys.watching(user_id), channel)
            await pipe.execute()

    async def is_online(self, user_id: int) -> bool:
        return user_id in await self.online_among([user_id])

    async def is_connected(self, user_id: int) -> bool:
        """Also true on a locked phone or behind another tab."""
        return bool(
            await self.redis.zcount(ChatKeys.presence(user_id), time.time(), "+inf")
        )

    async def online_among(self, user_ids: Iterable[int]) -> set[int]:
        user_ids = list(user_ids)
        if not user_ids:
            return set()
        async with self.redis.pipeline(transaction=False) as pipe:
            for user_id in user_ids:
                pipe.zcount(ChatKeys.watching(user_id), time.time(), "+inf")
            counts = await pipe.execute()
        return {user_id for user_id, count in zip(user_ids, counts) if count}

    @database_sync_to_async
    def record_last_online(self, user_id: int) -> str:
        """Kept in Postgres, because Redis forgets everything on a restart."""
        now = timezone.now()
        User.objects.filter(pk=user_id).update(last_online=now)
        return now.isoformat()

    async def live_channel(self, user_id: int, preferred: str) -> str:
        """The preferred tab, or the newest one when that tab has since been closed."""
        channels = await self.redis.zrangebyscore(
            ChatKeys.presence(user_id), time.time(), "+inf"
        )
        return preferred if preferred in channels or not channels else channels[-1]
