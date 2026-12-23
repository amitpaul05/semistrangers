from channels.db import database_sync_to_async

from friends.models import Friendship


class FriendDirectory:
    """Async view of a user's accepted friendships, as {friendship id: friend's id}."""

    def __init__(self, user):
        self.user = user

    @database_sync_to_async
    def all(self) -> dict[int, int]:
        friendships = Friendship.objects.accepted().involving(self.user)
        return {friendship.pk: friendship.other_id(self.user.pk) for friendship in friendships}

    @database_sync_to_async
    def friend_id(self, friendship_id: int) -> int | None:
        friendship = (
            Friendship.objects.accepted().involving(self.user).filter(pk=friendship_id).first()
        )
        return friendship and friendship.other_id(self.user.pk)
