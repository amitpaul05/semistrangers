from django.db.models.signals import post_delete, post_save

from core.realtime import SocketNotifier
from friends.models import Friendship

from .models import PushDevice


class PushDeviceSignals:
    """Tells friends when someone becomes reachable, or stops being reachable."""

    @classmethod
    def connect(cls) -> None:
        post_save.connect(cls.on_save, sender=PushDevice)
        post_delete.connect(cls.on_delete, sender=PushDevice)

    @classmethod
    def on_save(cls, instance, created, **kwargs) -> None:
        if created and PushDevice.objects.filter(user=instance.user_id).count() == 1:
            cls._tell_friends(instance.user_id)

    @classmethod
    def on_delete(cls, instance, **kwargs) -> None:
        if not PushDevice.objects.filter(user=instance.user_id).exists():
            cls._tell_friends(instance.user_id)

    @staticmethod
    def _tell_friends(user_id: int) -> None:
        friendships = Friendship.objects.accepted().involving(user_id)
        SocketNotifier.friends_changed(
            *(friendship.other_id(user_id) for friendship in friendships)
        )
