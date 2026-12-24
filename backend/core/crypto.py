import hashlib
import hmac
import os
from base64 import urlsafe_b64decode, urlsafe_b64encode

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESSIV
from django.conf import settings


class UnreadableDataError(Exception):
    """The value was encrypted with another SECRET_KEY, or damaged."""


class PersonalDataCipher:
    """Encrypts text with a key derived from SECRET_KEY.

    `purpose` ties a value to its column, so it cannot be moved to another one.
    """

    KEY_CONTEXT = b"semistranger.personal-data"
    NONCE_BYTES = 16

    def __init__(self, purpose: str, secret_key: str | None = None):
        key = (secret_key or settings.SECRET_KEY).encode()
        self.purpose = purpose.encode()
        self.aes = AESSIV(hmac.new(key, self.KEY_CONTEXT, hashlib.sha512).digest())

    def encrypt(self, text: str) -> str:
        nonce = self._new_nonce()
        ciphertext = self.aes.encrypt(text.encode(), [self.purpose, nonce])
        return urlsafe_b64encode(nonce + ciphertext).decode()

    def decrypt(self, value: str) -> str:
        try:
            raw = urlsafe_b64decode(value)
            nonce, ciphertext = raw[: self.NONCE_BYTES], raw[self.NONCE_BYTES :]
            return self.aes.decrypt(ciphertext, [self.purpose, nonce]).decode()
        except (InvalidTag, ValueError) as exc:
            raise UnreadableDataError(
                f"Cannot read an encrypted {self.purpose.decode()}. "
                "If SECRET_KEY changed, run rotate_secret_key."
            ) from exc

    def _new_nonce(self) -> bytes:
        return os.urandom(self.NONCE_BYTES)


class SearchableDataCipher(PersonalDataCipher):
    """The same text always gives the same result, so the database can look it up."""

    NONCE_BYTES = 0
