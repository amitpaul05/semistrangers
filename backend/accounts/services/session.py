from django.contrib.auth import HASH_SESSION_KEY, login, logout

from accounts.models import User
from core.realtime import SocketNotifier
from notifications.services import PushDeviceService


class SessionService:
    BACKEND = "django.contrib.auth.backends.ModelBackend"

    def __init__(self, request):
        self.request = request

    def open(self, user: User) -> None:
        login(self.request, user, backend=self.BACKEND)

    def keep(self, user: User) -> None:
        """Stays logged in with a new password. Open sockets and devices know this session's key."""
        self.request.session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        self.request.session.save()

    def close(self) -> None:
        session_key = self.request.session.session_key
        logout(self.request)
        if session_key:
            SocketNotifier.revoke_session(session_key)
            PushDeviceService.remove_session(session_key)
