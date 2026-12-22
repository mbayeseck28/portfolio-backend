from django.core.validators import RegexValidator
from django.db import models
from django.utils.text import slugify

from .utils import convertir_en_webp

couleur_hex = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Format attendu : #RRGGBB.")


class Ordonne(models.Model):
    ordre = models.PositiveIntegerField(default=0, db_index=True)

    class Meta:
        abstract = True
        ordering = ["ordre", "id"]


class SiteSettings(models.Model):
    """Singleton : une seule fiche (pk=1)."""
    class Disponibilite(models.TextChoices):
        AVAILABLE = "available", "Disponible"
        BOOKED = "booked", "Complet"
        SELECTIVE = "selective", "Sélectif"

    name = models.CharField(max_length=120)
    role = models.CharField(max_length=200)
    focus = models.CharField(max_length=200)
    email = models.EmailField()
    github = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    location = models.CharField(max_length=120)
    availability_status = models.CharField(
        max_length=20, choices=Disponibilite.choices, default=Disponibilite.AVAILABLE
    )
    availability_badge = models.CharField(max_length=120)
    availability_label = models.CharField(max_length=200)
    availability_details = models.TextField(blank=True)
    biography = models.TextField()
    hero_greeting = models.CharField(max_length=120, blank=True)
    hero_title = models.CharField(max_length=200, blank=True)
    hero_presentation = models.TextField(blank=True)
    hero_secondary = models.TextField(blank=True)
    hero_specialties = models.JSONField(default=list, blank=True)
    footer_bio = models.TextField(blank=True)
    portrait = models.ImageField(upload_to="site/", blank=True)
    resume = models.FileField(upload_to="cv/", blank=True)
    resume_file_name = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = "Paramètres du site"
        verbose_name_plural = "Paramètres du site"

    def save(self, *args, **kwargs):
        self.pk = 1
        convertir_en_webp(self.portrait)
        super().save(*args, **kwargs)

    @classmethod
    def charger(cls):
        return cls.objects.first()

    def __str__(self):
        return self.name


class Skill(Ordonne):
    class Categorie(models.TextChoices):
        FRONTEND = "frontend", "Frontend"
        BACKEND = "backend", "Backend"
        MOBILE = "mobile", "Mobile"
        DATABASE = "database", "Base de données"
        DEVOPS = "devops", "DevOps"

    slug = models.SlugField(unique=True, help_text="Ex. skill-react (utilisé par les logos)")
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Categorie.choices)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=40, blank=True)
    related_skills = models.ManyToManyField("self", blank=True, symmetrical=False)

    def __str__(self):
        return self.name


class Project(Ordonne):
    class Categorie(models.TextChoices):
        FULLSTACK = "fullstack", "Full Stack"
        MOBILE = "mobile", "Mobile"
        WEB = "web", "Web"
        BACKEND = "backend", "Backend"

    slug = models.SlugField(unique=True, blank=True)
    title = models.CharField(max_length=200)
    tagline = models.CharField(max_length=300)
    category = models.CharField(max_length=20, choices=Categorie.choices)
    project_type = models.CharField(max_length=200, blank=True)
    organization = models.CharField(max_length=160)
    period = models.CharField(max_length=120, blank=True)
    featured = models.BooleanField(default=False)
    published = models.BooleanField(default=True)
    cover_image = models.ImageField(upload_to="projets/", blank=True)
    summary = models.TextField()
    context = models.TextField(blank=True)
    objectives = models.JSONField(default=list, blank=True)
    role = models.CharField(max_length=160)
    architecture_description = models.TextField(blank=True)
    architecture_nodes = models.JSONField(default=list, blank=True)   # [{name, role, tech}]
    tech_stack = models.ManyToManyField(Skill, related_name="projects", blank=True)
    key_features = models.JSONField(default=list, blank=True)
    challenges = models.JSONField(default=list, blank=True)           # [{problem, solution}]
    code_snippet = models.JSONField(null=True, blank=True)            # {filename, language, code}
    metrics_verified = models.JSONField(default=list, blank=True)     # [{label, value}]
    github_url = models.URLField(blank=True)
    demo_url = models.URLField(blank=True)
    accent = models.CharField(max_length=7, default="#00e599", validators=[couleur_hex])
    has_case_study = models.BooleanField(default=False)
    views = models.PositiveIntegerField(default=0, editable=False)
    title_en = models.CharField(max_length=200, blank=True)
    tagline_en = models.CharField(max_length=300, blank=True)
    summary_en = models.TextField(blank=True)
    role_en = models.CharField(max_length=160, blank=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        convertir_en_webp(self.cover_image)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ProjectImage(Ordonne):
    project = models.ForeignKey(Project, related_name="screenshots", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="projets/captures/")
    caption = models.CharField(max_length=200, blank=True)

    def save(self, *args, **kwargs):
        convertir_en_webp(self.image)
        super().save(*args, **kwargs)


class Experience(Ordonne):
    organization = models.CharField(max_length=160)
    logo = models.ImageField(upload_to="logos/", blank=True)
    role = models.CharField(max_length=200)
    location = models.CharField(max_length=120)
    contract_type = models.CharField(max_length=120, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True, help_text="Vide = en cours")
    period_label = models.CharField(max_length=120, blank=True)
    type = models.CharField(max_length=120, default="Expérience professionnelle")
    description = models.TextField()
    highlights = models.JSONField(default=list, blank=True)
    achievements = models.JSONField(default=list, blank=True)
    technologies = models.ManyToManyField(Skill, related_name="experiences", blank=True)

    def save(self, *args, **kwargs):
        convertir_en_webp(self.logo)
        super().save(*args, **kwargs)


class Education(Ordonne):
    class Genre(models.TextChoices):
        DEGREE = "degree", "Diplôme"
        CERTIFICATION = "certification", "Certification"

    kind = models.CharField(max_length=20, choices=Genre.choices, blank=True)
    institution = models.CharField(max_length=160)
    logo = models.ImageField(upload_to="logos/", blank=True)
    degree = models.CharField(max_length=200)
    field = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=120)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    period_label = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)
    topics = models.JSONField(default=list, blank=True)

    def save(self, *args, **kwargs):
        convertir_en_webp(self.logo)
        super().save(*args, **kwargs)


class Article(models.Model):
    slug = models.SlugField(unique=True, blank=True)
    title = models.CharField(max_length=250)
    summary = models.TextField()
    category = models.CharField(max_length=80)
    tags = models.JSONField(default=list, blank=True)
    published_at = models.DateField()
    featured = models.BooleanField(default=False)
    published = models.BooleanField(default=True)
    content = models.TextField(help_text="Markdown")
    cover_image = models.ImageField(upload_to="articles/", blank=True)
    views = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["-published_at", "-id"]

    @property
    def read_time_minutes(self):
        return max(1, round(len(self.content.split()) / 200))

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        convertir_en_webp(self.cover_image)
        super().save(*args, **kwargs)


class Service(Ordonne):
    title = models.CharField(max_length=200)
    description = models.TextField()
    tag = models.CharField(max_length=120)


class Testimonial(Ordonne):
    quote = models.TextField()
    author = models.CharField(max_length=120)
    role = models.CharField(max_length=120, blank=True)
    company = models.CharField(max_length=120, blank=True)


class Principle(Ordonne):
    number = models.CharField(max_length=8)
    title = models.CharField(max_length=160)
    tagline = models.CharField(max_length=300)
    description = models.TextField()
    concrete_application = models.TextField()


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200, blank=True)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]