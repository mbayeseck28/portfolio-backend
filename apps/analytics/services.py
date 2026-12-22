"""Agrégats du dashboard admin — calculés à la demande, aucune table dédiée."""

from django.db.models import Sum

from apps.blog.models import Article
from apps.contact.models import ContactMessage
from apps.projects.models import Project
from apps.skills.models import Skill


def get_dashboard_stats() -> dict:
    project_views = Project.objects.aggregate(t=Sum("views"))["t"] or 0
    article_views = Article.objects.aggregate(t=Sum("views"))["t"] or 0
    messages = ContactMessage.objects.all()

    return {
        "total_views": project_views + article_views,
        "projects_count": Project.objects.count(),
        "published_projects": Project.objects.filter(published=True).count(),
        "articles_count": Article.objects.count(),
        "published_articles": Article.objects.filter(published=True).count(),
        "messages_count": messages.count(),
        "unread_messages": messages.filter(read=False).count(),
        "skills_count": Skill.objects.count(),
        "top_projects": list(
            Project.objects.order_by("-views").values(
                "id", "slug", "title", "organization", "category", "views"
            )[:4]
        ),
        "top_articles": list(
            Article.objects.order_by("-views").values("id", "slug", "title", "views")[:3]
        ),
        "recent_messages": list(
            messages.values("id", "name", "email", "subject", "message", "created_at", "read")[:3]
        ),
    }
