from modeltranslation.translator import TranslationOptions, register

from apps.blog.models import Article


@register(Article)
class ArticleTranslationOptions(TranslationOptions):
    fields = ("title", "summary", "category", "tags", "content")
