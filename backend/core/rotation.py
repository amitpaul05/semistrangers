from typing import NamedTuple

from django.apps import apps
from django.db import transaction
from django.db.models import TextField, Value
from django.db.models.functions import Cast

from .crypto import UnreadableDataError
from .fields import EncryptedCharField


class RotationResult(NamedTuple):
    """Each entry names one saved value, like "user 14 display_name"."""

    rotated: list[str]
    current: list[str]
    unreadable: list[str]


class SecretKeyRotation:
    """Moves every encrypted value from the old SECRET_KEY to the current one."""

    def __init__(self, old_key: str):
        self.old_key = old_key

    @transaction.atomic
    def run(self) -> RotationResult:
        result = RotationResult(rotated=[], current=[], unreadable=[])
        for model in apps.get_models():
            for field in model._meta.local_fields:
                if isinstance(field, EncryptedCharField):
                    self._rotate_column(model, field, result)
        return result

    def _rotate_column(self, model, field, result: RotationResult) -> None:
        current, old = field.cipher(), field.cipher(self.old_key)
        rows = model._base_manager.order_by("pk").select_for_update()
        # Going through the field itself would decrypt with the current key and fail.
        saved_values = rows.values_list("pk", Cast(field.name, TextField()))
        for pk, saved in list(saved_values):
            if not saved:
                continue
            label = f"{model._meta.model_name} {pk} {field.name}"
            if self._is_readable(current, saved):
                result.current.append(label)
                continue
            try:
                text = old.decrypt(saved)
            except UnreadableDataError:
                result.unreadable.append(label)
                continue
            encrypted = Value(current.encrypt(text), output_field=TextField())
            model._base_manager.filter(pk=pk).update(**{field.name: encrypted})
            result.rotated.append(label)

    @staticmethod
    def _is_readable(cipher, saved: str) -> bool:
        try:
            cipher.decrypt(saved)
        except UnreadableDataError:
            return False
        return True
