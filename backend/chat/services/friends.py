from channels.db import database_sync_to_async

from friends.models import Block, Friendship
from friends.services import FriendshipService


class FriendDirectory:
    """Async view of a user's friendships, as {friendship id: the other person's id}."""

    def __init__(self, user):
        self.user = user

    @database_sync_to_async
    def all(self) -> dict[int, int]:
        return self._by_id(Friendship.objects.accepted().involving(self.user))

    @database_sync_to_async
    def requests(self) -> dict[int, int]:
        """Not accepted yet. Those from people this user blocked stay hidden."""
        return self._by_id(self._requests())

    @database_sync_to_async
    def friend_id(self, friendship_id: int) -> int | None:
        friendship = (
            Friendship.objects.accepted().involving(self.user).filter(pk=friendship_id).first()
        )
        return friendship and friendship.other_id(self.user.pk)

    @database_sync_to_async
    def request(self, friendship_id: int) -> Friendship | None:
        return self._requests().filter(pk=friendship_id).first()

    @database_sync_to_async
    def accept(self, request: Friendship) -> None:
        FriendshipService(self.user).accept(request)

    @database_sync_to_async
    def is_blocked_by(self, user_id: int) -> bool:
        return Block.objects.filter(blocker=user_id, blocked=self.user).exists()

    def _requests(self):
        return Friendship.objects.visible_to(self.user).filter(status=Friendship.Status.PENDING)

    def _by_id(self, friendships) -> dict[int, int]:
        return {friendship.pk: friendship.other_id(self.user.pk) for friendship in friendships}
