from django.urls import path

from .views import (
    GuestView,
    LoginView,
    LogoutView,
    RecoverView,
    SaveGuestView,
    SessionView,
    SignUpView,
)

urlpatterns = [
    path("session/", SessionView.as_view(), name="session"),
    path("signup/", SignUpView.as_view(), name="signup"),
    path("guest/", GuestView.as_view(), name="guest"),
    path("save/", SaveGuestView.as_view(), name="save"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("recover/", RecoverView.as_view(), name="recover"),
]
