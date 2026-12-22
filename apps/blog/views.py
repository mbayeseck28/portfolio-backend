from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from apps.blog.models import Article
from apps.blog.serializers import ArticleDetailSerializer, ArticleListSerializer


class ArticleViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    lookup_field = "slug"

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
