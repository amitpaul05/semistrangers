import hashlib

from rest_framework.throttling import SimpleRateThrottle

from .models import User


class IPThrottle(SimpleRateThrottle):
    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


class UsernameThrottle(SimpleRateThrottle):
    """Stops one account being guessed from many addresses."""

    def get_cache_key(self, request, view):
        username = request.data.get("username")
        if not isinstance(username, str) or not username:
            return None
        normalized = User.objects.normalize_username(username)
        return self.cache_format % {
            "scope": self.scope,
            "ident": hashlib.sha256(normalized.encode()).hexdigest(),
        }


class SignUpIPThrottle(IPThrottle):
    scope = "signup_ip"


class GuestIPThrottle(IPThrottle):
    """Also keeps friend codes from being guessed. Many phones can share one address."""

    scope = "guest_ip"


class LoginIPThrottle(IPThrottle):
    scope = "login_ip"


class LoginUsernameThrottle(UsernameThrottle):
    scope = "login_username"


class RecoverIPThrottle(IPThrottle):
    scope = "recover_ip"


class RecoverUsernameThrottle(UsernameThrottle):
    scope = "recover_username"
