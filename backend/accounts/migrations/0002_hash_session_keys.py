import hashlib

from django.db import migrations


class SessionKeyHashing:
    HASH_LENGTH = 40

    @classmethod
    def apply(cls, apps, schema_editor):
        Session = apps.get_model("sessions", "Session")
        for session in Session.objects.all():
            digest = hashlib.sha256(session.session_key.encode()).hexdigest()
            Session.objects.filter(pk=session.pk).update(
                session_key=digest[: cls.HASH_LENGTH]
            )

    @staticmethod
    def undo(apps, schema_editor):
        """A hash cannot be turned back into a key, so everyone logs in again."""
        apps.get_model("sessions", "Session").objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
        ("sessions", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(SessionKeyHashing.apply, SessionKeyHashing.undo),
    ]
