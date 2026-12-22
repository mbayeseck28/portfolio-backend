# Portfolio — Backend

API Django REST Framework du portfolio : contenu public bilingue (FR par
défaut, EN partout), back-office staff, contact, compteurs de vues et
analytics.

## Stack

- Python 3.12+, Django 5.2 LTS, Django REST Framework
- drf-spectacular (OpenAPI), djangorestframework-camel-case (API camelCase),
  django-modeltranslation (FR/EN), django-cors-headers, django-environ, Pillow
- SQLite en dev, PostgreSQL en prod (`DATABASE_URL`, psycopg 3)
- pytest + pytest-django + factory-boy, Ruff (lint + format)
- Gunicorn + Nginx en production

## Installation (développement)

```bash
# Python 3.12 via uv (recommandé)
uv venv .venv --python 3.12
.venv/Scripts/activate          # Windows ; source .venv/bin/activate sous Linux
uv pip install -r requirements/dev.txt

cp .env.example .env            # puis adapter les valeurs
python manage.py migrate
python manage.py seed_portfolio # importe les données du front (idempotent)
python manage.py createsuperuser
python manage.py runserver      # http://localhost:8000
```

Le front Vite proxyfie `/api` et `/media` vers `localhost:8000` — aucune
config CORS nécessaire en dev.

## Commandes

```bash
python manage.py migrate
python manage.py seed_portfolio [--data seed/portfolio_data.json] [--media-dir ../portfolio-web/src/assets/images]
python manage.py spectacular --file schema.yml --validate   # OpenAPI
pytest                                  # tests
ruff check . && ruff format --check .   # lint
python manage.py check --deploy         # audit sécurité (settings prod)
```

## Variables d'environnement (.env)

| Variable | Rôle | Requis |
|---|---|---|
| `SECRET_KEY` | Clé secrète Django (≥50 car. aléatoires) | oui |
| `DEBUG` | `True` en dev | oui |
| `ALLOWED_HOSTS` | Liste `h1,h2` | oui |
| `DATABASE_URL` | `postgres://user:pass@host:5432/db` | prod |
| `CSRF_TRUSTED_ORIGINS` | `https://exemple.com` | prod |
| `CORS_ALLOWED_ORIGINS` | Origines cross-domain autorisées | si cross-domain |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` / `EMAIL_USE_TLS` | SMTP (notifications contact) | prod |
| `DEFAULT_FROM_EMAIL` | Expéditeur des notifications | prod |

## Architecture

```
config/settings/{base,dev,prod}.py
apps/
  core/        modèles abstraits, pagination, permissions, throttles,
               conversion WebP, middleware langue, cache HTTP
  siteconfig/  SiteSettings (singleton pk=1), Service, Principle, Testimonial
  skills/      Skill (id slug "skill-react", M2M related_skills)
  projects/    Project (id slug "devstock"), ProjectImage, compteur de vues
  career/      Experience, Education
  blog/        Article (Markdown, read_time calculé)
  contact/     ContactMessage + endpoint public
  accounts/    login/logout/me (session Django + CSRF)
  analytics/   GET /api/admin/analytics/
```

Principes : vues minces, logique dans `services.py`, pas de dépendance
circulaire (`core` ne dépend de personne). `Project.id`/`Skill.id` sont des
slugs stables en lecture seule après création. Tous les textes affichés sont
traduits (`*_fr` / `*_en`, repli FR) ; langue via `?lang=fr|en`. Les listes
publiques n'exposent que `published=True`, paginées (`page`, `page_size`≤50).

## API (préfixe `/api/`)

- Lecture publique : `settings`, `projects(/{slug})`, `skills`,
  `experiences`, `educations`, `articles(/{slug})`, `services`,
  `testimonials`, `principles` — filtres `category`, `featured`, `q`.
- `POST /api/contact/` (honeypot `website`, throttlé) ;
  `POST /api/projects|articles/{slug}/view/` (idempotent par session).
- Auth staff : `POST /api/auth/login|logout`, `GET /api/auth/me/` (session +
  cookie CSRF).
- Back-office : CRUD `/api/admin/<resource>/` (IsStaffUser, multipart pour
  images/PDF) + `/api/admin/analytics/`.
- `/api/schema/` et `/api/docs/` en DEBUG uniquement.
- Lectures publiques : `Cache-Control: public, max-age=60` + ETag (304).

## Déploiement VPS Ubuntu (Gunicorn + Nginx + PostgreSQL + HTTPS)

```bash
sudo apt install python3.12 python3.12-venv postgresql nginx certbot python3-certbot-nginx
sudo -u postgres createdb portfolio && sudo -u postgres createuser portfolio -P

cd /srv/portfolio && python3.12 -m venv .venv && .venv/bin/pip install -r requirements/prod.txt
# .env : DEBUG=False, DATABASE_URL=postgres://…, ALLOWED_HOSTS=exemple.com,
#        CSRF_TRUSTED_ORIGINS=https://exemple.com, EMAIL_* …
.venv/bin/python manage.py migrate && .venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py seed_portfolio
```

**systemd** `/etc/systemd/system/portfolio.service` :

```ini
[Unit]
Description=Portfolio gunicorn
After=network.target

[Service]
User=portfolio
WorkingDirectory=/srv/portfolio
ExecStart=/srv/portfolio/.venv/bin/gunicorn config.wsgi:application \
    --bind 127.0.0.1:8000 --workers 3 --env DJANGO_SETTINGS_MODULE=config.settings.prod
Restart=always

[Install]
WantedBy=multi-user.target
```

**Nginx** (le build React dans `/srv/portfolio/front`) :

```nginx
server {
    server_name exemple.com;
    location /api/ { proxy_pass http://127.0.0.1:8000; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for; proxy_set_header X-Forwarded-Proto $scheme; proxy_set_header Host $host; }
    location /media/ { alias /srv/portfolio/media/; }
    location / { root /srv/portfolio/front; try_files $uri /index.html; }
}
```

```bash
sudo systemctl enable --now portfolio
sudo certbot --nginx -d exemple.com
```

**Sauvegardes** : `pg_dump` quotidien (cron) + archive `media/` ; conserver
`.env` hors du repo.
