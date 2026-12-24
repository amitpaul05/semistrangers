from django.db import migrations, models

import core.fields
from core.column_encryption import ColumnEncryption

nicknames = ColumnEncryption(
    "friends", "Friendship", ["requester_nickname", "addressee_nickname"]
)


class Migration(migrations.Migration):

    dependencies = [
        ("friends", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="friendship",
            name="requester_nickname",
            field=models.TextField(blank=True),
        ),
        migrations.AlterField(
            model_name="friendship",
            name="addressee_nickname",
            field=models.TextField(blank=True),
        ),
        migrations.RunPython(nicknames.apply, nicknames.undo),
        migrations.AlterField(
            model_name="friendship",
            name="requester_nickname",
            field=core.fields.EncryptedCharField(blank=True, max_length=30),
        ),
        migrations.AlterField(
            model_name="friendship",
            name="addressee_nickname",
            field=core.fields.EncryptedCharField(blank=True, max_length=30),
        ),
    ]
