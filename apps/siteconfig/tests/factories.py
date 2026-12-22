import factory

from apps.siteconfig.models import Principle, Service, SiteSettings, Testimonial


class SiteSettingsFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = SiteSettings
        django_get_or_create = ("pk",)

    pk = 1
    name = "Mbaye Seck"
    role = "Développeur Full Stack"
    focus = "Web & Mobile"
    email = "seckm105@gmail.com"
    location = "Dakar, Sénégal"
    availability_badge = "Open to Work"
    availability_label = "Disponible"
    biography = "Bio."


class ServiceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Service
        django_get_or_create = ("slug",)

    slug = factory.Sequence(lambda n: f"svc-{n}")
    title = factory.Sequence(lambda n: f"Service {n}")
    description = "Desc."
    tag = "Tag"
    published = True


class PrincipleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Principle

    number = factory.Sequence(lambda n: f"0{n}")
    title = factory.Sequence(lambda n: f"Principe {n}")
    tagline = "Tagline."
    description = "Desc."
    concrete_application = "Application."
    published = True


class TestimonialFactory(factory.django.DjangoModelFactory):
    __test__ = False  # évite la collecte pytest (nom commençant par Test)

    class Meta:
        model = Testimonial

    quote = "Super."
    author = factory.Sequence(lambda n: f"Auteur {n}")
    published = True
