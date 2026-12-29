from django.core.management.base import BaseCommand

from accounts.services import GuestCleanup
from friends.models import ChatRequest


class Command(BaseCommand):
    help = "Deletes guests whose login has expired, and chat requests nobody answered"

    def handle(self, *args, **options):
        ChatRequest.objects.expired().delete()
        self.stdout.write(self.style.SUCCESS(f"Deleted guests: {GuestCleanup.run()}"))
