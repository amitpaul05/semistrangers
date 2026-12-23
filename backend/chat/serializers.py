from django.conf import settings
from django.db import models
from rest_framework import serializers


class Reaction(models.TextChoices):
    HEART = "heart"
    LAUGH = "laugh"
    WOW = "wow"
    SAD = "sad"
    THUMBS_UP = "thumbs_up"
    FIRE = "fire"


class MessageIdField(serializers.UUIDField):
    """Kept as text: ids are only compared and echoed back."""

    def to_internal_value(self, data):
        return str(super().to_internal_value(data))


class EmptyFrameSerializer(serializers.Serializer):
    pass


class FriendFrameSerializer(serializers.Serializer):
    friend = serializers.IntegerField(min_value=1)


class MessageFrameSerializer(serializers.Serializer):
    id = MessageIdField()
    text = serializers.CharField(max_length=settings.CHAT_MESSAGE_MAX_LENGTH)
    reply_to = MessageIdField(allow_null=True, default=None)


class SeenFrameSerializer(serializers.Serializer):
    id = MessageIdField()


class ReactionFrameSerializer(serializers.Serializer):
    id = MessageIdField()
    reaction = serializers.ChoiceField(choices=Reaction.choices, allow_blank=True)


class BackgroundFrameSerializer(serializers.Serializer):
    on = serializers.BooleanField()
