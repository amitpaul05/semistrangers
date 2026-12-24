from django.db import models
from django.db.models.lookups import Exact, In, IsNull

from .crypto import PersonalDataCipher, SearchableDataCipher


class EncryptedCharField(models.CharField):
    """Readable in Python, encrypted in the database. It cannot be searched.

    `max_length` limits the readable text; the encrypted one is longer.
    """

    cipher_class = PersonalDataCipher
    lookups = {"isnull": IsNull}

    def db_type(self, connection):
        return "text"

    def cast_db_type(self, connection):
        return "text"

    def cipher(self, secret_key: str | None = None) -> PersonalDataCipher:
        return self.cipher_class(self.name, secret_key)

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return self.cipher().encrypt(value) if value else value

    def from_db_value(self, value, expression, connection):
        return self.cipher().decrypt(value) if value else value

    def get_lookup(self, lookup_name):
        return self.lookups.get(lookup_name)


class SearchableEncryptedCharField(EncryptedCharField):
    """Can be unique and found by its full value, but not by a part of it."""

    cipher_class = SearchableDataCipher
    # Django's own user form checks for duplicates with iexact.
    lookups = {**EncryptedCharField.lookups, "exact": Exact, "iexact": Exact, "in": In}
