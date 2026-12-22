from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.analytics.urls import urlpatterns as analytics_admin_urls
from apps.blog.urls import admin_router as blog_admin
from apps.career.urls import admin_router as career_admin
from apps.contact.urls import admin_router as contact_admin
from apps.projects.urls import admin_router as projects_admin
from apps.siteconfig.urls import admin_router as siteconfig_admin
from apps.siteconfig.views import AdminSiteSettingsView
from apps.skills.urls import admin_router as skills_admin

urlpatterns = [
    path("admin/", admin.site.urls),
    # API publique
    path("api/", include("apps.siteconfig.urls")),
    path("api/", include("apps.skills.urls")),
    path("api/", include("apps.projects.urls")),
    path("api/", include("apps.career.urls")),
    path("api/", include("apps.blog.urls")),
    path("api/", include("apps.contact.urls")),
    path("api/", include("apps.accounts.urls")),
    # API staff
    path("api/admin/settings/", AdminSiteSettingsView.as_view(), name="admin-settings"),
    path("api/admin/", include(projects_admin.urls)),
    path("api/admin/", include(skills_admin.urls)),
    path("api/admin/", include(career_admin.urls)),
    path("api/admin/", include(blog_admin.urls)),
    path("api/admin/", include(siteconfig_admin.urls)),
    path("api/admin/", include(contact_admin.urls)),
    path("api/admin/", include(analytics_admin_urls)),
]

if settings.DEBUG:
    urlpatterns += [
        path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
        path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    ]
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
