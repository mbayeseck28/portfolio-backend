from rest_framework.routers import DefaultRouter

from apps.career.views import EducationViewSet, ExperienceViewSet

router = DefaultRouter()
router.register("experiences", ExperienceViewSet, basename="experience")
router.register("educations", EducationViewSet, basename="education")

urlpatterns = router.urls
