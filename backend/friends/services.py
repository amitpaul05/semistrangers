from django.db import IntegrityError, transaction

from accounts.codes import FriendCode
from accounts.models import User

from .models import Block, Friendship


class FriendshipError(Exception):
    """Carries a message that is safe to show to the user."""


class FriendshipService:
    UNKNOWN_CODE_MESSAGE = "No one has that code. Check it and try again."
    OWN_CODE_MESSAGE = "That's your own code. Share it with someone else."
    ALREADY_FRIENDS_MESSAGE = "You're already friends."
    ALREADY_SENT_MESSAGE = "You already sent them a request."
    BLOCKED_MESSAGE = "You blocked this person. Unblock them first."

    def __init__(self, user):
        self.user = user

    def send_request(self, friend_code: str) -> Friendship:
        """Create a request, or accept the one the other person already sent."""
        addressee = User.objects.filter(
            friend_code=FriendCode.normalize(friend_code), is_active=True
        ).first()
        if addressee is None:
            raise FriendshipError(self.UNKNOWN_CODE_MESSAGE)
        if addressee == self.user:
            raise FriendshipError(self.OWN_CODE_MESSAGE)
        if Block.objects.filter(blocker=self.user, blocked=addressee).exists():
            raise FriendshipError(self.BLOCKED_MESSAGE)

        try:
            with transaction.atomic():
                return Friendship.objects.create(requester=self.user, addressee=addressee)
        except IntegrityError:
            existing = Friendship.objects.between(self.user, addressee).first()
            return self._resolve_existing(existing, friend_code)

    def accept(self, friendship: Friendship) -> Friendship:
        friendship.status = Friendship.Status.ACCEPTED
        friendship.save(update_fields=["status"])
        return friendship

    def set_nickname(self, friendship: Friendship, nickname: str) -> Friendship:
        field = friendship.nickname_field(self.user)
        setattr(friendship, field, nickname)
        friendship.save(update_fields=[field])
        return friendship

    def remove(self, friendship: Friendship) -> None:
        """Unfriend, decline and cancel are the same thing: the pair has no row any more."""
        friendship.delete()

    @transaction.atomic
    def block(self, friendship: Friendship) -> Block:
        block, _ = Block.objects.get_or_create(
            blocker=self.user, blocked=friendship.other(self.user)
        )
        self.remove(friendship)
        return block

    def _resolve_existing(self, existing: Friendship | None, friend_code: str) -> Friendship:
        # The other person can withdraw their request between the insert and the lookup.
        if existing is None:
            return self.send_request(friend_code)
        if existing.status == Friendship.Status.ACCEPTED:
            raise FriendshipError(self.ALREADY_FRIENDS_MESSAGE)
        if existing.requester_id == self.user.pk:
            raise FriendshipError(self.ALREADY_SENT_MESSAGE)
        return self.accept(existing)
