from .crypto import PersonalDataCipher


class ColumnEncryption:
    """Converts saved values inside a migration, while the columns are still plain text."""

    def __init__(self, app_label, model_name, field_names, cipher_class=PersonalDataCipher):
        self.app_label = app_label
        self.model_name = model_name
        self.ciphers = {name: cipher_class(name) for name in field_names}

    def apply(self, apps, schema_editor) -> None:
        self._convert(apps, lambda cipher, value: cipher.encrypt(value))

    def undo(self, apps, schema_editor) -> None:
        self._convert(apps, lambda cipher, value: cipher.decrypt(value))

    def _convert(self, apps, change) -> None:
        rows = apps.get_model(self.app_label, self.model_name).objects.order_by("pk")
        for row in rows.values("pk", *self.ciphers):
            changed = {
                name: change(cipher, row[name])
                for name, cipher in self.ciphers.items()
                if row[name]
            }
            if changed:
                rows.filter(pk=row["pk"]).update(**changed)
