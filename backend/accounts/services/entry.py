from abc import ABC, abstractmethod
from dataclasses import dataclass

from django.contrib.auth import authenticate
from django.contrib.auth.hashers import check_password, make_password
from django.db import IntegrityError, transaction

from accounts.codes import RecoveryCode
from accounts.models import User
from friends.services import FriendshipError, FriendshipService

from .exceptions import AccountError
from .session import SessionService


@dataclass(frozen=True)
class EntryResult:
    user: User
    # Set only when a new code was issued: this is the one time it can be shown.
    recovery_code: str | None = None


class EntryStrategy(ABC):
    """One way of getting into an account. Every way ends with an open session."""

    def __init__(self, request):
        self.request = request

    @transaction.atomic
    def enter(self, **credentials) -> EntryResult:
        result = self.resolve(**credentials)
        self.open_session(result.user)
        return result

    def open_session(self, user: User) -> None:
        SessionService(self.request).open(user)

    @abstractmethod
    def resolve(self, **credentials) -> EntryResult:
        """Return the account these credentials open, or raise AccountError."""

    @staticmethod
    def issue_recovery_code(user: User) -> str:
        recovery_code = RecoveryCode.generate()
        user.recovery_code_hash = make_password(recovery_code)
        user.save(update_fields=["recovery_code_hash"])
        return recovery_code


class SignUpStrategy(EntryStrategy):
    TAKEN_MESSAGE = "That username is taken. Try another one."

    def resolve(self, username, display_name, password) -> EntryResult:
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username, password, display_name=display_name
                )
        except IntegrityError as exc:
            raise AccountError(self.TAKEN_MESSAGE) from exc
        return EntryResult(user, self.issue_recovery_code(user))


class GuestStrategy(EntryStrategy):
    """A friend's code and a name are enough to start. Nobody can log in to it later."""

    def resolve(self, friend_code, display_name) -> EntryResult:
        user = User.objects.create_guest(display_name)
        try:
            FriendshipService(user).send_request(friend_code)
        except FriendshipError as exc:
            raise AccountError(str(exc), field="friend_code") from exc
        return EntryResult(user)


class SaveGuestStrategy(EntryStrategy):
    """Turns the guest in this browser into an account that can log in anywhere."""

    NOT_A_GUEST_MESSAGE = "This account is already saved."

    def resolve(self, username, display_name, password) -> EntryResult:
        user = User.objects.select_for_update().get(pk=self.request.user.pk)
        if not user.is_guest:
            raise AccountError(self.NOT_A_GUEST_MESSAGE)
        user.username = username
        user.display_name = display_name
        user.is_guest = False
        # `set_password` would count as a password change and close the chat they are in.
        user.password = make_password(password)
        try:
            with transaction.atomic():
                user.save(update_fields=["username", "display_name", "is_guest", "password"])
        except IntegrityError as exc:
            raise AccountError(SignUpStrategy.TAKEN_MESSAGE, field="username") from exc
        return EntryResult(user, self.issue_recovery_code(user))

    def open_session(self, user: User) -> None:
        SessionService(self.request).keep(user)


class LoginStrategy(EntryStrategy):
    MISMATCH_MESSAGE = "That username and password don't match."

    def resolve(self, username, password) -> EntryResult:
        user = authenticate(self.request, username=username, password=password)
        if user is None:
            raise AccountError(self.MISMATCH_MESSAGE)
        return EntryResult(user)


class RecoveryStrategy(EntryStrategy):
    MISMATCH_MESSAGE = "That username and recovery code don't match."

    def resolve(self, username, recovery_code, new_password) -> EntryResult:
        user = (
            User.objects.select_for_update()
            .filter(username=User.objects.normalize_username(username), is_active=True)
            .first()
        )
        # Checking an unusable hash costs as much as a real one, so the response time
        # does not reveal whether the username exists.
        stored_hash = (user and user.recovery_code_hash) or make_password(None)
        if not check_password(RecoveryCode.normalize(recovery_code), stored_hash):
            raise AccountError(self.MISMATCH_MESSAGE)

        user.set_password(new_password)
        user.save(update_fields=["password"])
        return EntryResult(user, self.issue_recovery_code(user))
