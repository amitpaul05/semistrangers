import asyncio
from weakref import WeakKeyDictionary

from django.conf import settings
from redis.asyncio import Redis


class RedisConnection:
    """Async connections belong to one event loop, so each loop gets its own pool."""

    _clients: WeakKeyDictionary = WeakKeyDictionary()

    @classmethod
    def get(cls) -> Redis:
        loop = asyncio.get_running_loop()
        if loop not in cls._clients:
            cls._clients[loop] = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        return cls._clients[loop]
