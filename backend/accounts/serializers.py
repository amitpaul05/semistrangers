from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from core.serializers import DecryptedCharField

from .models import User
from .services import SignUpStrategy


class PasswordRulesMixin:
    password_field = "password"

    def check_password_rules(self, attrs, user):
        try:
            validate_password(attrs[self.password_field], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({self.password_field: exc.messages}) from exc
        return attrs


class UserSerializer(serializers.ModelSerializer):
    """Only for the account's owner."""

    username = DecryptedCharField()
    display_name = DecryptedCharField()

    class Meta:
        model = User
        fields = ("username", "display_name", "friend_code", "is_guest")
        read_only_fields = fields


class SignUpSerializer(PasswordRulesMixin, serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    class Meta:
        model = User
        fields = ("username", "display_name", "password")
        extra_kwargs = {"username": {"validators": []}}

    def validate_username(self, value):
        username = User.objects.normalize_username(value)
        for validator in User._meta.get_field("username").validators:
            validator(username)
        if User.objects.filter(username=username).exists():
            raise serializers.ValidationError(SignUpStrategy.TAKEN_MESSAGE)
        return username

    def validate(self, attrs):
        user = User(username=attrs["username"], display_name=attrs["display_name"])
        return self.check_password_rules(attrs, user)


class GuestSerializer(serializers.Serializer):
    friend_code = serializers.CharField(max_length=20)
    display_name = serializers.CharField(max_length=30)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=30)
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class RecoverSerializer(PasswordRulesMixin, serializers.Serializer):
    password_field = "new_password"

    username = serializers.CharField(max_length=30)
    recovery_code = serializers.CharField(max_length=20)
    new_password = serializers.CharField(max_length=128, trim_whitespace=False)

    def validate(self, attrs):
        return self.check_password_rules(attrs, User(username=attrs["username"]))
