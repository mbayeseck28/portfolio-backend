from rest_framework.routers import DefaultRouter

from apps.career.views import (
    AdminEducationViewSet,
    AdminExperienceViewSet,
    EducationViewSet,
    ExperienceViewSet,
)

router = DefaultRouter()
router.register("experiences", ExperienceViewSet, basename="experience")
router.register("educations", EducationViewSet, basename="education")

admin_router = DefaultRouter()
admin_router.register("experiences", AdminExperienceViewSet, basename="admin-experience")
admin_router.register("educations", AdminEducationViewSet, basename="admin-education")

urlpatterns = router.urls
