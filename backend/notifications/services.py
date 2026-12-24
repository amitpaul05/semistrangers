from django.db import transaction

from accounts.sessions import SessionStore

from .models import PushDevice


class PushDeviceService:
    """The only code that adds or removes devices."""

    MAX_DEVICES = 10

    def __init__(self, user):
        self.user = user

    @transaction.atomic
    def register(self, endpoint: str, p256dh: str, auth: str, session_key: str) -> PushDevice:
        """A browser belongs to whoever logged in there last."""
        device, _ = PushDevice.objects.update_or_create(
            endpoint=endpoint,
            defaults={
                "user": self.user,
                "p256dh": p256dh,
                "auth": auth,
                "session_hash": SessionStore.hash_key(session_key),
            },
        )
        oldest = PushDevice.objects.filter(user=self.user).exclude(pk=device.pk)
        extra = oldest.values_list("pk", flat=True)[self.MAX_DEVICES - 1 :]
        PushDevice.objects.filter(pk__in=list(extra)).delete()
        return device

    def remove_all(self) -> None:
        PushDevice.objects.filter(user=self.user).delete()

    @staticmethod
    def remove_session(session_key: str) -> None:
        PushDevice.objects.filter(session_hash=SessionStore.hash_key(session_key)).delete()
