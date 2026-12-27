from datetime import timedelta

from django.conf import settings
from django.db.models.functions import Coalesce
from django.utils import timezone

from accounts.models import User


class GuestCleanup:
    @staticmethod
    def run() -> int:
        """Their login has expired by then, so nobody could open these accounts again."""
        oldest = timezone.now() - timedelta(seconds=settings.SESSION_COOKIE_AGE)
        guests = User.objects.filter(is_guest=True).annotate(
            last_seen=Coalesce("last_online", "date_joined")
        )
        _, deleted = guests.filter(last_seen__lt=oldest).delete()
        return deleted.get(User._meta.label, 0)
