from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    name = "notifications"

    def ready(self):
        from .signals import PushDeviceSignals

        PushDeviceSignals.connect()
