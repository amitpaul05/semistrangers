from rest_framework.throttling import UserRateThrottle


class FriendRequestThrottle(UserRateThrottle):
    """Keeps friend codes from being guessed."""

    scope = "friend_request"
