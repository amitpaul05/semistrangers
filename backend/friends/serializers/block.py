from rest_framework import serializers

from friends.models import Block


class BlockSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(source="blocked.display_name", read_only=True)
    friend_code = serializers.CharField(source="blocked.friend_code", read_only=True)

    class Meta:
        model = Block
        fields = ("id", "display_name", "friend_code")
        read_only_fields = fields
