from types import SimpleNamespace

from django.contrib.auth.password_validation import UserAttributeSimilarityValidator


class PersonalDataSimilarityValidator(UserAttributeSimilarityValidator):
    """Django would compare the password with the encrypted names and never find a match."""

    def validate(self, password, user=None):
        if user is not None:
            names = {
                name: value.decrypt()
                for name in self.user_attributes
                if (value := getattr(user, name))
            }
            user = SimpleNamespace(_meta=user._meta, **names)
        super().validate(password, user)
