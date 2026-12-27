from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    GuestSerializer,
    LoginSerializer,
    RecoverSerializer,
    SignUpSerializer,
    UserSerializer,
)
from .services import (
    AccountError,
    GuestStrategy,
    LoginStrategy,
    RecoveryStrategy,
    SaveGuestStrategy,
    SessionService,
    SignUpStrategy,
)
from .throttles import (
    GuestIPThrottle,
    LoginIPThrottle,
    LoginUsernameThrottle,
    RecoverIPThrottle,
    RecoverUsernameThrottle,
    SignUpIPThrottle,
)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class SessionView(APIView):
    """Tells the frontend who is logged in and hands it a CSRF cookie."""

    permission_classes = [AllowAny]

    @extend_schema(
        responses=inline_serializer("Session", {"user": UserSerializer(allow_null=True)})
    )
    def get(self, request):
        if not request.user.is_authenticated:
            return Response({"user": None})
        SessionService(request).renew()
        return Response({"user": UserSerializer(request.user).data})


# DRF only enforces CSRF for logged-in users, which would leave these open to login CSRF.
@method_decorator(csrf_protect, name="dispatch")
class EntryView(APIView):
    """Subclasses pick the strategy that turns valid input into an open session."""

    permission_classes = [AllowAny]
    serializer_class = None
    strategy_class = None
    success_status = status.HTTP_200_OK

    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = self.strategy_class(request).enter(**serializer.validated_data)
        except AccountError as exc:
            return Response({exc.field: str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "user": UserSerializer(result.user).data,
                "recovery_code": result.recovery_code,
            },
            status=self.success_status,
        )


class SignUpView(EntryView):
    serializer_class = SignUpSerializer
    strategy_class = SignUpStrategy
    success_status = status.HTTP_201_CREATED
    throttle_classes = [SignUpIPThrottle]


class GuestView(EntryView):
    serializer_class = GuestSerializer
    strategy_class = GuestStrategy
    success_status = status.HTTP_201_CREATED
    throttle_classes = [GuestIPThrottle]


class SaveGuestView(EntryView):
    permission_classes = [IsAuthenticated]
    serializer_class = SignUpSerializer
    strategy_class = SaveGuestStrategy
    throttle_classes = [SignUpIPThrottle]


class LoginView(EntryView):
    serializer_class = LoginSerializer
    strategy_class = LoginStrategy
    throttle_classes = [LoginIPThrottle, LoginUsernameThrottle]


class RecoverView(EntryView):
    serializer_class = RecoverSerializer
    strategy_class = RecoveryStrategy
    throttle_classes = [RecoverIPThrottle, RecoverUsernameThrottle]


class LogoutView(APIView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        SessionService(request).close()
        return Response(status=status.HTTP_204_NO_CONTENT)
