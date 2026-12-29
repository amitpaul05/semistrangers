from channels.db import database_sync_to_async

from friends.models import Block, Friendship
from friends.services import ChatRequestService, FriendshipService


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

    @database_sync_to_async
    def ask_to_chat(self, friendship_id: int) -> bool:
        return self._chat_requests.ask(Friendship.objects.get(pk=friendship_id))

    @database_sync_to_async
    def was_asked_to_chat(self, friendship_id: int) -> bool:
        return self._chat_requests.was_asked(Friendship.objects.get(pk=friendship_id))

    @database_sync_to_async
    def take_back_chat_request(self, friendship_id: int) -> None:
        self._chat_requests.take_back(Friendship.objects.get(pk=friendship_id))

    @database_sync_to_async
    def dismiss_chat_request(self, friendship_id: int) -> None:
        self._chat_requests.dismiss(Friendship.objects.get(pk=friendship_id))

    @database_sync_to_async
    def settle_chat_requests(self, friendship_id: int) -> None:
        self._chat_requests.settle(Friendship.objects.get(pk=friendship_id))

    @property
    def _chat_requests(self) -> ChatRequestService:
        return ChatRequestService(self.user)

    def _requests(self):
        return Friendship.objects.visible_to(self.user).filter(status=Friendship.Status.PENDING)

    def _by_id(self, friendships) -> dict[int, int]:
        return {friendship.pk: friendship.other_id(self.user.pk) for friendship in friendships}
