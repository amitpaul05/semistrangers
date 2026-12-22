import hashlib

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction


class Groups:
    """Names of the channel layer groups that sockets subscribe to."""

    @staticmethod
    def account(user_id: int) -> str:
        """Every socket of a user, for events about the login itself."""
        return f"account.{user_id}"

    @staticmethod
    def lobby(user_id: int) -> str:
        """Only the presence sockets of a user, one per open tab."""
        return f"lobby.{user_id}"

    @staticmethod
    def session(session_key: str) -> str:
        return f"session.{hashlib.sha256(session_key.encode()).hexdigest()}"

    @staticmethod
    def friendship(friendship_id: int) -> str:
        return f"friendship.{friendship_id}"

    @staticmethod
    def room(room_id: str) -> str:
        return f"room.{room_id}"


class SocketNotifier:
    """Lets synchronous code reach open sockets once its transaction has committed."""

    @classmethod
    def revoke_user(cls, user_id: int) -> None:
        cls._send(Groups.account(user_id), {"type": "session.revoked"})

    @classmethod
    def revoke_session(cls, session_key: str) -> None:
        cls._send(Groups.session(session_key), {"type": "session.revoked"})

    @classmethod
    def friends_changed(cls, *user_ids: int) -> None:
        for user_id in user_ids:
            cls._send(Groups.lobby(user_id), {"type": "friends.changed"})

    @classmethod
    def friendship_ended(cls, friendship_id: int) -> None:
        cls._send(Groups.friendship(friendship_id), {"type": "friendship.ended"})

    @staticmethod
    def _send(group: str, event: dict) -> None:
        transaction.on_commit(
            lambda: async_to_sync(get_channel_layer().group_send)(group, event)
        )
