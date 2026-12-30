# ruff: noqa: E402, E501
# E402 : bootstrap sys.path + DJANGO_SETTINGS_MODULE avant les imports Django.
# E501 : données de traduction volontairement lisibles en une ligne par champ.
"""Construit apps/core/fixtures/production_seed.json.

Source : export de la base locale publique + corrections validées issues du CV.
Relance :  .venv/Scripts/python.exe seed/build_production_seed.py
La fixture produite est versionnée ; ce script sert à la régénérer si la base
locale évolue (les corrections CV sont alors réappliquées).
"""

import json
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

import django
from django.conf import settings

db = settings.DATABASES["default"]
p = Path(db["NAME"]).resolve()
db["NAME"] = p.as_uri() + "?mode=ro&immutable=1"
db["OPTIONS"] = {**db.get("OPTIONS", {}), "uri": True}
django.setup()

from django.db import connection

connection.cursor().execute("PRAGMA query_only=ON")

from apps.blog.models import Article

# Le parcours (expériences/formations) est défini en dur ci-dessous, d'après
# le CV validé — il n'est pas relu depuis la base.
from apps.projects.models import Project
from apps.siteconfig.models import Principle, Service, SiteSettings
from apps.skills.models import Skill

OUT = BASE_DIR / "apps" / "core" / "fixtures" / "production_seed.json"
OUT.parent.mkdir(parents=True, exist_ok=True)


def fields(obj, names):
    return {f: getattr(obj, f) for f in names}


# ---------------------------------------------------------------- settings

site = SiteSettings.objects.rewrite(False).first()
site_settings = {
    "name": "Mbaye Seck",
    "role_fr": "Développeur Full Stack",
    "role_en": "Full-Stack Developer",
    "focus_fr": "Web, Mobile & Architectures Logicielles",
    "focus_en": "Web, Mobile & Software Architecture",
    "email": site.email,
    "github": site.github,
    "linkedin": "https://www.linkedin.com/in/mbaye-seck-5b48a9203/",
    "location_fr": site.location_fr,
    "location_en": "Dakar, Senegal",
    "availability_status": site.availability_status,
    "availability_badge_fr": "Disponible",
    "availability_badge_en": "Available",
    "availability_label_fr": site.availability_label_fr,
    "availability_label_en": "Available for opportunities & missions",
    "availability_details_fr": site.availability_details_fr,
    "availability_details_en": "Full-stack web (React, Next.js, Node, Django) & mobile (React Native, Expo)",
    "biography_fr": (
        "Développeur full stack basé à Dakar, spécialisé en React, Node.js et Django. "
        "Titulaire d'un DTS en Développement Web & Mobile (Bakeli School of Technologies) "
        "et d'une Licence professionnelle en Génie Informatique (UNIPRO), j'interviens "
        "de la modélisation backend aux interfaces utilisateurs."
    ),
    "biography_en": (
        "Full-stack developer based in Dakar, specialized in React, Node.js and Django. "
        "Holder of a DTS in Web & Mobile Development (Bakeli School of Technologies) "
        "and a professional bachelor's degree in Computer Science (UNIPRO), I work "
        "from backend modeling to user interfaces."
    ),
    "hero_greeting_fr": site.hero_greeting_fr,
    "hero_greeting_en": "Hello, I am",
    "hero_title_fr": "Développeur Full Stack",
    "hero_title_en": "Full-Stack Developer",
    "hero_presentation_fr": site.hero_presentation_fr,
    "hero_presentation_en": (
        "I design and build modern, performant and scalable web and mobile "
        "applications. From interface design to backend architecture, I turn "
        "business needs into concrete software solutions."
    ),
    "hero_secondary_fr": site.hero_secondary_fr,
    "hero_secondary_en": (
        "Passionate about software engineering, clean architectures and "
        "high-quality digital experiences."
    ),
    "hero_specialties_fr": site.hero_specialties_fr,
    "hero_specialties_en": [
        "React & Next.js",
        "React Native & Expo",
        "Node.js & Django",
        "PostgreSQL",
    ],
    "footer_bio_fr": (
        "Développeur full stack Web & Mobile. Diplômé d'un DTS en Développement "
        "Web & Mobile (Bakeli) et d'une Licence professionnelle en Génie "
        "Informatique (UNIPRO)."
    ),
    "footer_bio_en": (
        "Full-stack web & mobile developer. Graduated with a DTS in Web & Mobile "
        "Development (Bakeli) and a professional bachelor's degree in Computer "
        "Science (UNIPRO)."
    ),
    "portrait": str(site.portrait) if site.portrait else "",
}

# ----------------------------------------------------------------- services

SERVICES_EN = {
    "svc-web": (
        "A web application that works",
        "Website, back-office or lightweight ERP: fast interface, clean API, ready for production.",
        "Business sites & apps",
    ),
    "svc-mobile": (
        "An iOS & Android mobile app",
        "A React Native / Expo codebase, designed for the field, with sync even when offline.",
        "Cross-platform mobile",
    ),
    "svc-rescue": (
        "Getting your codebase back on track",
        "Project takeover, technical debt, performance: I fix without breaking.",
        "Audit & rescue",
    ),
    "svc-team": (
        "A developer in your team",
        "Short-term reinforcement or long mission, using your tools and your rituals.",
        "Freelance & missions",
    ),
}
services = []
for s in Service.objects.rewrite(False).order_by("order"):
    en = SERVICES_EN[s.slug]
    services.append(
        {
            "slug": s.slug,
            "order": s.order,
            "title_fr": s.title_fr,
            "title_en": en[0],
            "description_fr": s.description_fr,
            "description_en": en[1],
            "tag_fr": s.tag_fr,
            "tag_en": en[2],
            "published": s.published,
        }
    )

# --------------------------------------------------------------- principles

PRINCIPLES_EN = {
    "01": (
        "Architecture before code",
        "Structure data and responsibilities before writing views.",
        "A reliable application rests on clear modeling of entities and a clean separation between interface, business logic and database.",
        "Normalized relational schemas and modular architecture.",
    ),
    "02": (
        "Explicit API contracts",
        "Let web and mobile clients evolve without friction.",
        "Validating input/output schemas and consistent response codes reduces regressions between frontend and backend.",
        "Strict TypeScript typing and documented REST endpoints.",
    ),
    "03": (
        "Performance & resilience",
        "Respect the user's time on desktop and mobile alike.",
        "Indexed queries, server-side pagination and offline-mode handling on mobile.",
        "Controlled ORM joins and client-side caching.",
    ),
    "04": (
        "Technical pragmatism",
        "Choose the tool that fits the actual business need.",
        "Favor readability, maintainability and proven technical choices over gratuitous complexity.",
        "Modular code and regular reviews.",
    ),
}
principles = []
for x in Principle.objects.rewrite(False).order_by("order"):
    en = PRINCIPLES_EN[x.number]
    principles.append(
        {
            "number": x.number,
            "order": x.order,
            "title_fr": x.title_fr,
            "title_en": en[0],
            "tagline_fr": x.tagline_fr,
            "tagline_en": en[1],
            "description_fr": x.description_fr,
            "description_en": en[2],
            "concrete_application_fr": x.concrete_application_fr,
            "concrete_application_en": en[3],
            "published": x.published,
        }
    )

# ------------------------------------------------------------------- skills

# Descriptions corrigées : retrait des affirmations non attestées
# (intégrations de paiement, authentification avancée, offline-first, IA).
SKILL_CLEAN = {
    "skill-nodejs": "APIs REST modulaires, middlewares et validation des entrées.",
    "skill-python": "Django REST Framework, modélisation ORM et permissions par ressource.",
    "skill-rest": "Conception d'endpoints documentés et de contrats d'API cohérents.",
    "skill-rn": "Applications iOS et Android cross-platform avec navigation fluide.",
    "skill-expo": "Workflow de développement, build et déploiement mobile iOS/Android.",
    "skill-firebase": "Base de données cloud NoSQL et services applicatifs managés.",
    "skill-cicd": "Automatisation des tests et des livraisons continues.",
}
SKILL_NAME_CLEAN = {"skill-cicd": "CI/CD"}

SKILLS_EN = {
    "skill-react": "Building modular component-based interfaces, custom hooks and fine-grained rendering control.",
    "skill-nextjs": "Hybrid SSR/SSG web applications, App Router, and loading & SEO optimization.",
    "skill-typescript": "Strict static typing on frontend and backend to secure API contracts.",
    "skill-javascript": "ES6+ proficiency, asynchronous programming, DOM manipulation and functional architecture.",
    "skill-tailwind": "Semantic markup, responsive multi-screen design and visual system design.",
    "skill-redux": "Predictable global state management, request caching and optimistic mutations.",
    "skill-nodejs": "Modular REST APIs, middlewares and input validation.",
    "skill-python": "Django REST Framework, ORM modeling and per-resource permissions.",
    "skill-php": "Structured MVC architecture, relational migrations and web service development.",
    "skill-rest": "Designing documented endpoints and consistent API contracts.",
    "skill-rn": "Cross-platform iOS and Android applications with smooth navigation.",
    "skill-expo": "iOS/Android mobile development, build and deployment workflow.",
    "skill-postgres": "Normalized relational schemas, integrity constraints, ACID transactions and indexing.",
    "skill-mysql": "Relational modeling, optimized queries and application data management.",
    "skill-mongo": "NoSQL document storage and aggregation pipelines for semi-structured data.",
    "skill-firebase": "Cloud NoSQL database and managed application services.",
    "skill-git": "Version control, branching workflows, code reviews and team collaboration.",
    "skill-docker": "Application containerization and reproducible local environment orchestration.",
    "skill-cicd": "Automation of tests and continuous delivery.",
}

CATEGORY_LABELS = {
    "frontend": ("Frontend", "Frontend"),
    "backend": ("Backend", "Backend"),
    "mobile": ("Mobile", "Mobile"),
    "database": ("Base de données", "Database"),
    "devops": ("DevOps & Outils", "DevOps & Tools"),
}

skills = []
for s in Skill.objects.rewrite(False).order_by("order", "id"):
    fr_desc = SKILL_CLEAN.get(s.id, s.description_fr)
    cat_fr, cat_en = CATEGORY_LABELS[s.category]
    skills.append(
        {
            "id": s.id,
            "order": s.order,
            "name": SKILL_NAME_CLEAN.get(s.id, s.name),
            "category": s.category,
            "category_label_fr": cat_fr,
            "category_label_en": cat_en,
            "description_fr": fr_desc,
            "description_en": SKILLS_EN[s.id],
            "published": s.published,
        }
    )

# Compétences du CV absentes de la base (descriptions : champ obligatoire,
# formulations neutres — le CV atteste l'usage, pas le détail de mise en œuvre).
NEW_SKILLS = [
    (
        "skill-bootstrap",
        "Bootstrap",
        "frontend",
        "Framework CSS pour interfaces responsives.",
        "CSS framework for responsive interfaces.",
    ),
    (
        "skill-react-query",
        "React Query",
        "frontend",
        "Gestion des requêtes et du cache de données côté client.",
        "Client-side data fetching and cache management.",
    ),
    (
        "skill-gitlab",
        "GitLab",
        "devops",
        "Forge Git collaborative et intégration continue.",
        "Collaborative Git forge and continuous integration.",
    ),
    (
        "skill-jira",
        "Jira",
        "devops",
        "Suivi de tickets et organisation du travail en équipe.",
        "Ticket tracking and team work organization.",
    ),
    (
        "skill-trello",
        "Trello",
        "devops",
        "Gestion de tâches en tableaux Kanban.",
        "Kanban-board task management.",
    ),
    (
        "skill-clickup",
        "ClickUp",
        "devops",
        "Gestion de projet et suivi de tâches.",
        "Project management and task tracking.",
    ),
    (
        "skill-wordpress",
        "WordPress",
        "devops",
        "CMS pour sites vitrines et contenus éditoriaux.",
        "CMS for showcase sites and editorial content.",
    ),
]
order = max(s["order"] for s in skills)
for sid, name, cat, fr, en in NEW_SKILLS:
    order += 1
    cat_fr, cat_en = CATEGORY_LABELS[cat]
    skills.append(
        {
            "id": sid,
            "order": order,
            "name": name,
            "category": cat,
            "category_label_fr": cat_fr,
            "category_label_en": cat_en,
            "description_fr": fr,
            "description_en": en,
            "published": True,
        }
    )

# -------------------------------------------------------------- experiences

EXP = "Expérience professionnelle"
EXP_EN = "Professional Experience"
experiences = [
    {
        "natural_key": ("Volkeno", "2025-07"),
        "organization": "Volkeno",
        "role_fr": "Développeur Web & Mobile",
        "role_en": "Web & Mobile Developer",
        "location_fr": "Dakar, Sénégal",
        "location_en": "Dakar, Senegal",
        "contract_type_fr": "Prestation de services",
        "contract_type_en": "Service contract",
        "start_date": "2025-07-01",
        "end_date": None,
        "period_label_fr": "Juil. 2025 – Aujourd'hui",
        "period_label_en": "Jul 2025 – Present",
        "type_fr": EXP,
        "type_en": EXP_EN,
        "description_fr": (
            "Développement d'applications web et mobiles pour des clients, "
            "en environnement de production."
        ),
        "description_en": (
            "Development of web and mobile applications for clients, in a production environment."
        ),
        "highlights_fr": [
            "Développement d'applications web et mobiles pour des clients",
            "Conception d'interfaces avec React, Tailwind CSS et Expo",
            "Création d'API REST et de back-offices modernes avec Laravel et Django",
            "Gestion des données avec React Query",
            "Déploiement d'applications en environnement de production",
        ],
        "highlights_en": [
            "Development of web and mobile applications for clients",
            "Interface design with React, Tailwind CSS and Expo",
            "Building REST APIs and modern back-offices with Laravel and Django",
            "Data management with React Query",
            "Deployment of applications in production environments",
        ],
        "achievements_fr": [
            "Coaching des étudiants et encadrement des stagiaires",
            "Animation d'ateliers pour les étudiants",
            "Création de contenus de cours",
        ],
        "achievements_en": [
            "Coaching students and supervising interns",
            "Leading workshops for students",
            "Creating course content",
        ],
        "technologies": [
            "skill-react",
            "skill-tailwind",
            "skill-expo",
            "skill-python",
            "skill-php",
            "skill-react-query",
            "skill-git",
        ],
        "order": 0,
        "published": True,
    },
    {
        "natural_key": ("Volkeno", "2024-06"),
        "organization": "Volkeno",
        "role_fr": "Développeur Web & Mobile",
        "role_en": "Web & Mobile Developer",
        "location_fr": "Dakar, Sénégal",
        "location_en": "Dakar, Senegal",
        "contract_type_fr": "Alternance",
        "contract_type_en": "Work-study program",
        "start_date": "2024-06-01",
        "end_date": "2025-06-01",
        "period_label_fr": "Juin 2024 – Juin 2025",
        "period_label_en": "Jun 2024 – Jun 2025",
        "type_fr": EXP,
        "type_en": EXP_EN,
        "description_fr": (
            "Alternance en développement web et mobile au sein des équipes de Volkeno."
        ),
        "description_en": (
            "Work-study position in web and mobile development within Volkeno's teams."
        ),
        "highlights_fr": [
            "Maîtrise des outils, technologies et frameworks modernes",
            "Esprit d'équipe et autonomie",
            "Gestion du stress et multitâche",
            "Respect des consignes pour des résultats de qualité",
        ],
        "highlights_en": [
            "Proficiency with modern tools, technologies and frameworks",
            "Team spirit and autonomy",
            "Stress management and multitasking",
            "Following guidelines for quality results",
        ],
        "achievements_fr": [],
        "achievements_en": [],
        "technologies": ["skill-react", "skill-javascript", "skill-git"],
        "order": 1,
        "published": True,
    },
    {
        "natural_key": ("Bakeli School of Technologies", "2024-03"),
        "organization": "Bakeli School of Technologies",
        "role_fr": "Développeur Web & Mobile",
        "role_en": "Web & Mobile Developer",
        "location_fr": "Dakar, Sénégal",
        "location_en": "Dakar, Senegal",
        "contract_type_fr": "Stage",
        "contract_type_en": "Internship",
        "start_date": "2024-03-01",
        "end_date": "2024-06-01",
        "period_label_fr": "Mars 2024 – Juin 2024",
        "period_label_en": "Mar 2024 – Jun 2024",
        "type_fr": EXP,
        "type_en": EXP_EN,
        "description_fr": ("Stage en développement web et mobile à Bakeli School of Technologies."),
        "description_en": (
            "Internship in web and mobile development at Bakeli School of Technologies."
        ),
        "highlights_fr": [
            "Développement d'applications web avec React, Expo et Django",
            "Connexion à des API backend",
            "Participation aux réunions techniques et aux revues de code",
        ],
        "highlights_en": [
            "Development of web applications with React, Expo and Django",
            "Integration with backend APIs",
            "Participation in technical meetings and code reviews",
        ],
        "achievements_fr": [],
        "achievements_en": [],
        "technologies": ["skill-react", "skill-expo", "skill-python"],
        "order": 2,
        "published": True,
    },
    {
        "natural_key": ("Dev'It", "2021-07"),
        "organization": "Dev'It",
        "role_fr": "Développeur d'applications Web",
        "role_en": "Web Application Developer",
        "location_fr": "Dakar, Sénégal",
        "location_en": "Dakar, Senegal",
        "contract_type_fr": "Stage",
        "contract_type_en": "Internship",
        "start_date": "2021-07-01",
        "end_date": "2021-09-01",
        "period_label_fr": "Juil. 2021 – Sept. 2021",
        "period_label_en": "Jul 2021 – Sep 2021",
        "type_fr": EXP,
        "type_en": EXP_EN,
        "description_fr": "Stage en développement d'applications web chez Dev'It.",
        "description_en": "Internship in web application development at Dev'It.",
        "highlights_fr": [
            "Développement de modules web (HTML, CSS, JavaScript)",
            "Découverte du cycle de développement en entreprise",
            "Collaboration avec l'équipe de développement",
        ],
        "highlights_en": [
            "Development of web modules (HTML, CSS, JavaScript)",
            "Introduction to the company development lifecycle",
            "Collaboration with the development team",
        ],
        "achievements_fr": [],
        "achievements_en": [],
        "technologies": ["skill-javascript", "skill-tailwind"],
        "order": 3,
        "published": True,
    },
]

# --------------------------------------------------------------- educations

educations = [
    {
        "natural_key": ("Bakeli School of Technologies", "DTS"),
        "kind": "degree",
        "institution": "Bakeli School of Technologies",
        "degree_fr": "DTS Développement Web & Mobile",
        "degree_en": "DTS in Web & Mobile Development",
        "field_fr": "Développement Web & Mobile",
        "field_en": "Web & Mobile Development",
        "location_fr": "Dakar, Sénégal",
        "location_en": "Dakar, Senegal",
        "start_date": None,
        "end_date": None,
        "period_label_fr": "2025",
        "period_label_en": "2025",
        "description_fr": (
            "Formation pratique orientée projets couvrant le développement "
            "frontend, backend et mobile."
        ),
        "description_en": (
            "Hands-on project-oriented training covering frontend, backend and mobile development."
        ),
        "topics_fr": [
            "React & interfaces web modernes",
            "Node.js, Express & APIs REST",
            "React Native & Expo",
            "Git, GitHub & travail en équipe",
        ],
        "topics_en": [
            "React & modern web interfaces",
            "Node.js, Express & REST APIs",
            "React Native & Expo",
            "Git, GitHub & teamwork",
        ],
        "order": 0,
        "published": True,
    },
    {
        "natural_key": ("UNIPRO", "Licence professionnelle"),
        "kind": "degree",
        "institution": "UNIPRO",
        "degree_fr": "Licence professionnelle en Génie Informatique",
        "degree_en": "Professional Bachelor's Degree in Computer Science",
        "field_fr": "Génie Informatique",
        "field_en": "Computer Science",
        "location_fr": "Dakar, Sénégal",
        "location_en": "Dakar, Senegal",
        "start_date": None,
        "end_date": None,
        "period_label_fr": "2022",
        "period_label_en": "2022",
        "description_fr": (
            "Cursus universitaire en informatique couvrant l'algorithmique, "
            "l'architecture logicielle, les bases de données et les systèmes."
        ),
        "description_en": (
            "University computer science curriculum covering algorithms, "
            "software architecture, databases and systems."
        ),
        "topics_fr": [
            "Algorithmique & structures de données",
            "Génie logiciel & modélisation UML",
            "Bases de données relationnelles (SQL)",
            "Réseaux & sécurité informatique",
        ],
        "topics_en": [
            "Algorithms & data structures",
            "Software engineering & UML modeling",
            "Relational databases (SQL)",
            "Networks & computer security",
        ],
        "order": 1,
        "published": True,
    },
    {
        "natural_key": ("UNCHK", "Licence 2"),
        "kind": "degree",
        "institution": "UNCHK",
        "degree_fr": "Licence 2 Multimédia, Internet et Communication",
        "degree_en": "Second-year University Degree in Multimedia, Internet and Communication",
        "field_fr": "Multimédia, Internet et Communication",
        "field_en": "Multimedia, Internet and Communication",
        "location_fr": "Dakar, Sénégal",
        "location_en": "Dakar, Senegal",
        "start_date": None,
        "end_date": None,
        "period_label_fr": "2021 – 2022",
        "period_label_en": "2021 – 2022",
        "description_fr": ("Cursus universitaire en multimédia, internet et communication."),
        "description_en": ("University curriculum in multimedia, internet and communication."),
        "topics_fr": [],
        "topics_en": [],
        "order": 2,
        "published": True,
    },
    {
        "natural_key": ("Lycée Sergent Malamine Camara", "Baccalauréat"),
        "kind": "degree",
        "institution": "Lycée Sergent Malamine Camara",
        "degree_fr": "Baccalauréat",
        "degree_en": "High School Diploma (Baccalauréat)",
        "field_fr": "",
        "field_en": "",
        "location_fr": "Sénégal",
        "location_en": "Senegal",
        "start_date": None,
        "end_date": None,
        "period_label_fr": "2018 – 2019",
        "period_label_en": "2018 – 2019",
        "description_fr": "",
        "description_en": "",
        "topics_fr": [],
        "topics_en": [],
        "order": 3,
        "published": True,
    },
]

# ------------------------------------------------------------------ projects

PROJECT_EN = {
    "devstock": {
        "project_type_en": "Professional context",
        "period_en": "Professional context",
        "context_en": "At Dev'It, manual inventory management led to stock discrepancies and a lack of visibility on critical restocking thresholds.",
        "objectives_en": [
            "Digitize inbound, outbound and inter-warehouse transfer orders.",
            "Automatically compute critical restocking thresholds.",
            "Ensure quantity consistency during concurrent entries.",
        ],
        "architecture_description_en": "React frontend with Redux Toolkit, a Node.js/Express REST API with schema validation, and a transactional PostgreSQL database.",
        "architecture_nodes_en": [
            {
                "name": "Web Interface",
                "role": "Dashboards & data entry",
                "tech": "React / Tailwind CSS",
            },
            {
                "name": "State Management",
                "role": "Cache & synchronization",
                "tech": "Redux Toolkit / RTK Query",
            },
            {
                "name": "REST API",
                "role": "Validation & business rules",
                "tech": "Node.js / Express",
            },
            {
                "name": "Relational Database",
                "role": "ACID transactions & ledger",
                "tech": "PostgreSQL",
            },
        ],
        "key_features_en": [
            "Hierarchical catalog of items, batches and units",
            "Immutable log of stock movements with author and timestamp",
            "Stock rotation and valuation dashboards",
            "Role-based access control (Admin, Storekeeper, Auditor)",
        ],
        "challenges_en": [
            {
                "problem": "Concurrent updates of the same item by several operators.",
                "solution": "SQL transactions with row locking (`SELECT ... FOR UPDATE`) preventing any negative balance.",
            },
            {
                "problem": "Display smoothness on large catalogs.",
                "solution": "Indexed server-side pagination and pre-aggregation of stock levels.",
            },
        ],
        "metrics_verified_en": [
            {"label": "Domain", "value": "Inventory management"},
            {"label": "Integrity", "value": "ACID transactions"},
            {"label": "Access", "value": "Multi-role RBAC"},
        ],
    },
    "redflow": {
        "project_type_en": "Professional context",
        "period_en": "Professional context",
        "context_en": "Within the RED Team at Volkeno, users needed a reliable mobile tool in the field despite network outages.",
        "objectives_en": [
            "Provide a responsive touch interface on iOS and Android.",
            "Allow data entry and consultation offline via local cache.",
            "Automatically synchronize data when connectivity returns.",
        ],
        "architecture_description_en": "React Native / Expo client split into modules, local sync queue and REST API synchronization via RTK Query.",
        "architecture_nodes_en": [
            {
                "name": "Mobile App",
                "role": "iOS/Android touch interface",
                "tech": "React Native / Expo",
            },
            {"name": "Local Storage", "role": "Offline queue", "tech": "AsyncStorage"},
            {"name": "Sync State", "role": "Reconciliation & cache", "tech": "Redux Toolkit Query"},
            {
                "name": "Central API",
                "role": "JWT auth & REST endpoints",
                "tech": "Node.js / Express",
            },
        ],
        "key_features_en": [
            "Smooth mobile navigation and long-list virtualization",
            "Automatic sync queue in offline mode",
            "Persistent JWT authentication",
            "Task filtering by priority and status",
        ],
        "challenges_en": [
            {
                "problem": "Keeping the application fully usable without an active connection.",
                "solution": "Redux middleware intercepting offline mutations to replay them in an ordered queue when connectivity returns.",
            }
        ],
        "metrics_verified_en": [
            {"label": "Platforms", "value": "iOS & Android"},
            {"label": "Resilience", "value": "Offline-First"},
        ],
    },
    "nexus-engine": {
        "project_type_en": "Personal project",
        "period_en": "Engineering & Research",
        "context_en": "Architecture project aiming to structure a robust backend able to serve web and mobile clients simultaneously.",
        "objectives_en": [
            "Separate business logic from API and persistence adapters.",
            "Eliminate redundant SQL queries (N+1) with Django's ORM.",
            "Containerize services to ease continuous deployment.",
        ],
        "architecture_description_en": "Django REST Framework API behind Nginx, JWT authentication, PostgreSQL database and a Docker Compose environment.",
        "architecture_nodes_en": [
            {"name": "Reverse Proxy", "role": "HTTP routing", "tech": "Nginx / Docker"},
            {
                "name": "Backend API",
                "role": "Serializers & permissions",
                "tech": "Python / Django REST",
            },
            {"name": "Persistence", "role": "Strict relational model", "tech": "PostgreSQL"},
        ],
        "key_features_en": [
            "Granular permissions per resource and organization",
            "Pagination, multi-field filters and OpenAPI documentation",
            "SQL pre-loading (`select_related` / `prefetch_related`)",
        ],
        "challenges_en": [
            {
                "problem": "Proliferation of SQL queries on nested relational views.",
                "solution": "ORM audit and systematic optimization through eager joins and targeted indexes.",
            }
        ],
        "metrics_verified_en": [
            {"label": "Architecture", "value": "Decoupled & API-First"},
            {"label": "Containerization", "value": "Docker Compose"},
        ],
    },
    "bakeli-portal": {
        "project_type_en": "Training project",
        "period_en": "Training project",
        "context_en": "Developed during the DTS program at Bakeli to centralize GitHub submissions and mentor feedback.",
        "objectives_en": [
            "Centralize submission of projects and Git repositories.",
            "Provide a clear view of technical feedback and validations.",
        ],
        "architecture_description_en": "Modular React interface connected to an Express.js REST API and a MySQL relational database.",
        "architecture_nodes_en": [
            {
                "name": "SPA Interface",
                "role": "Tracking & submissions",
                "tech": "React / Tailwind CSS",
            },
            {"name": "API Server", "role": "Validation & comments", "tech": "Node.js / Express"},
            {"name": "Database", "role": "Profiles & evaluations", "tech": "MySQL"},
        ],
        "key_features_en": [
            "Progress tracking per module (Frontend, Backend, Mobile)",
            "GitHub link submissions with a mentor feedback thread",
            "Responsive interface for desktop and mobile",
        ],
        "challenges_en": [
            {
                "problem": "Presenting many evaluation criteria without cluttering navigation.",
                "solution": "Grouping by modules with progressive disclosure of details.",
            }
        ],
        "metrics_verified_en": [{"label": "Context", "value": "Bakeli DTS"}],
    },
}
# Contexte validé : Bakeli Connect réalisé pendant le DTS Bakeli.
CONTEXT_OVERRIDES = {
    "bakeli-portal": {
        "context_fr": "Développé pendant le DTS à Bakeli pour centraliser les rendus GitHub et les retours des mentors.",
        "period_fr": "Projet de formation",
    },
}

projects = []
for x in Project.objects.rewrite(False).order_by("order", "pk"):
    en = PROJECT_EN[x.pk]
    overrides = CONTEXT_OVERRIDES.get(x.pk, {})
    entry = {
        "id": x.pk,
        "slug": x.slug,
        "order": x.order,
        "title_fr": x.title_fr,
        "title_en": x.title_en,
        "tagline_fr": x.tagline_fr,
        "tagline_en": x.tagline_en,
        "category": x.category,
        "project_type_fr": x.project_type_fr,
        "project_type_en": en["project_type_en"],
        "organization": x.organization,
        "period_fr": overrides.get("period_fr", x.period_fr),
        "period_en": en["period_en"],
        "featured": x.featured,
        "published": x.published,
        "cover_image": str(x.cover_image) if x.cover_image else "",
        "summary_fr": x.summary_fr,
        "summary_en": x.summary_en,
        "context_fr": overrides.get("context_fr", x.context_fr),
        "context_en": en["context_en"],
        "objectives_fr": x.objectives_fr,
        "objectives_en": en["objectives_en"],
        "role_fr": x.role_fr,
        "role_en": x.role_en,
        "architecture_description_fr": x.architecture_description_fr,
        "architecture_description_en": en["architecture_description_en"],
        "architecture_nodes_fr": x.architecture_nodes_fr,
        "architecture_nodes_en": en["architecture_nodes_en"],
        "tech_stack": [s.pk for s in x.tech_stack.all()],
        "key_features_fr": x.key_features_fr,
        "key_features_en": en["key_features_en"],
        "challenges_fr": x.challenges_fr,
        "challenges_en": en["challenges_en"],
        "code_snippet": x.code_snippet,
        "metrics_verified_fr": x.metrics_verified_fr,
        "metrics_verified_en": en["metrics_verified_en"],
        "github_url": x.github_url,
        "demo_url": x.demo_url,
        "accent": x.accent,
        "has_case_study": x.has_case_study,
        "screenshots": [],
    }
    for img in x.screenshots.rewrite(False).order_by("order", "pk"):
        entry["screenshots"].append(
            {
                "image": str(img.image),
                "caption_fr": img.caption_fr,
                "caption_en": img.caption_en or img.caption_fr,
                "order": img.order,
            }
        )
    projects.append(entry)

# ------------------------------------------------------------------ articles

ARTICLES_EN = {
    "api-resiliente-django-postgresql": {
        "title_en": "Designing a Resilient REST API with Django & PostgreSQL",
        "summary_en": "Relational modeling, N+1 query prevention and clear HTTP contracts for durable APIs.",
        "category_en": "Software Architecture",
        "tags_en": ["Django", "PostgreSQL", "REST API", "Performance"],
        "content_en": """When designing an API meant to last, most technical debt often comes from hasty modeling of the relational domain.

### 1. Model before serializing
Every entity must have clear boundaries. In PostgreSQL, favoring integrity constraints directly in the schema (FOREIGN KEY, CHECK, composite indexes) prevents application-level inconsistencies.

### 2. Eliminate N+1 queries
In Django REST Framework, the ORM must be guided explicitly:
- Use `select_related` for direct foreign keys.
- Use `prefetch_related` for multiple relations.

```python
def get_queryset(self):
    return (
        StockMovement.objects
        .filter(warehouse_id=self.kwargs['warehouse_id'])
        .select_related('item', 'operator')
        .only('id', 'created_at', 'quantity', 'item__name', 'operator__email')
    )
```

### 3. Explicit HTTP errors
Every business exception must return a consistent HTTP status (400, 401, 403, 404, 409) with a uniform JSON format for web and mobile clients.""",
    },
    "offline-first-react-native": {
        "title_en": "Offline-First Mobile Architecture with React Native & RTK Query",
        "summary_en": "Ensuring continuous mobile use in the field despite intermittent connectivity.",
        "category_en": "Mobile Engineering",
        "tags_en": ["React Native", "Expo", "Offline-First", "Redux"],
        "content_en": """In the field, network connectivity is frequently intermittent. A mobile application permanently dependent on an immediate server response quickly becomes unusable.

### 1. Local source of truth
The application first records entries locally (AsyncStorage or SQLite), updates the interface instantly with a status indicator, then schedules the upload.

### 2. Synchronization queue
Every offline mutation is timestamped in a persistent queue. As soon as connectivity returns, actions are replayed sequentially with server-side validation.""",
    },
    "gestion-stock-sans-dette-technique": {
        "title_en": "Inventory Management: Avoiding Stock Conflicts",
        "summary_en": "SQL transactions, locking and immutable ledger in inventory management software.",
        "category_en": "Business Engineering",
        "tags_en": ["PostgreSQL", "Architecture", "Inventory Management", "Node.js"],
        "content_en": """Unlike content tolerant of eventual consistency, an inventory error in a stock management tool has a direct impact on the business.

### 1. The immutable ledger
Rather than only overwriting a quantity counter, every movement (inbound, outbound, adjustment) must be recorded in a timestamped immutable log.

### 2. Atomic transactions
When two operators validate an outbound movement simultaneously, PostgreSQL row locks guarantee that no negative stock can be recorded.""",
    },
}
articles = []
for x in Article.objects.rewrite(False).order_by("-published_at"):
    en = ARTICLES_EN[x.slug]
    articles.append(
        {
            "slug": x.slug,
            "title_fr": x.title_fr,
            "title_en": en["title_en"],
            "summary_fr": x.summary_fr,
            "summary_en": en["summary_en"],
            "category_fr": x.category_fr,
            "category_en": en["category_en"],
            "tags_fr": x.tags_fr,
            "tags_en": en["tags_en"],
            "published_at": str(x.published_at),
            "featured": x.featured,
            "published": x.published,
            "content_fr": x.content_fr,
            "content_en": en["content_en"],
            "cover_image": str(x.cover_image) if x.cover_image else "",
        }
    )

payload = {
    "site_settings": site_settings,
    "services": services,
    "principles": principles,
    "skills": skills,
    "experiences": experiences,
    "educations": educations,
    "projects": projects,
    "articles": articles,
}
OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{OUT} écrit ({OUT.stat().st_size} octets)")
