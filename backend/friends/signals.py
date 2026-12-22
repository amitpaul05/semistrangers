from django.db.models.signals import post_delete, post_save

from core.realtime import SocketNotifier

from .models import Friendship


class FriendshipSocketSignals:
    """Keeps both friends' screens right, whichever entry point changed the row."""

    @classmethod
    def connect(cls) -> None:
        post_save.connect(cls.on_save, sender=Friendship)
        post_delete.connect(cls.on_delete, sender=Friendship)

    @staticmethod
    def on_save(instance, created, update_fields, **kwargs) -> None:
        # A nickname is private, so writing one must not nudge the other person's phone.
        if created or update_fields is None or "status" in update_fields:
            SocketNotifier.friends_changed(instance.requester_id, instance.addressee_id)

    @staticmethod
    def on_delete(instance, **kwargs) -> None:
        SocketNotifier.friends_changed(instance.requester_id, instance.addressee_id)
        SocketNotifier.friendship_ended(instance.pk)
