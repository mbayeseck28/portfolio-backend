"""Serializers de documentation du schéma OpenAPI pour le dashboard."""

from rest_framework import serializers


class AnalyticsTopItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    slug = serializers.CharField()
    title = serializers.CharField()
    views = serializers.IntegerField()


class AnalyticsTopProjectSerializer(serializers.Serializer):
    id = serializers.CharField()
    slug = serializers.CharField()
    title = serializers.CharField()
    organization = serializers.CharField()
    category = serializers.CharField()
    views = serializers.IntegerField()


class AnalyticsRecentMessageSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()
    subject = serializers.CharField()
    created_at = serializers.DateTimeField()
    read = serializers.BooleanField()


class AnalyticsSerializer(serializers.Serializer):
    total_views = serializers.IntegerField()
    projects_count = serializers.IntegerField()
    published_projects = serializers.IntegerField()
    articles_count = serializers.IntegerField()
    published_articles = serializers.IntegerField()
    messages_count = serializers.IntegerField()
    unread_messages = serializers.IntegerField()
    skills_count = serializers.IntegerField()
    top_projects = AnalyticsTopProjectSerializer(many=True)
    top_articles = AnalyticsTopItemSerializer(many=True)
    recent_messages = AnalyticsRecentMessageSerializer(many=True)
