from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from .friendship import Friendship


class ChatRequestQuerySet(models.QuerySet):
    def expired(self):
        return self.filter(asked_at__lt=ChatRequest.oldest())


class ChatRequest(models.Model):
    """Someone asked to chat and had no answer yet. Who and when, never what they say."""

    friendship = models.ForeignKey(
        Friendship, on_delete=models.CASCADE, related_name="chat_requests"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_requests"
    )
    asked_at = models.DateTimeField(db_index=True)
    is_seen = models.BooleanField(default=False)

    objects = ChatRequestQuerySet.as_manager()

    class Meta:
        ordering = ("-asked_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("friendship", "sender"), name="one_chat_request_per_sender"
            )
        ]

    def __str__(self):
        return f"{self.sender} asked at {self.asked_at}"

    @staticmethod
    def oldest():
        return timezone.now() - timedelta(seconds=settings.CHAT_REQUEST_SECONDS)
