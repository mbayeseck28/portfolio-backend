from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.serializers import AnalyticsSerializer
from apps.analytics.services import get_dashboard_stats


class AnalyticsView(APIView):
    """GET /api/admin/analytics/ — agrégats du dashboard."""

    permission_classes = [IsAdminUser]

    @extend_schema(responses={200: AnalyticsSerializer})
    def get(self, request):
        return Response(get_dashboard_stats())
