from rest_framework.mixins import DestroyModelMixin, ListModelMixin
from rest_framework.viewsets import GenericViewSet

from friends.models import Block
from friends.serializers import BlockSerializer


class BlockViewSet(ListModelMixin, DestroyModelMixin, GenericViewSet):
    queryset = Block.objects.all()
    serializer_class = BlockSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return super().get_queryset()
        return super().get_queryset().filter(blocker=self.request.user).select_related("blocked")
