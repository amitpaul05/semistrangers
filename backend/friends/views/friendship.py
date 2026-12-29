from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.mixins import ListModelMixin
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from friends.models import Friendship
from friends.serializers import (
    BlockSerializer,
    FriendRequestSerializer,
    FriendshipSerializer,
    NicknameSerializer,
)
from friends.services import ChatRequestService, FriendshipError, FriendshipService
from friends.throttles import FriendRequestThrottle


class FriendshipViewSet(ListModelMixin, GenericViewSet):
    queryset = Friendship.objects.all()
    serializer_class = FriendshipSerializer

    @property
    def service(self) -> FriendshipService:
        return FriendshipService(self.request.user)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return super().get_queryset()
        return (
            super()
            .get_queryset()
            .visible_to(self.request.user)
            .select_related("requester", "addressee")
            .prefetch_related(
                "requester__push_devices", "addressee__push_devices", "chat_requests"
            )
        )

    def get_throttles(self):
        if self.action == "create":
            return [FriendRequestThrottle()]
        return super().get_throttles()

    def create(self, request):
        serializer = FriendRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            friendship = self.service.send_request(serializer.validated_data["friend_code"])
        except FriendshipError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(self.get_serializer(friendship).data, status=status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        serializer = NicknameSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        friendship = self.service.set_nickname(
            self.get_object(), serializer.validated_data["nickname"]
        )
        return Response(self.get_serializer(friendship).data)

    def destroy(self, request, pk=None):
        self.service.remove(self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def accept(self, request, pk=None):
        # Only the person who was asked can accept.
        friendship = get_object_or_404(self.get_queryset(), pk=pk, addressee=request.user)
        return Response(self.get_serializer(self.service.accept(friendship)).data)

    @action(detail=True, methods=["post"], url_path="dismiss-chat-request")
    def dismiss_chat_request(self, request, pk=None):
        ChatRequestService(request.user).dismiss(self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["post"], url_path="chat-requests-seen")
    def chat_requests_seen(self, request):
        ChatRequestService(request.user).mark_seen()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def block(self, request, pk=None):
        block = self.service.block(self.get_object())
        return Response(BlockSerializer(block).data, status=status.HTTP_201_CREATED)
