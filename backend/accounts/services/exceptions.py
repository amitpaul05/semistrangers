class AccountError(Exception):
    """Carries a message that is safe to show to the user, next to `field` if there is one."""

    def __init__(self, message: str, field: str = "error"):
        super().__init__(message)
        self.field = field
