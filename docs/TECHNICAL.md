# Guide technique — Backend

[Index documentaire](README.md) · [Déploiement et exploitation](DEPLOYMENT_VPS.md)

Les commandes ci-dessous s'exécutent depuis la racine `portfolio-backend`,
pas depuis le dossier `docs/`.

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

### Windows — PowerShell

Exécuter depuis le dossier `portfolio-backend`, sans recopier le préfixe
`PS ...>` ou `$` du terminal. À la première installation :

```powershell
uv venv .venv --python 3.12
.\.venv\Scripts\Activate.ps1
uv pip install -r requirements/dev.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_portfolio
python manage.py createsuperuser
python manage.py runserver
```

Ne copier `.env.example` vers `.env` que si `.env` n'existe pas encore,
pour conserver la configuration locale. Adapter ensuite ses valeurs.

Pour les démarrages suivants, dans un terminal backend :

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

**Sans activation**, notamment si PowerShell refuse l'exécution du script :

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Cette commande utilise directement le Python du projet, sans modifier la
politique de sécurité PowerShell. Pour installer les dépendances avec pip :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements/dev.txt
```

### Linux / macOS — Bash ou Zsh

```bash
# Python 3.12 via uv (recommandé)
uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements/dev.txt

cp .env.example .env            # puis adapter les valeurs
python manage.py migrate
python manage.py seed_portfolio # importe les données du front (idempotent)
python manage.py createsuperuser
python manage.py runserver      # http://localhost:8000
```

Le front Vite proxyfie `/api` et `/media` vers `localhost:8000` — aucune
config CORS nécessaire en dev.

### Activation selon le terminal

| Terminal | Commande depuis `portfolio-backend` |
|---|---|
| PowerShell (Windows) | `.\.venv\Scripts\Activate.ps1` |
| Invite de commandes Windows (CMD) | `.venv\Scripts\activate.bat` |
| Git Bash (Windows) | `source .venv/Scripts/activate` |
| Bash / Zsh (Linux, macOS) | `source .venv/bin/activate` |

Pour quitter l'environnement activé : `deactivate`.

### Lancer le frontend et le backend ensemble

Garder deux terminaux ouverts : le premier lance Django sur le port 8000,
le second lance Vite depuis `portfolio-web` :

```powershell
npm run dev
```

Ouvrir l'adresse affichée par Vite (port 3000 par défaut). Ne pas arrêter
Django pendant l'utilisation du frontend : l'API, les images `/media/`
et la connexion administrateur en dépendent.

### Dépannage local

- **`source : Le terme « source » n'est pas reconnu`** : le terminal est
  PowerShell, pas Bash. Utiliser `.\.venv\Scripts\Activate.ps1` ; ne pas
  préfixer cette commande par `source`.
- **`ModuleNotFoundError: No module named 'modeltranslation'`** : vérifier
  le Python utilisé avec `python -c "import sys; print(sys.executable)"`.
  Il doit pointer vers `.venv`. Utiliser directement
  `.\.venv\Scripts\python.exe manage.py runserver` et, si nécessaire,
  installer les dépendances avec la commande pip ci-dessus.
- **Vite affiche `http proxy error` / `ECONNREFUSED` sur `/api/` ou
  `/media/`** : vérifier que Django tourne et écoute sur le port 8000.
  Depuis PowerShell :

  ```powershell
  Invoke-RestMethod http://127.0.0.1:8000/api/health/
  ```

  Une connexion refusée indique que le backend n'est pas joignable ;
  ce n'est pas une erreur de mot de passe administrateur.
- **Script PowerShell bloqué par la politique d'exécution** : utiliser le
  lancement sans activation ci-dessus, sans désactiver les protections.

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

Django charge `portfolio-backend/.env` ; les variables déjà définies par le
processus (terminal, systemd, CI) restent prioritaires. Ne pas mettre les
secrets du backend dans le frontend, ni versionner les fichiers `.env` réels.
Redémarrer Django ou Gunicorn après modification. Les valeurs existantes du
`.env` local ne sont pas remplacées par la mise à jour du projet.

Paramètres supplémentaires, avec leurs valeurs par défaut :

| Variable | Valeur | Rôle |
|---|---|---|
| `ADMIN_URL` | `admin/` | Chemin de l'administration Django, avec slash final ; adapter aussi Nginx |
| `SESSION_COOKIE_AGE` | `1800` | Durée de session en secondes |
| `AXES_FAILURE_LIMIT` | `5` | Nombre d'échecs avant verrouillage |
| `AXES_COOLOFF_TIME` | `1` | Durée du verrouillage en heures |
| `NUM_PROXIES` | `1` | Nombre de proxies de confiance pour DRF en production |
| `AXES_PROXY_COUNT` | `1` | Nombre de proxies de confiance pour Axes en production |

Configurer ces nombres de proxies selon la topologie réellement déployée ;
une valeur incorrecte peut fausser l'adresse IP utilisée pour les limitations.
En production, les protections TLS, cookies sécurisés et `DEBUG=False`
restent imposées par `config.settings.prod`, pas désactivables via `.env`.
Le module `DJANGO_SETTINGS_MODULE` doit être sélectionné dans l'environnement
du processus avant le lancement de Django (ou via `--settings`), et pas
uniquement ajouté au fichier `.env` chargé par les settings eux-mêmes.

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
  notifications/  compteurs persistants et alertes e-mail contact/CV/connexion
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

## Notifications e-mail administrateur

### Événements

| Événement | Comportement |
|---|---|
| Contact valide (`POST /api/contact/`) | Enregistrement en base puis tentative d'envoi du message au propriétaire ; honeypot et limite contact conservés |
| Demande de CV (`GET /api/resume/download/`) | Réponse PDF en pièce jointe ; un e-mail au maximum par IP et fenêtre, plus un plafond global horaire |
| Deux échecs de connexion consécutifs | Une alerte au deuxième échec pour le couple compte + IP ; mots de passe et TOTP invalides couverts sur l'API et Django admin |

`ADMIN_NOTIFICATION_EMAIL` accepte une adresse ou plusieurs adresses nues
séparées par des virgules, pour les trois événements. Les espaces, entrées
vides et doublons exacts sont supprimés ; toutes les adresses sont validées
avant l'envoi. Une entrée invalide bloque l'envoi et produit un avertissement,
sans faire échouer l'action utilisateur. Les destinataires sont visibles
ensemble dans le champ To du même e-mail.

Si la liste est vide, le repli utilise l'adresse publique des paramètres du
site puis `DEFAULT_FROM_EMAIL`. L'adresse d'un compte staff n'est pas
automatiquement utilisée. Exemple privé dans `.env` :

```dotenv
ADMIN_NOTIFICATION_EMAIL=owner@example.com,backup@example.com
```

Redémarrer Django après modification. Le domaine de l'expéditeur doit toujours
être vérifié dans Resend ; cette liste ne contourne pas un refus de domaine.

Pour le contact, `notification_sent_at` indique l'acceptation par le backend
d'envoi, pas la remise finale. Une valeur nulle permet d'identifier dans
Django admin les messages en attente ou les anciens messages sans suivi.
Une panne SMTP ne supprime pas le contact et conserve une réponse 201 claire.
La migration `contact.0002_contactmessage_notification_sent_at` est requise.
La configuration Resend SMTP, le DNS et la commande Django `sendtestemail`
sont détaillés dans le [guide VPS, section e-mail](DEPLOYMENT_VPS.md#6-e-mail--resend-en-smtp).

Les compteurs de notification sont dans l'application `apps.notifications`,
partagés en base entre les processus, indépendamment du cache local et du
verrouillage Axes. Appliquer la nouvelle migration avant utilisation :

```powershell
python manage.py migrate
```

Une demande intermédiaire de code TOTP ne compte pas comme un échec et ne
remet pas le compteur à zéro. Une connexion réussie remet à zéro le compteur
du couple compte + IP ; sinon il expire à la fin de sa fenêtre. Après la
première alerte, les échecs suivants de la même série ne renvoient pas de mail.
Le plafond global reste applicable même après une connexion réussie.
L'IP est résolue par le même mécanisme que django-axes ; vérifier la
configuration des proxies de confiance avant mise en production.

Le mail de sécurité contient la date UTC, le compte ciblé et l'IP, jamais le
mot de passe ni le code TOTP. Les clés de compteur stockées sont des empreintes,
pas les valeurs brutes compte/IP. Les fenêtres expirées sont renouvelées à
leur prochaine utilisation ; elles ne constituent pas un journal d'audit.

Un `HEAD`, un CV absent et les demandes répétées dédupliquées ne déclenchent
pas d'e-mail. Le PDF reste téléchargeable lorsque le plafond d'e-mails est
atteint. L'événement signifie « demande reçue par le serveur », pas « fichier
enregistré sur le poste ». Les accès directs à un ancien lien `/media/cv/`
ne passent pas par cet endpoint et ne sont pas notifiés. Le bouton frontend
et l'URL de CV publique renvoyée par l'API utilisent désormais cet endpoint.
L'impression du CV depuis le navigateur n'est pas un téléchargement notifié.

### Template commun et thème clair

Les trois événements passent par `apps.notifications.services.send_notification`
et utilisent `apps/notifications/templates/notifications/email.html`. Chaque
e-mail est envoyé en `multipart/alternative` : texte brut et version HTML,
sans changer les règles de destinataire, de déduplication ou de verrouillage.

Le template reprend la palette claire du frontend (`src/index.css`) : fond
crème `#f4f1e9`, surface `#fbf9f3`, texte `#1c1a15`, accent indigo `#3b49d8`
et bordures `#ddd8c9`. La marque provient du nom configuré dans les paramètres
du site, avec repli sur « Portfolio ». Les variantes Contact, CV et Sécurité
partagent le même cadre et adaptent le titre et le texte d'introduction.

La mise en page repose sur des tableaux de présentation et des styles inline,
avec une largeur fluide plafonnée à 600 px. Georgia et Arial servent de polices
de repli pour évoquer Fraunces et Instrument Sans sans charger de ressource
externe. Aucun script, pixel de suivi, image distante ni police distante n'est
nécessaire. Les contenus visiteurs sont échappés par Django, y compris les
noms, sujets et identifiants de connexion. Les retours à la ligne sont conservés.

Les rendus sont contrôlés dans Chromium à 375 et 1280 px, avec vérification des
textes longs. Cela ne remplace pas un essai dans Gmail, Outlook ou Apple Mail :
certains clients modifient les polices, les arrondis ou les couleurs en mode
sombre malgré l'indication de thème clair. Aucun essai réel de livraison n'est
réalisé automatiquement.

### Configuration dans le `.env` backend uniquement

| Variable | Défaut | Usage |
|---|---|---|
| `ADMIN_NOTIFICATION_EMAIL` | vide | Adresse privée destinataire, avec les replis ci-dessus |
| `NOTIFICATION_WINDOW_SECONDS` | `3600` | Fenêtre de déduplication par IP CV et de comptage compte/IP des échecs |
| `RESUME_NOTIFICATION_MAX_PER_HOUR` | `10` | Plafond global de mails CV par fenêtre d'une heure |
| `LOGIN_NOTIFICATION_MAX_PER_HOUR` | `10` | Plafond global de mails de sécurité par fenêtre d'une heure |
| `EMAIL_TIMEOUT` | `10` | Timeout réseau SMTP, en secondes |
| `EMAIL_BACKEND` | console en dev | Choix du backend mail en développement ; SMTP est imposé en production |

Les durées doivent être strictement positives ; un plafond horaire de `0`
suspend les e-mails de la catégorie correspondante sans bloquer l'action.
Les plafonds comptent les tentatives d'envoi, y compris en cas d'échec SMTP.

En développement, le backend console affiche les messages dans le terminal,
**sans livraison dans une boîte mail**. Pour essayer le SMTP réel localement,
renseigner dans `.env` les valeurs de son fournisseur :

```dotenv
ADMIN_NOTIFICATION_EMAIL=notifications@example.com
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=portfolio@example.com
EMAIL_TIMEOUT=10
```

Cet exemple vise SMTP STARTTLS (habituellement port 587), pas SSL implicite
sur le port 465. Pour ce dernier, définir `EMAIL_USE_TLS=False` et
`EMAIL_USE_SSL=True` (défaut SSL : `False`) ; ne pas activer les deux à la fois.
Le fournisseur doit autoriser l'expéditeur ; configurer ses
exigences SPF/DKIM/DMARC pour la délivrabilité. Ne pas recopier ces secrets
dans le frontend ou dans les guides. Redémarrer Django après modification.

Les envois sont synchrones, avec timeout, sans file de tâches ni relance
automatique. Un échec SMTP ne bloque pas le contact, le téléchargement ou
la réponse d'authentification. Les tests utilisent la boîte mail en mémoire :
ils ne prouvent pas la livraison chez un fournisseur réel. Tout essai
avec une adresse réelle doit être déclenché explicitement par l'opérateur.

## Vérifications et contenu

Depuis la racine du backend, avec l'environnement virtuel actif :

```powershell
python -m pytest
python -m ruff check .
python -m ruff format --check .
python manage.py check
python manage.py check_content
python -m pip_audit
```

`check_content` doit être exécuté sur la base cible : il refuse les textes
publics incomplets et placeholders. Ne pas inventer de dates ni contourner
ce garde-fou. Les résultats de tests ou d'audit doivent être accompagnés de
leur date et de leur commande ; ce guide ne certifie pas un déploiement.

La CI backend se déclenche actuellement sur les push `dev`/`main` et sur les
pull requests. Son smoke test `check_content` accepte le code 1 du seed
incomplet : ce n'est pas une validation de contenu de production.

## Déploiement et exploitation

Le [guide VPS](DEPLOYMENT_VPS.md) est l'unique procédure de référence pour
PostgreSQL, Gunicorn, systemd, Nginx, TLS, la CSP, les sauvegardes et la
restauration. Ne pas maintenir une seconde configuration Nginx ici.

- Utiliser `config.settings.prod` en production et exécuter `collectstatic`.
- La CSP publique provient de l'artefact frontend `dist/nginx-csp.conf`.
- Django émet sa propre CSP pour l'administration et les réponses API.
- `scripts/restore-test.sh` propose une restauration locale et un mode
  `BACKUP_REMOTE` via rclone. La disponibilité du stockage, le chiffrement
  et une restauration distante doivent être vérifiés sur l'environnement cible.
- Les URL et les branches citées dans le guide VPS sont des paramètres à
  adapter ; aucune mise en ligne n'est déclenchée par la lecture du guide.

Voir aussi l'[index documentaire](README.md) et le
[guide frontend](../../portfolio-web/docs/TECHNICAL.md) dans le workspace complet.
