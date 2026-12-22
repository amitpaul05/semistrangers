from django.urls import path

from .consumers import ChatConsumer, PresenceConsumer

websocket_urlpatterns = [
    path("backend/ws/presence/", PresenceConsumer.as_asgi()),
    path("backend/ws/chat/<uuid:room_id>/", ChatConsumer.as_asgi()),
]
