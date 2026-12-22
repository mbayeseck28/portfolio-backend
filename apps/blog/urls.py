from rest_framework.routers import DefaultRouter

from apps.blog.views import AdminArticleViewSet, ArticleViewSet

router = DefaultRouter()
router.register("articles", ArticleViewSet, basename="article")

admin_router = DefaultRouter()
admin_router.register("articles", AdminArticleViewSet, basename="admin-article")

urlpatterns = router.urls
