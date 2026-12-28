# Déploiement — VPS Ubuntu unique

[Index documentaire](README.md) · [Guide technique backend](TECHNICAL.md)

Ce guide décrit une procédure à adapter et à vérifier sur l'environnement cible.
Il ne constitue pas une preuve de déploiement ni de sauvegarde distante réussie.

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
.venv/bin/python manage.py collectstatic --noinput   # static admin → /srv/portfolio/api/staticfiles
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

    # --- Phase 1 : noindex. RETIRER à la bascule ---
    # Règle Nginx : un location avec SON PROPRE add_header n'hérite PAS des
    # add_header du bloc server → noindex redéclaré là où add_header existe.
    add_header X-Robots-Tag "noindex, nofollow" always;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        # Pas de add_header ici → hérite le noindex du server ;
        # CSP émise par Django (default-src 'none') passe telle quelle.
    }
    # --- Django admin (OTPAdminSite) : proxifié, SANS add_header local ---
    # → un SEUL Content-Security-Policy, celui de Django (script-src
    #   'unsafe-inline' confiné à ce préfixe). Ne JAMAIS ajouter l'include
    #   nginx-csp.conf ici : deux CSP s'appliqueraient cumulativement.
    location /admin/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        # OPTIONNEL — restriction par IP (recommandé). Une ligne allow par
        # IP autorisée (box/fixe/VPN) ; décommenter et adapter :
        # allow 41.82.x.x;      # box domicile
        # allow 154.124.x.x;    # bureau
        # deny all;
    }
    location /static/ {
        alias /srv/portfolio/api/staticfiles/;   # admin CSS/JS (collectstatic)
        add_header Cache-Control "public, immutable, max-age=86400";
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
        add_header X-Robots-Tag "noindex, nofollow" always;  # phase 1 — retirer à la bascule
        # CSP — générée par `npm run csp:hash` (chaîné dans npm run prerender)
        # dans dist/nginx-csp.conf, livrée avec le build : le hash du script
        # thème n'est jamais écrit à la main. Référence :
        #   default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline';
        #   script-src 'self' 'sha256-<calculé>'; font-src 'self'; connect-src 'self';
        #   frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'
        include /srv/portfolio/front/nginx-csp.conf;
    }
}
server { listen 80; server_name mbayeseck.com www.mbayeseck.com; return 301 https://$host$request_uri; }
```

`robots.txt` phase 1 (`/srv/portfolio/front/robots.txt`) : `User-agent: *\nDisallow: /` — remplacer par `Disallow: /admin/` à la bascule.

> **Analytics** : si `VITE_PLAUSIBLE_DOMAIN` est activé, `src/utils/analytics.ts` injecte `https://plausible.io/js/script.js` → ajouter `https://plausible.io` à `script-src` et `connect-src` de la CSP (sinon le script est bloqué). Inactif par défaut.
>
> **Hash CSP automatique** : `npm run csp:hash` (chaîné dans `npm run prerender`) extrait le script thème d'`index.html`, écrit `scripts/csp-theme-hash.txt` (commité) et `dist/nginx-csp.conf` (inclus par Nginx ci-dessus). Si le script inline change sans régénération, le test `src/test/csp-hash.test.ts` échoue → le pipeline casse avant tout déploiement. Tout nouveau script inline exécutable est refusé par le test (inventaire = 1 seul : le thème).

## 4b. Durcissement réseau

### Rate limiting Nginx (1re ligne, devant le throttle DRF)

Dans le bloc `http {}` (`/etc/nginx/nginx.conf`) :

```nginx
limit_req_zone $binary_remote_addr zone=portfolio_auth:10m rate=5r/m;
limit_req_zone $binary_remote_addr zone=portfolio_contact:10m rate=2r/m;
```

Dans le `server {}` du site :

```nginx
location = /api/auth/login/ {
    limit_req zone=portfolio_auth burst=3 nodelay;
    limit_req_status 429;
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
}
location = /api/contact/ {
    limit_req zone=portfolio_contact burst=2 nodelay;
    limit_req_status 429;
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
}
```

### Pare-feu : UFW (SSH par clé uniquement avant)

```bash
# Vérifier d'abord : PasswordAuthentication no + clé installée, sinon lockout.
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp comment 'ssh'
sudo ufw allow 80/tcp comment 'http -> https'
sudo ufw allow 443/tcp comment 'https'
sudo ufw enable
```

### fail2ban — jail Nginx pour les scans /admin/ et les 429 répétés

`/etc/fail2ban/filter.d/portfolio-nginx.conf` :

```ini
[Definition]
# Sondes WordPress/scanners et accès directs à l'URL admin obscurcie ratée
failregex = ^<HOST> .* "(GET|POST|HEAD) /(wp-|xmlrpc|\.env|\.git|phpmyadmin|vendor/|server-status)
            ^<HOST> .* "POST /api/auth/login/" .*" 429
ignoreregex =
```

`/etc/fail2ban/jail.d/portfolio.conf` :

```ini
[portfolio-nginx]
enabled = true
port = http,https
filter = portfolio-nginx
logpath = /var/log/nginx/access.log
maxretry = 5
findtime = 600
bantime = 3600
```

### IP réelle du visiteur (axes + throttles)

`prod.py` lit `X-Forwarded-For` via `AXES_CLIENT_IP_CALLABLE` +
`AXES_IPWARE_PROXY_COUNT` ; DRF via `NUM_PROXIES`.

**Directive exacte** — l'en-tête doit être *complété*, pas repris du
client :

```nginx
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
```

`$proxy_add_x_forwarded_for` = XFF du client **+ REMOTE_ADDR ajouté en
dernière position**. Un client qui forge `X-Forwarded-For: 9.9.9.9`
produit « 9.9.9.9, <IP réelle> » : `client_ip` lit le dernier hop —
l'IP réelle — l'entrée forgée est ignorée (prouvé par
`test_axes_ignores_client_forged_xff` : `AccessAttempt` enregistre
l'IP réelle, jamais la forgée). Variante encore plus stricte :

```nginx
proxy_set_header X-Forwarded-For $remote_addr;   # jette tout XFF entrant
```

### Variante Cloudflare devant le VPS

```nginx
# Dans server {} — Cloudflare est le 1er proxy de confiance, Nginx le 2e
set_real_ip_from 173.245.48.0/20;   # plages CF à jour : https://www.cloudflare.com/ips/
set_real_ip_from 103.21.244.0/22;
set_real_ip_from 103.22.200.0/22;
set_real_ip_from 103.31.4.0/22;
set_real_ip_from 141.101.64.0/18;
set_real_ip_from 108.162.192.0/18;
set_real_ip_from 190.93.240.0/20;
set_real_ip_from 188.114.96.0/20;
set_real_ip_from 197.234.240.0/22;
set_real_ip_from 198.41.128.0/17;
set_real_ip_from 162.158.0.0/15;
set_real_ip_from 104.16.0.0/13;
set_real_ip_from 104.24.0.0/14;
set_real_ip_from 172.64.0.0/13;
set_real_ip_from 131.0.72.0/22;
# ... + les plages IPv6 publiées par Cloudflare
real_ip_header CF-Connecting-IP;
```

`.env` côté Django : `AXES_PROXY_COUNT=2` (Cloudflare + Nginx). Avec
`real_ip_header` actif, Nginx réécrit `REMOTE_ADDR` à l'IP du visiteur et
le `X-Forwarded-For` envoyé à Gunicorn contient « client, client » — les
deux hops de confiance mènent au bon client. `NUM_PROXIES` DRF reste 1.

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

`SECRET_KEY` · `DEBUG=False` · `DJANGO_SETTINGS_MODULE=config.settings.prod` · `ALLOWED_HOSTS=mbayeseck.com,www.mbayeseck.com` · `CSRF_TRUSTED_ORIGINS=https://mbayeseck.com,https://www.mbayeseck.com` · `CORS_ALLOWED_ORIGINS=` (vide — même domaine) · `DATABASE_URL` · `ADMIN_URL=<chemin-obscurci>/` · `EMAIL_*` (§6) · `DEFAULT_FROM_EMAIL` · `AXES_PROXY_COUNT=1` (2 si Cloudflare, §4b).

Vérifications : `manage.py check --deploy` + `check_content` + `curl -I https://mbayeseck.com/api/health/`.

## 8. Sauvegardes + TEST DE RESTAURATION

Cron quotidien `/srv/portfolio/backup.sh` :

`/srv/portfolio/backup.sh` complet — dump + media + copie chiffrée hors serveur
(rclone → stockage objet) + rétention + alerte échec :

```bash
#!/usr/bin/env bash
# backup.sh — cron quotidien (ex: 0 3 * * * /srv/portfolio/backup.sh)
# Prérequis : `rclone config` → remote "backup" (S3/Backblaze B2/Scaleway OS).
# rclone chiffre au repos si remote crypt: configuré — sinon activer le
# chiffrement côté bucket (SSE) et garder le bucket PRIVÉ.
set -euo pipefail
DATE=$(date +%F)
DIR=/srv/backups
HC_FAIL="https://hc-ping.com/<uuid>/fail"   # Healthchecks.io (ou équivalent)
HC_OK="https://hc-ping.com/<uuid>"

trap 'curl -fsS -m 10 "$HC_FAIL" >/dev/null || true' ERR

mkdir -p "$DIR"
pg_dump -Fc portfolio > "$DIR/portfolio-$DATE.dump"
tar czf "$DIR/media-$DATE.tgz" -C /srv/portfolio/api media

# Copie hors serveur : si le VPS brûle, la sauvegarde locale brûle avec.
rclone copy "$DIR" backup:portfolio-backups --include "*-$DATE.*"

# Rétention : 30 jours local + 90 jours distant (ajuster au stockage).
find "$DIR" -mtime +30 -delete
rclone delete --min-age 90d backup:portfolio-backups

curl -fsS -m 10 "$HC_OK" >/dev/null   # pas de ping = alerte Healthchecks
```

**Vérifier que la copie distante est réellement chiffrée** (pas documentée — prouvée) :

```bash
# Remote "crypt:" configuré : les NOMS et le CONTENU sont chiffrés sur le bucket.
rclone lsd backup:                    # crypt remote : noms lisibles via la config
rclone lsd <remote-brut>:<bucket>     # même bucket vu sans crypt → noms illisibles (ex. "9f3k…bin")
rclone cat <remote-brut>:<bucket>/<fichier> | head -c 60 | xxd   # contenu chiffré = octets illisibles
rclone cat backup:portfolio-backups/portfolio-<date>.dump | head -c 20 | xxd  # via crypt → en-tête PGDMP lisible
# Alternative sans crypt: chiffrement serveur (SSE-S3/SSE-KMS) →
# aws s3api head-object → ServerSideEncryption: AES256 (ou équivalent chez B2/OS)
```

**Restaurer depuis la copie distante** : `BACKUP_REMOTE=backup:portfolio-backups ./scripts/restore-test.sh` — le script rapatrie le dernier dump chiffré via rclone (déchiffrement transparent du remote `crypt:`) puis suit la même procédure.

> **Contrainte de version PostgreSQL** : `pg_restore` accepte les dumps des
> versions ≤ la sienne, mais **jamais** une version plus récente. Le dump
> `-Fc` d'un PostgreSQL 16 ne peut être restauré que sur ≥16. Règle :
> restaurer sur une version ≥ celle du serveur sauvegardé ; en cas de
> migration majeure, `pg_upgrade` côté serveur puis nouvelle baseline de dump.

**Test de restauration planifié** — le script `scripts/restore-test.sh` du dépôt
fait tout : `pg_restore` dans une base temporaire → `manage.py check` →
comptages → extraction media. Cron mensuel sur le VPS :

```cron
0 5 1 * * cd /srv/portfolio/api && SRC_DB=portfolio ./scripts/restore-test.sh >> /var/log/restore-test.log 2>&1 || curl -fsS -m 10 https://hc-ping.com/<uuid>/fail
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

## 11. Mise en place du pipeline de déploiement (une seule fois)

Ordre exact — **l'API d'abord, le front ensuite** (le prérendu lit l'API live).

### 11a. Dépôt backend privé (aujourd'hui : aucun remote)

```bash
# Sur GitHub : New repository "portfolio-backend" → PRIVATE, aucun README.
cd portfolio-backend
git remote add origin git@github.com:<toi>/portfolio-backend.git
git push -u origin dev
```

### 11b. Clé de déploiement en lecture seule sur le VPS

Le serveur doit pouvoir `git pull` le backend sans droit d'écriture :

```bash
# Sur le VPS, une fois :
ssh-keygen -t ed25519 -f ~/.ssh/portfolio_deploy -N "" -C "deploy-portfolio"
cat ~/.ssh/portfolio_deploy.pub   # → GitHub repo → Settings → Deploy keys → Add (READ-ONLY)
cd /srv/portfolio/api && git remote set-url origin git@github.com:<toi>/portfolio-backend.git
git pull --ff-only
```

### 11c. Secrets GitHub (repo portfolio-web → Settings → Secrets and variables → Actions → Environment « production »)

| Secret | Contenu |
|---|---|
| `VPS_HOST` | IP ou domaine du VPS |
| `VPS_USER` | utilisateur SSH de déploiement (pas root) |
| `VPS_SSH_KEY` | clé privée ed25519 du runner (distincte de la deploy key backend) |

### 11d. Droits minimaux de VPS_USER

```bash
sudo chown -R deploy:www-data /srv/portfolio/front /srv/portfolio/api
# sudoers — UNE seule commande, rien d'autre :
# /etc/sudoers.d/portfolio →
deploy ALL=(root) NOPASSWD: /usr/bin/systemctl restart portfolio
```

Pas de `sudo` général, pas d'accès aux autres services.

### 11e. GitHub Environment « production »

Repo portfolio-web → Settings → Environments → New `production` →
**Required reviewers : toi** → les 3 secrets ci-dessus rangés dans cet
environnement (pas au niveau repo) → le job `deploy` attend ta validation.

### 11f. Ordre du premier déploiement

```bash
# 1. API d'abord (manuel, première fois)
git push origin dev                    # backend
# sur le VPS : migrate + check_content vert + gunicorn up + /api/health/ ok

# 2. Front ensuite
git push origin refonte:production     # branche que le workflow construira
# GitHub → Actions → "Deploy to VPS (manuel)" → Run workflow (branche production)
# → approuver l'environnement → build+prerender vs API live → rsync → pull+migrate+restart
```
