from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .keys import PushKeys
from .serializers import PushDeviceSerializer
from .services import PushDeviceService
from .throttles import PushDeviceThrottle


class PushDeviceView(APIView):
    """The browser this request comes from."""

    throttle_classes = [PushDeviceThrottle]

    @extend_schema(
        responses=inline_serializer("PushKey", {"public_key": serializers.CharField()})
    )
    def get(self, request):
        return Response({"public_key": PushKeys.public_key()})

    @extend_schema(request=PushDeviceSerializer, responses={204: None})
    def post(self, request):
        serializer = PushDeviceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        PushDeviceService(request.user).register(
            **serializer.validated_data, session_key=request.session.session_key
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(responses={204: None})
    def delete(self, request):
        PushDeviceService.remove_session(request.session.session_key)
        return Response(status=status.HTTP_204_NO_CONTENT)
