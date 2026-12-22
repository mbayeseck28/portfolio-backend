from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.contact.views import AdminContactMessageViewSet, ContactCreateView

admin_router = DefaultRouter()
admin_router.register("messages", AdminContactMessageViewSet, basename="admin-message")

urlpatterns = [
    path("contact/", ContactCreateView.as_view(), name="contact-create"),
]
