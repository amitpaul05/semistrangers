from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = "accounts"

    def ready(self):
        from .signals import UserSocketSignals

        UserSocketSignals.connect()
