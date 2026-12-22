from rest_framework.routers import DefaultRouter

from apps.projects.views import (
    AdminProjectImageViewSet,
    AdminProjectViewSet,
    ProjectViewSet,
)

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")

admin_router = DefaultRouter()
admin_router.register("projects", AdminProjectViewSet, basename="admin-project")
admin_router.register("project-images", AdminProjectImageViewSet, basename="admin-project-image")

urlpatterns = router.urls
