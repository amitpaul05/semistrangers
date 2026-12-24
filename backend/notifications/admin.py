from django.contrib import admin

from .models import PushDevice


@admin.register(PushDevice)
class PushDeviceAdmin(admin.ModelAdmin):
    """Browsers register themselves; staff can only look or remove."""

    list_display = ("user", "created_at")
    search_fields = ("=user__username", "user__friend_code")
    fields = ("user", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
