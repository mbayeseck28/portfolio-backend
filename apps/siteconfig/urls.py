from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.siteconfig.views import (
    PrincipleViewSet,
    ServiceViewSet,
    SiteSettingsView,
    TestimonialViewSet,
)

router = DefaultRouter()
router.register("services", ServiceViewSet, basename="service")
router.register("principles", PrincipleViewSet, basename="principle")
router.register("testimonials", TestimonialViewSet, basename="testimonial")

urlpatterns = [
    path("settings/", SiteSettingsView.as_view(), name="site-settings"),
    *router.urls,
]
