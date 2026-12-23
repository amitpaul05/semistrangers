from abc import ABC, abstractmethod

from django.conf import settings


class Absence(ABC):
    """Why someone dropped out, which decides how long the chat waits for them."""

    @property
    @abstractmethod
    def grace_seconds(self) -> int: ...


class ClosedTab(Absence):
    """Closed or refreshed: a refresh is back within seconds, a closed tab rarely is."""

    @property
    def grace_seconds(self) -> int:
        return settings.CHAT_CLOSED_GRACE_SECONDS


class LostConnection(Absence):
    @property
    def grace_seconds(self) -> int:
        return settings.CHAT_LOST_GRACE_SECONDS


class InBackground(Absence):
    """Phones cut the sockets of apps in the background, so this is not a real exit."""

    @property
    def grace_seconds(self) -> int:
        return settings.CHAT_BACKGROUND_GRACE_SECONDS
