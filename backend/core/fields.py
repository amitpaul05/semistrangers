from dataclasses import dataclass

from django.db import models
from django.db.models.lookups import Exact, In, IsNull
from django.db.models.query_utils import DeferredAttribute

from .crypto import PersonalDataCipher, SearchableDataCipher


@dataclass(frozen=True)
class EncryptedText:
    """Prints as the encrypted text, so forgetting `decrypt()` never reveals anything.

    Not a `str` on purpose: changing it by accident fails instead of damaging the value.
    """

    ciphertext: str
    field: "EncryptedCharField"

    def decrypt(self) -> str:
        return self.field.cipher().decrypt(self.ciphertext) if self.ciphertext else ""

    def __str__(self):
        return self.ciphertext

    def __bool__(self):
        return bool(self.ciphertext)


class EncryptedAttribute(DeferredAttribute):
    """Encrypts on assignment, so an unsaved value is as safe as a loaded one."""

    def __set__(self, instance, value):
        instance.__dict__[self.field.attname] = self.field.protect(value)


class EncryptedCharField(models.CharField):
    """Encrypted in the database and in Python; only `decrypt()` makes it readable.

    It cannot be searched.

    `max_length` limits the readable text; the encrypted one is longer.
    """

    cipher_class = PersonalDataCipher
    descriptor_class = EncryptedAttribute
    lookups = {"isnull": IsNull}

    def db_type(self, connection):
        return "text"

    def cast_db_type(self, connection):
        return "text"

    def cipher(self, secret_key: str | None = None) -> PersonalDataCipher:
        return self.cipher_class(self.name, secret_key)

    def protect(self, value: str | EncryptedText | None) -> EncryptedText | None:
        if isinstance(value, EncryptedText):
            if value.field.name == self.name:
                return value
            # Each column has its own encryption.
            value = value.decrypt()
        if value is None:
            return None
        return EncryptedText(self.cipher().encrypt(value) if value else "", self)

    def clean(self, value, model_instance):
        if isinstance(value, EncryptedText):
            value = value.decrypt()
        return super().clean(value, model_instance)

    def get_prep_value(self, value):
        if not isinstance(value, EncryptedText):
            value = super().get_prep_value(value)
        protected = self.protect(value)
        return None if protected is None else protected.ciphertext

    def from_db_value(self, value, expression, connection):
        return None if value is None else EncryptedText(value, self)

    def value_to_string(self, obj):
        # loaddata would encrypt the encrypted text a second time.
        raise TypeError(f"{self.name} is encrypted. Use pg_dump instead of dumpdata.")

    def get_lookup(self, lookup_name):
        return self.lookups.get(lookup_name)


class SearchableEncryptedCharField(EncryptedCharField):
    """Can be unique and found by its full value, but not by a part of it."""

    cipher_class = SearchableDataCipher
    # Django's own user form checks for duplicates with iexact.
    lookups = {**EncryptedCharField.lookups, "exact": Exact, "iexact": Exact, "in": In}
