import factory

from apps.career.models import Education, Experience


class ExperienceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Experience

    organization = factory.Sequence(lambda n: f"Org {n}")
    role = "Développeur"
    location = "Dakar, Sénégal"
    period_label = "Dates à compléter"
    description = "Description."
    published = True


class EducationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Education

    institution = factory.Sequence(lambda n: f"École {n}")
    degree = "Licence"
    location = "Dakar, Sénégal"
    description = "Description."
    published = True
