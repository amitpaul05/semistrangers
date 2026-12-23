from rest_framework.routers import DefaultRouter

from .views import BlockViewSet, FriendshipViewSet

router = DefaultRouter()
router.include_root_view = False
router.register("blocks", BlockViewSet, basename="blocks")
router.register("", FriendshipViewSet, basename="friends")

urlpatterns = router.urls
