from django.contrib.auth import login, logout

from accounts.models import User
from core.realtime import SocketNotifier


class SessionService:
    BACKEND = "django.contrib.auth.backends.ModelBackend"

    def __init__(self, request):
        self.request = request

    def open(self, user: User) -> None:
        login(self.request, user, backend=self.BACKEND)

    def close(self) -> None:
        session_key = self.request.session.session_key
        logout(self.request)
        if session_key:
            SocketNotifier.revoke_session(session_key)
