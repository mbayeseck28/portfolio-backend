# Portfolio — Backend

API Django REST Framework bilingue FR/EN du portfolio : contenu public,
contact, authentification staff avec TOTP et back-office. SQLite par défaut
en développement, PostgreSQL en production.

## Documentation

Toute la documentation technique est centralisée dans [docs/](docs/README.md).

- [Guide technique : installation, environnement, API, sécurité et tests](docs/TECHNICAL.md)
- [Déploiement VPS, Nginx, sauvegardes et restauration](docs/DEPLOYMENT_VPS.md)

## Démarrage local rapide — PowerShell

Depuis `portfolio-backend`, après installation des dépendances et configuration
du `.env` selon le guide technique :

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

Sans activation :

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Garder ce terminal ouvert et lancer le frontend dans un autre terminal.
Ne pas versionner `.env`, les données locales ou les codes de secours TOTP.
