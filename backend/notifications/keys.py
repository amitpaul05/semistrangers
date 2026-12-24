import hashlib
import hmac
from base64 import urlsafe_b64encode

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.conf import settings


class PushKeys:
    """The key pair that proves to push services that a notification is ours.

    It comes from SECRET_KEY. After a new one, browsers register again on their next visit.
    """

    CONTEXT = b"semistranger.push-key"
    CURVE = ec.SECP256R1()
    CURVE_ORDER = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551

    @classmethod
    def private_key(cls) -> ec.EllipticCurvePrivateKey:
        digest = hmac.new(settings.SECRET_KEY.encode(), cls.CONTEXT, hashlib.sha512).digest()
        number = int.from_bytes(digest) % (cls.CURVE_ORDER - 1) + 1
        return ec.derive_private_key(number, cls.CURVE)

    @classmethod
    def public_key(cls) -> str:
        point = cls.private_key().public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
        )
        return urlsafe_b64encode(point).decode().rstrip("=")
