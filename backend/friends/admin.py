from django.contrib import admin

from .models import Block, Friendship


class RelationshipAdmin(admin.ModelAdmin):
    """People form these relationships themselves; staff can only look or remove."""

    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Friendship)
class FriendshipAdmin(RelationshipAdmin):
    list_display = ("requester", "addressee", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = (
        "=requester__username",
        "=addressee__username",
        "requester__friend_code",
        "addressee__friend_code",
    )
    # Nicknames are private to the people who wrote them.
    exclude = ("requester_nickname", "addressee_nickname")


@admin.register(Block)
class BlockAdmin(RelationshipAdmin):
    list_display = ("blocker", "blocked", "created_at")
    search_fields = (
        "=blocker__username",
        "=blocked__username",
        "blocker__friend_code",
        "blocked__friend_code",
    )
