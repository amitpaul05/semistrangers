from django.conf import settings
from django.db import models

from core.fields import EncryptedCharField, SearchableEncryptedCharField


class PushDevice(models.Model):
    """One browser whose owner allowed notifications."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="push_devices"
    )
    # Anyone who has these three can send this browser notifications.
    endpoint = SearchableEncryptedCharField(max_length=1000, unique=True)
    p256dh = EncryptedCharField(max_length=100)
    auth = EncryptedCharField(max_length=40)
    session_hash = models.CharField(max_length=40, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"Device of {self.user}"
