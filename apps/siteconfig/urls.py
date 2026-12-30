from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.siteconfig.views import (
    AdminPrincipleViewSet,
    AdminServiceViewSet,
    AdminTestimonialViewSet,
    PrincipleViewSet,
    ResumeDownloadView,
    ServiceViewSet,
    SiteSettingsView,
    TestimonialViewSet,
)

router = DefaultRouter()
router.register("services", ServiceViewSet, basename="service")
router.register("principles", PrincipleViewSet, basename="principle")
router.register("testimonials", TestimonialViewSet, basename="testimonial")

admin_router = DefaultRouter()
admin_router.register("services", AdminServiceViewSet, basename="admin-service")
admin_router.register("principles", AdminPrincipleViewSet, basename="admin-principle")
admin_router.register("testimonials", AdminTestimonialViewSet, basename="admin-testimonial")

urlpatterns = [
    path("settings/", SiteSettingsView.as_view(), name="site-settings"),
    path("resume/download/", ResumeDownloadView.as_view(), name="resume-download"),
    *router.urls,
]
