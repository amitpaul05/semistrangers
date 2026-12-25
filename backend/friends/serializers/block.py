from rest_framework import serializers

from core.serializers import DecryptedCharField
from friends.models import Block


class BlockSerializer(serializers.ModelSerializer):
    display_name = DecryptedCharField(source="blocked.display_name")
    friend_code = serializers.CharField(source="blocked.friend_code", read_only=True)

    class Meta:
        model = Block
        fields = ("id", "display_name", "friend_code")
        read_only_fields = fields
