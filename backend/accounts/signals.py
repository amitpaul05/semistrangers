from django.db.models.signals import post_delete, post_save

from core.realtime import SocketNotifier
from notifications.services import PushDeviceService

from .models import User


class UserSocketSignals:
    """Closes open sockets and stops notifications when an account stops being usable by whoever holds them.

    Listening to the model covers the API, the admin, the shell and `changepassword`.
    """

    @classmethod
    def connect(cls) -> None:
        post_save.connect(cls.on_save, sender=User)
        post_delete.connect(cls.on_delete, sender=User)

    @staticmethod
    def on_save(instance, created, **kwargs) -> None:
        password_changed = instance._password is not None
        if not created and (password_changed or not instance.is_active):
            SocketNotifier.revoke_user(instance.pk)
            PushDeviceService(instance).remove_all()

    @staticmethod
    def on_delete(instance, **kwargs) -> None:
        SocketNotifier.revoke_user(instance.pk)
