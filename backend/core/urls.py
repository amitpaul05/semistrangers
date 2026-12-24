from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("backend/admin/", admin.site.urls),
    path("backend/api/accounts/", include("accounts.urls")),
    path("backend/api/friends/", include("friends.urls")),
    path("backend/api/notifications/", include("notifications.urls")),
    # Swagger
    path("backend/api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "backend/api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]

# Serves the admin's CSS locally. No-op when DEBUG is False, where Nginx takes over.
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
