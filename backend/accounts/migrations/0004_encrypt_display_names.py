from django.db import migrations, models

import core.fields
from core.column_encryption import ColumnEncryption

display_names = ColumnEncryption("accounts", "User", ["display_name"])


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0003_encrypt_usernames"),
    ]

    operations = [
        migrations.AlterField(
            model_name="user",
            name="display_name",
            field=models.TextField(),
        ),
        migrations.RunPython(display_names.apply, display_names.undo),
        migrations.AlterField(
            model_name="user",
            name="display_name",
            field=core.fields.EncryptedCharField(max_length=30),
        ),
    ]
