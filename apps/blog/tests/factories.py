import factory

from apps.blog.models import Article


class ArticleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Article
        django_get_or_create = ("slug",)

    slug = factory.Sequence(lambda n: f"article-{n}")
    title = factory.Sequence(lambda n: f"Article {n}")
    summary = "Résumé."
    category = "Architecture Logicielle"
    tags = ["Django"]
    published_at = "2026-11-01"
    featured = False
    published = True
    content = "Contenu markdown."
