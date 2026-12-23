from django.utils.crypto import get_random_string


class ShareableCode:
    # No 0/O, 1/I/L: these codes get read off one phone and typed into another.
    ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
    groups = 1
    group_length = 1

    @classmethod
    def generate(cls) -> str:
        return cls.format(
            get_random_string(cls.groups * cls.group_length, cls.ALPHABET)
        )

    @classmethod
    def normalize(cls, value: str) -> str:
        """Accept any casing, spacing or missing dashes."""
        return cls.format("".join(char for char in value.upper() if char.isalnum()))

    @classmethod
    def format(cls, characters: str) -> str:
        size = cls.group_length
        return "-".join(
            characters[start : start + size] for start in range(0, len(characters), size)
        )


class FriendCode(ShareableCode):
    groups = 2
    group_length = 3


class RecoveryCode(ShareableCode):
    groups = 3
    group_length = 4
