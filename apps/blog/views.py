from django.db.models import Q
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.blog.models import Article
from apps.blog.serializers import (
    AdminArticleSerializer,
    ArticleDetailSerializer,
    ArticleListSerializer,
)
from apps.core.caching import public_read_cache
from apps.core.permissions import IsStaffUser
from apps.core.throttling import ViewCountRateThrottle
from apps.core.viewcount import register_view


@public_read_cache
class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    lookup_field = "slug"

    @action(
        detail=True,
        methods=["post"],
        url_path="view",
        throttle_classes=[ViewCountRateThrottle],
    )
    def view(self, request, slug=None):
        article = self.get_object()
        register_view(request, article, "viewed_articles")
        return Response({"views": article.views})

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ArticleDetailSerializer
        return ArticleListSerializer

    def get_queryset(self):
        qs = Article.objects.filter(published=True)
        params = self.request.query_params
        if category := params.get("category"):
            qs = qs.filter(category=category)
        if params.get("featured") in ("true", "1"):
            qs = qs.filter(featured=True)
        if q := params.get("q", "").strip():
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(summary__icontains=q)
                | Q(content__icontains=q)
                | Q(tags__icontains=q)
            )
        return qs.order_by("-published_at", "-id")


class AdminArticleViewSet(viewsets.ModelViewSet):
    permission_classes = [IsStaffUser]
    serializer_class = AdminArticleSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["title_fr", "title_en", "slug", "category_fr", "category_en"]
    queryset = Article.objects.order_by("-published_at", "-id")
