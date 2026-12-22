# Déploiement — VPS Ubuntu unique

Un seul serveur : Nginx (front statique prérendu + proxy `/api` + `/media`) → Gunicorn → Django/PostgreSQL. Domaine de référence : `mbayeseck.com` (adapter partout).

---

## 0. Ordre des opérations

1. DNS `A`/`AAAA` → IP du VPS.
2. PostgreSQL + utilisateur + base.
3. Code backend + `.env` + migrations + seed.
4. Gunicorn via systemd.
5. Front : `npm ci && npm run build && npm run prerender` → `dist/` vers `/srv/portfolio/front`.
6. Nginx + Certbot.
7. Sauvegardes + supervision + test de restauration.
8. **Phase noindex** → checklist de basculement.

---

## 1. PostgreSQL

```bash
sudo apt install postgresql
sudo -u postgres psql -c "CREATE USER portfolio WITH PASSWORD '***';"
sudo -u postgres psql -c "CREATE DATABASE portfolio OWNER portfolio;"
```

`DATABASE_URL=postgres://portfolio:***@127.0.0.1:5432/portfolio`

## 2. Backend

```bash
cd /srv/portfolio/api
python3 -m venv .venv && .venv/bin/pip install -r requirements/prod.txt
cp .env.example .env   # compléter — liste §7
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_portfolio
.venv/bin/python manage.py check_content        # garde-fou contenu — bloque si champs publics vides/[À COMPLÉTER]
.venv/bin/python manage.py check --deploy       # vérifie ALLOWED_HOSTS/CSRF/HSTS…
```

## 3. Gunicorn / systemd

`/etc/systemd/system/portfolio.service` :

```ini
[Unit]
Description=Portfolio Gunicorn
After=network.target postgresql.service

[Service]
User=portfolio
WorkingDirectory=/srv/portfolio/api
EnvironmentFile=/srv/portfolio/api/.env
ExecStart=/srv/portfolio/api/.venv/bin/gunicorn config.wsgi:application \
  --bind 127.0.0.1:8000 --workers 3 --timeout 30 --access-logfile -
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

## 4. Nginx

```nginx
server {
    listen 443 ssl;
    http2 on;
    server_name mbayeseck.com www.mbayeseck.com;
    # ssl_certificate* : posés par certbot

    gzip on; gzip_types text/css application/javascript application/json image/svg+xml;
    gzip_min_length 1024;
    # Si ngx_brotli installé :
    # brotli on; brotli_types text/css application/javascript application/json image/svg+xml;

    # --- Phase 1 : noindex global. Retirer ces 2 lignes à la bascule ---
    add_header X-Robots-Tag "noindex, nofollow" always;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
    location /media/ {
        alias /srv/portfolio/api/media/;
        add_header X-Content-Type-Options nosniff;
        location ~* \.(php|pl|py|cgi|exe|sh|svg|html?|js)$ { return 404; }
    }
    location /assets/ {
        root /srv/portfolio/front;
        add_header Cache-Control "public, immutable, max-age=31536000";
    }
    location / {
        root /srv/portfolio/front;
        try_files $uri $uri/index.html $uri.html /index.html;
        add_header Cache-Control "no-cache";
    }
}
server { listen 80; server_name mbayeseck.com www.mbayeseck.com; return 301 https://$host$request_uri; }
```

`robots.txt` phase 1 (`/srv/portfolio/front/robots.txt`) : `User-agent: *\nDisallow: /` — remplacer par `Disallow: /admin/` à la bascule.

## 5. Certbot

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d mbayeseck.com -d www.mbayeseck.com
sudo certbot renew --dry-run
```

## 6. E-mail

### Variables (`.env`)

```
EMAIL_HOST=smtp.<fournisseur>
EMAIL_PORT=587
EMAIL_HOST_USER=<compte smtp>
EMAIL_HOST_PASSWORD=<mot de passe applicatif>
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=noreply@mbayeseck.com
```

### Test d'envoi

```bash
.venv/bin/python manage.py sendtestemail seckm105@gmail.com
# Puis bout en bout : POST /api/contact/ (vrai message, website vide) →
# un ContactMessage est créé et notify_contact émet 1 e-mail.
# Le honeypot ne bloque QUE si « website » est rempli (bots).
```

### DNS à créer (zone du domaine)

| Type | Nom | Valeur |
|---|---|---|
| TXT | `@` | `v=spf1 include:_spf.<fournisseur> ~all` — ex. OVH `include:mx.ovh.net`, Gmail/Google Workspace `include:_spf.google.com`, Hostinger `include:_spf.mail.hostinger.com` |
| TXT | `<sélecteur>._domainkey` | clé publique DKIM **fournie par le fournisseur SMTP** dans sa console (ex. `selector1._domainkey`, `google._domainkey`) |
| TXT | `_dmarc` | `v=DMARC1; p=quarantine; rua=mailto:seckm105@gmail.com` (passer à `p=reject` après quelques semaines) |
| MX | `@` | selon le fournisseur si boîte sur le domaine |

## 7. Variables de production (sans les secrets)

`SECRET_KEY` · `DEBUG=False` · `DJANGO_SETTINGS_MODULE=config.settings.prod` · `ALLOWED_HOSTS=mbayeseck.com,www.mbayeseck.com` · `CSRF_TRUSTED_ORIGINS=https://mbayeseck.com,https://www.mbayeseck.com` · `CORS_ALLOWED_ORIGINS=` (vide — même domaine) · `DATABASE_URL` · `ADMIN_URL=<chemin-obscurci>/` · `EMAIL_*` (§6) · `DEFAULT_FROM_EMAIL` · `AXES_*` si surchargés.

Vérifications : `manage.py check --deploy` + `check_content` + `curl -I https://mbayeseck.com/api/health/`.

## 8. Sauvegardes + TEST DE RESTAURATION

Cron quotidien `/srv/portfolio/backup.sh` :

```bash
pg_dump -Fc portfolio > /srv/backups/portfolio-$(date +%F).dump
tar czf /srv/backups/media-$(date +%F).tgz -C /srv/portfolio/api media
find /srv/backups -mtime +30 -delete
```

**Test de restauration à exécuter une fois par mois** (sinon la sauvegarde n'existe pas) :

```bash
createdb -U postgres portfolio_restore
pg_restore -U postgres -d portfolio_restore /srv/backups/portfolio-<date>.dump
sudo -u postgres psql -c "SELECT count(*) FROM projects_project;" portfolio_restore  # > 0
mkdir -p /tmp/media-restore && tar xzf /srv/backups/media-<date>.tgz -C /tmp/media-restore
ls /tmp/media-restore | head   # fichiers présents
dropdb -U postgres portfolio_restore
```

## 9. Supervision

- `systemctl status portfolio`, `journalctl -u portfolio -f`.
- Sonde externe (UptimeRobot / Healthchecks.io) sur `https://mbayeseck.com/api/health/` → `{"status":"ok","db":"ok"}`.
- Cron Healthchecks sur `backup.sh` (`curl -fsS https://hc-ping.com/<uuid>` en fin de script).

## 10. Checklist de basculement noindex → indexable

- [ ] `check_content` passe (0 violation)
- [ ] `sendtestemail` reçu + `POST /api/contact/` notifie
- [ ] `prerender` regénéré avec `API_URL`/`SITE_URL` de prod
- [ ] Retirer `add_header X-Robots-Tag "noindex, nofollow"` du bloc Nginx
- [ ] `robots.txt` : `Disallow: /` → `Disallow: /admin/`
- [ ] `sudo nginx -t && sudo systemctl reload nginx`
- [ ] SPF/DKIM/DMARC propagés (`dig TXT mbayeseck.com`)
- [ ] Restauration testée une fois
- [ ] Sonde `/api/health/` active
- [ ] Soumettre `https://mbayeseck.com/sitemap.xml` à Search Console (générer si absent)
