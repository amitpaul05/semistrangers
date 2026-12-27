from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.utils.crypto import get_random_string

from core.fields import EncryptedCharField, SearchableEncryptedCharField

from .codes import FriendCode


class UserManager(BaseUserManager):
    use_in_migrations = True

    @classmethod
    def normalize_username(cls, username):
        return username.strip().lower()

    def get_by_natural_key(self, username):
        return self.get(username=self.normalize_username(username))

    def create_user(self, username, password=None, **extra_fields):
        username = self.normalize_username(username)
        extra_fields.setdefault("display_name", username)
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_guest(self, display_name):
        """Has no password, so only the browser that made it can use it."""
        return self.create_user(
            f"guest_{get_random_string(20)}", display_name=display_name, is_guest=True
        )

    def create_superuser(self, username, password=None, **extra_fields):
        return self.create_user(
            username, password, is_staff=True, is_superuser=True, **extra_fields
        )


class User(AbstractBaseUser, PermissionsMixin):
    USERNAME_FIELD = "username"

    username = SearchableEncryptedCharField(
        max_length=30,
        unique=True,
        validators=[
            RegexValidator(
                r"^[a-z0-9_]{3,30}$",
                "Use 3 to 30 letters, numbers or underscores.",
            )
        ],
        help_text="Private. Used only to log in and never shown to anyone else.",
    )
    display_name = EncryptedCharField(max_length=30)
    friend_code = models.CharField(
        max_length=7, unique=True, default=FriendCode.generate, editable=False
    )
    recovery_code_hash = models.CharField(max_length=128, blank=True, editable=False)
    is_guest = models.BooleanField(default=False, editable=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)
    last_online = models.DateTimeField(null=True, blank=True, editable=False)

    objects = UserManager()

    class Meta:
        ordering = ("-date_joined",)

    def clean(self):
        # Django would normalize the encrypted text and damage it.
        if self.username:
            self.username = self.normalize_username(self.username.decrypt())

    def __str__(self):
        # The admin history keeps this text, so it must not be the private username.
        return self.friend_code
