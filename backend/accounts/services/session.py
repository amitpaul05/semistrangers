import time

from django.contrib.auth import HASH_SESSION_KEY, login, logout

from accounts.models import User
from core.realtime import SocketNotifier
from notifications.services import PushDeviceService


class SessionService:
    BACKEND = "django.contrib.auth.backends.ModelBackend"
    RENEWED_KEY = "renewed_at"
    RENEW_EVERY_SECONDS = 60 * 60 * 24

    def __init__(self, request):
        self.request = request

    def open(self, user: User) -> None:
        login(self.request, user, backend=self.BACKEND)
        self.renew()

    def renew(self) -> None:
        """Counts SESSION_COOKIE_AGE from the last visit, not from the login."""
        now = int(time.time())
        # Saving on every visit could undo what another request writes at the same moment.
        if now - self.request.session.get(self.RENEWED_KEY, 0) >= self.RENEW_EVERY_SECONDS:
            self.request.session[self.RENEWED_KEY] = now

    def keep(self, user: User) -> None:
        """Stays logged in with a new password. Open sockets and devices know this session's key."""
        self.request.session[HASH_SESSION_KEY] = user.get_session_auth_hash()
        self.request.session.save()

    def close(self) -> None:
        user_id = self.request.user.pk
        session_key = self.request.session.session_key
        logout(self.request)
        if session_key:
            SocketNotifier.revoke_session(session_key)
            PushDeviceService.remove_session(session_key)
        # Without a password nobody could open a guest's account again.
        User.objects.filter(pk=user_id, is_guest=True).delete()
