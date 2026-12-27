from django.core.management.base import BaseCommand

from accounts.services import GuestCleanup


class Command(BaseCommand):
    help = "Deletes guests who have been away so long that their login has expired"

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS(f"Deleted guests: {GuestCleanup.run()}"))
