from rest_framework import serializers


class DecryptedCharField(serializers.CharField):
    """Shows an encrypted model field readable. Without it the API returns the encrypted text."""

    def __init__(self, **kwargs):
        super().__init__(read_only=True, **kwargs)

    def to_representation(self, value):
        return value.decrypt()
