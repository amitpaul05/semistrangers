from base64 import urlsafe_b64decode
from urllib.parse import urlsplit

from cryptography.hazmat.primitives.asymmetric import ec
from rest_framework import serializers

from .keys import PushKeys


class PushDeviceSerializer(serializers.Serializer):
    """What a browser hands out when its owner allows notifications."""

    # Our server sends requests to this address, so it must not be just any address.
    PUSH_SERVICES = (
        "fcm.googleapis.com",
        "updates.push.services.mozilla.com",
        ".push.apple.com",
        ".notify.windows.com",
    )
    AUTH_BYTES = 16

    endpoint = serializers.URLField(max_length=1000)
    p256dh = serializers.CharField(max_length=100)
    auth = serializers.CharField(max_length=40)

    def validate_endpoint(self, value):
        address = urlsplit(value)
        host = address.hostname or ""
        known = any(
            host.endswith(service) if service.startswith(".") else host == service
            for service in self.PUSH_SERVICES
        )
        if address.scheme != "https" or address.netloc != host or not known:
            raise serializers.ValidationError("This browser's push service isn't supported.")
        return value

    def validate_p256dh(self, value):
        try:
            ec.EllipticCurvePublicKey.from_encoded_point(PushKeys.CURVE, self._decode(value))
        except ValueError as exc:
            raise serializers.ValidationError("Not a valid key.") from exc
        return value

    def validate_auth(self, value):
        try:
            valid = len(self._decode(value)) == self.AUTH_BYTES
        except ValueError:
            valid = False
        if not valid:
            raise serializers.ValidationError("Not a valid key.")
        return value

    @staticmethod
    def _decode(value: str) -> bytes:
        return urlsafe_b64decode(value + "=" * (-len(value) % 4))
