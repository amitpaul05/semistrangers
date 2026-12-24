from getpass import getpass

from django.core.management.base import BaseCommand, CommandError

from core.rotation import SecretKeyRotation


class Command(BaseCommand):
    help = "Re-encrypts saved personal data from the old SECRET_KEY to the current one"

    def handle(self, *args, **options):
        # Never an argument: the key would stay in the shell history.
        old_key = getpass("Old SECRET_KEY: ").strip()
        if not old_key:
            raise CommandError("Paste the old SECRET_KEY.")
        result = SecretKeyRotation(old_key).run()
        self._report("Re-encrypted with the new key", result.rotated, self.style.SUCCESS)
        self._report("Already on the new key", result.current, self.style.NOTICE)
        self._report("Unreadable with either key", result.unreadable, self.style.WARNING)
        for label in result.unreadable:
            self.stdout.write(f"  {label}")

    def _report(self, label, values, style):
        self.stdout.write(style(f"{label}: {len(values)}"))
