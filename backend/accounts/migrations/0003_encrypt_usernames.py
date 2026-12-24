import django.core.validators
from django.db import migrations, models
from django.db.models import F, Value
from django.db.models.functions import Concat

import core.fields
from core.column_encryption import ColumnEncryption
from core.crypto import SearchableDataCipher

usernames = ColumnEncryption("accounts", "User", ["username"], SearchableDataCipher)


class AdminHistory:
    @staticmethod
    def remove_usernames(apps, schema_editor):
        """Entries about users, friendships and blocks were titled with usernames."""
        LogEntry = apps.get_model("admin", "LogEntry")
        for app_label, model in (
            ("accounts", "user"),
            ("friends", "friendship"),
            ("friends", "block"),
        ):
            LogEntry.objects.filter(
                content_type__app_label=app_label, content_type__model=model
            ).update(object_repr=Concat(Value(f"{model} "), F("object_id")))


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_hash_session_keys"),
        ("admin", "0003_logentry_add_action_flag_choices"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="username",
            field=models.TextField(unique=True),
        ),
        migrations.RunPython(usernames.apply, usernames.undo),
        migrations.AlterField(
            model_name="user",
            name="username",
            field=core.fields.SearchableEncryptedCharField(
                help_text="Private. Used only to log in and never shown to anyone else.",
                max_length=30,
                unique=True,
                validators=[
                    django.core.validators.RegexValidator(
                        "^[a-z0-9_]{3,30}$", "Use 3 to 30 letters, numbers or underscores."
                    )
                ],
            ),
        ),
        migrations.RunPython(AdminHistory.remove_usernames, migrations.RunPython.noop),
    ]
