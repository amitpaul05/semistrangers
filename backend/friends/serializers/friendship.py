from datetime import datetime

from rest_framework import serializers

from friends.models import ChatRequest, Friendship


class FriendshipSerializer(serializers.ModelSerializer):
    """A friendship as seen by the logged-in user; the other side's nickname never leaks."""

    direction = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()
    friend_code = serializers.SerializerMethodField()
    nickname = serializers.SerializerMethodField()
    last_online = serializers.SerializerMethodField()
    reachable = serializers.SerializerMethodField()
    asked_at = serializers.SerializerMethodField()
    asked_me_at = serializers.SerializerMethodField()
    asked_me_is_new = serializers.SerializerMethodField()

    class Meta:
        model = Friendship
        fields = (
            "id",
            "status",
            "direction",
            "display_name",
            "friend_code",
            "nickname",
            "last_online",
            "reachable",
            "asked_at",
            "asked_me_at",
            "asked_me_is_new",
        )
        read_only_fields = fields

    @property
    def viewer(self):
        return self.context["request"].user

    def get_direction(self, friendship) -> str:
        return "outgoing" if friendship.requester_id == self.viewer.pk else "incoming"

    def get_display_name(self, friendship) -> str:
        return friendship.other(self.viewer).display_name.decrypt()

    def get_friend_code(self, friendship) -> str:
        return friendship.other(self.viewer).friend_code

    def get_nickname(self, friendship) -> str:
        return getattr(friendship, friendship.nickname_field(self.viewer)).decrypt()

    def get_last_online(self, friendship) -> datetime | None:
        """Only for friends: knowing someone's code must not reveal when they are around."""
        if friendship.status != Friendship.Status.ACCEPTED:
            return None
        return friendship.other(self.viewer).last_online

    def get_reachable(self, friendship) -> bool:
        """Whether a chat request can be sent to them as a notification."""
        if friendship.status != Friendship.Status.ACCEPTED:
            return False
        return bool(friendship.other(self.viewer).push_devices.all())

    def get_asked_at(self, friendship) -> datetime | None:
        """When the viewer asked to chat, while that still waits for an answer."""
        request = self._chat_request_from(friendship, self.viewer.pk)
        return request and request.asked_at

    def get_asked_me_at(self, friendship) -> datetime | None:
        request = self._chat_request_from(friendship, friendship.other_id(self.viewer.pk))
        return request and request.asked_at

    def get_asked_me_is_new(self, friendship) -> bool:
        request = self._chat_request_from(friendship, friendship.other_id(self.viewer.pk))
        return bool(request) and not request.is_seen

    @staticmethod
    def _chat_request_from(friendship, user_id: int) -> ChatRequest | None:
        oldest = ChatRequest.oldest()
        return next(
            (
                request
                for request in friendship.chat_requests.all()
                if request.sender_id == user_id and request.asked_at >= oldest
            ),
            None,
        )


class FriendRequestSerializer(serializers.Serializer):
    friend_code = serializers.CharField(max_length=20)


class NicknameSerializer(serializers.Serializer):
    nickname = serializers.CharField(max_length=30, allow_blank=True)
