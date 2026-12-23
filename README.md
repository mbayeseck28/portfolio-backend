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

## Sécurité : double authentification (2FA)

TOTP (`django-otp`) : **obligatoire** pour tout compte staff — sur `/admin/`
Django (`OTPAdminSite`) comme sur l'API du back-office React. Un staff sans
appareil confirmé se connecte dans un état « enrôlement requis » qui
n'autorise **que** `/api/auth/otp/setup/` et `/api/auth/otp/confirm/` ;
toutes les routes `/api/admin/*` répondent 403 tant que la session n'a pas
`otp_verified` (permission `IsStaffUser`, `apps/core/permissions.py`). Le
front n'affiche que l'écran d'enrôlement dans cet état. Enrôlement : QR
code, code à 6 chiffres, puis 10 codes de secours à usage unique affichés
une seule fois.

**Enrôlement hors ligne (interface impossible ou compte bloqué)** :

```bash
python manage.py enroll_totp monuser            # QR ASCII + URI, puis demande le code
python manage.py enroll_totp monuser --no-input # affiche seulement QR + URI
```

Affiche le QR dans le terminal, vérifie le code saisi, confirme l'appareil
et imprime les 10 codes de secours.

Anti force brute, deux lignes de défense :
- throttle DRF `5/min` par IP sur `/api/auth/login/` ;
- `django-axes` : verrouillage après **5 échecs** par (compte + IP) pendant
  **1 h** — réponse `429` ; réinitialisé au premier succès. En prod axes
  lit l'IP réelle du visiteur dans `X-Forwarded-For`
  (`AXES_CLIENT_IP_CALLABLE` + `AXES_PROXY_COUNT`, `prod.py`) — sans ça il
  verrait `127.0.0.1` derrière Nginx.

Session : expiration après **30 min d'inactivité** (glissante,
`SESSION_COOKIE_AGE=1800` + `SESSION_SAVE_EVERY_REQUEST`), rotation de la clé
de session à la connexion (natif `login()`), cookies `HttpOnly` +
`SameSite=Lax` + `Secure` en prod.

**Récupération CLI (téléphone perdu)** :

```bash
python manage.py shell
>>> from django.contrib.auth import get_user_model
>>> u = get_user_model().objects.get(username='monuser')
>>> u.totpdevice_set.all().delete()      # supprime la 2FA
>>> u.staticdevice_set.all().delete()    # et les codes de secours
```

Le compte retombe en état « enrôlement requis » : relancer
`enroll_totp monuser` ou s'enrôler via le back-office.

Déverrouiller un compte verrouillé par axes :
`python manage.py axes_reset_username monuser` (ou `axes_reset` pour tout).

URL de l'admin : `ADMIN_URL` dans `.env` (défaut `admin/`). Les endpoints
`/api/schema/` et `/api/docs/` n'existent qu'en `DEBUG`.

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
    listen 443 ssl;
    http2 on;

    # Compression (brotli si le module nginx est installé — `apt install libnginx-mod-brotli`)
    gzip on;
    gzip_vary on;
    gzip_comp_level 5;
    gzip_min_length 1024;
    gzip_types text/css application/javascript application/json image/svg+xml font/woff2;
    brotli on;
    brotli_comp_level 5;
    brotli_types text/css application/javascript application/json image/svg+xml font/woff2;

    # En-têtes de sécurité (CSP : ajuster si analytics externe activé)
    add_header Content-Security-Policy "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'" always;
    add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header X-Content-Type-Options "nosniff" always;

    location /api/ { proxy_pass http://127.0.0.1:8000; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for; proxy_set_header X-Forwarded-Proto $scheme; proxy_set_header Host $host; }
    # /media : fichiers uploadés (webp/pdf uniquement) — jamais exécutables,
    # jamais HTML (anti-XSS via fichier renommé .html ou similaire)
    location ~ ^/media/.*\.(php|phtml|pl|py|cgi|exe|sh|svg|html?|js)$ { return 404; }
    location /media/ {
        alias /srv/portfolio/media/;
        add_header Content-Disposition "inline";
        add_header X-Content-Type-Options "nosniff" always;
        add_header Content-Security-Policy "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'" always;
    }
    location /assets/ { root /srv/portfolio/front; add_header Cache-Control "public, immutable, max-age=31536000"; }
    # Pages prérendues (npm run prerender) servies en priorité, sinon SPA.
    location / { root /srv/portfolio/front; try_files $uri $uri/index.html $uri.html /index.html; add_header Cache-Control "no-cache"; }
}
```

```bash
sudo systemctl enable --now portfolio
sudo certbot --nginx -d exemple.com
```

**Sauvegardes** : `pg_dump` quotidien (cron) + archive `media/` ; conserver
`.env` hors du repo.
