from django.urls import path

from .views import LoginView, LogoutView, RecoverView, SessionView, SignUpView

urlpatterns = [
    path("session/", SessionView.as_view(), name="session"),
    path("signup/", SignUpView.as_view(), name="signup"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("recover/", RecoverView.as_view(), name="recover"),
]
