from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Staff see names the way they see passwords: only encrypted."""

    list_display = (
        "friend_code",
        "username",
        "display_name",
        "is_guest",
        "is_active",
        "date_joined",
    )
    list_filter = ("is_guest", "is_active", "is_staff", "date_joined")
    search_fields = ("=username", "friend_code")
    ordering = ("-date_joined",)
    readonly_fields = ("friend_code", "is_guest", "last_login", "last_online", "date_joined")
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Profile", {"fields": ("display_name", "friend_code", "is_guest")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Dates", {"fields": ("last_login", "last_online", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("username", "display_name", "usable_password", "password1", "password2"),
            },
        ),
    )

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        return fields if obj is None else (*fields, "username", "display_name")
