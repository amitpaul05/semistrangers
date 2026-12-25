from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Greatest, Least

from core.fields import EncryptedCharField

from .block import Block


class FriendshipQuerySet(models.QuerySet):
    def involving(self, user):
        return self.filter(Q(requester=user) | Q(addressee=user))

    def between(self, first, second):
        return self.filter(
            Q(requester=first, addressee=second) | Q(requester=second, addressee=first)
        )

    def accepted(self):
        return self.filter(status=Friendship.Status.ACCEPTED)

    def visible_to(self, user):
        """Requests from someone the user has blocked stay hidden; the sender never knows."""
        return self.involving(user).exclude(
            addressee=user, requester__in=Block.objects.filter(blocker=user).values("blocked")
        )


class Friendship(models.Model):
    """One row per pair, so a friendship can never exist for only one of the two."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACCEPTED = "ACCEPTED", "Accepted"

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_friendships"
    )
    addressee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_friendships",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    # Each nickname is private to the person who wrote it.
    requester_nickname = EncryptedCharField(max_length=30, blank=True)
    addressee_nickname = EncryptedCharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = FriendshipQuerySet.as_manager()

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                Least("requester", "addressee"),
                Greatest("requester", "addressee"),
                name="one_friendship_per_pair",
            ),
            models.CheckConstraint(
                condition=~Q(requester=F("addressee")), name="no_friendship_with_self"
            ),
        ]

    def __str__(self):
        return f"{self.requester} and {self.addressee} ({self.status})"

    def other(self, user):
        return self.addressee if self.requester_id == user.pk else self.requester

    def other_id(self, user_id: int) -> int:
        return self.addressee_id if self.requester_id == user_id else self.requester_id

    def name_for(self, user_id: int) -> str:
        """What this user calls the other person."""
        if self.requester_id == user_id:
            name = self.requester_nickname or self.addressee.display_name
        else:
            name = self.addressee_nickname or self.requester.display_name
        return name.decrypt()

    def nickname_field(self, user) -> str:
        return "requester_nickname" if self.requester_id == user.pk else "addressee_nickname"
