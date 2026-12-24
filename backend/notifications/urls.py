from django.urls import path

from .views import PushDeviceView

urlpatterns = [
    path("device/", PushDeviceView.as_view(), name="push-device"),
]
