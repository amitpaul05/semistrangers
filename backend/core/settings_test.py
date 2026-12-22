import os

# Tests flush Redis, so they must never share a database with live rooms.
os.environ["REDIS_URL"] = os.environ["REDIS_URL"].rsplit("/", 1)[0] + "/14"
os.environ["CACHE_REDIS_URL"] = os.environ["CACHE_REDIS_URL"].rsplit("/", 1)[0] + "/15"

from .settings import *  # noqa: E402, F403

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
PRESENCE_OFFLINE_GRACE_SECONDS = 0
