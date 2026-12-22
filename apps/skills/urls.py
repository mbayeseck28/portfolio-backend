from rest_framework.routers import DefaultRouter

from apps.skills.views import AdminSkillViewSet, SkillViewSet

router = DefaultRouter()
router.register("skills", SkillViewSet, basename="skill")

admin_router = DefaultRouter()
admin_router.register("skills", AdminSkillViewSet, basename="admin-skill")

urlpatterns = router.urls
