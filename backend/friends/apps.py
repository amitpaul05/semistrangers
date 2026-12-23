from django.apps import AppConfig


class FriendsConfig(AppConfig):
    name = "friends"

    def ready(self):
        from .signals import FriendshipSocketSignals

        FriendshipSocketSignals.connect()
