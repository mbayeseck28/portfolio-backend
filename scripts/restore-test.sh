#!/usr/bin/env bash
# restore-test.sh — vérifie qu'une sauvegarde PostgreSQL + media se restaure
# réellement : dump → base temporaire → manage.py check → comptages → media.
# Identique à la procédure de docs/DEPLOYMENT_VPS.md §8.
#
# Usage : DATABASE_URL=postgres://user:pass@host:5432/portfolio ./scripts/restore-test.sh
set -euo pipefail
cd "$(dirname "$0")/.."

# --- Paramètres (surchargeables par env) ------------------------------------
PGHOST="${PGHOST:-127.0.0.1}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-postgres}"
SRC_DB="${SRC_DB:-portfolio}"
RESTORE_DB="${RESTORE_DB:-portfolio_restore_$$}"
MEDIA_DIR="${MEDIA_DIR:-media}"
WORK="$(mktemp -d /tmp/restore-test.XXXXXX)"
PY="${PY:-./.venv/Scripts/python.exe}"; [ -x "$PY" ] || PY="python"

export PGHOST PGPORT PGUSER
echo "==> Source : postgres://$PGUSER@$PGHOST:$PGPORT/$SRC_DB  (restauration → $RESTORE_DB)"

# --- 1. Sauvegarde (procédure exacte de prod) --------------------------------
# BACKUP_REMOTE=backup:portfolio-backups → teste la COPIE DISTANTE (rclone
# rapatrie le dernier dump chiffré, déchiffré par le remote crypt:).
if [ -n "${BACKUP_REMOTE:-}" ]; then
  LAST=$(rclone lsf "$BACKUP_REMOTE" --include "portfolio-*.dump" | sort | tail -1)
  [ -n "$LAST" ] || { echo "ÉCHEC : aucun dump distant dans $BACKUP_REMOTE"; exit 1; }
  rclone copyto "$BACKUP_REMOTE/$LAST" "$WORK/portfolio.dump"
  MED=$(rclone lsf "$BACKUP_REMOTE" --include "media-*.tgz" | sort | tail -1)
  [ -n "$MED" ] && rclone copyto "$BACKUP_REMOTE/$MED" "$WORK/media.tgz"
  echo "[1/5] source : copie distante $BACKUP_REMOTE ($LAST)"
else
  pg_dump -Fc "$SRC_DB" > "$WORK/portfolio.dump"
  tar czf "$WORK/media.tgz" -C "$MEDIA_DIR" . 2>/dev/null || tar czf "$WORK/media.tgz" --files-from /dev/null
  echo "[1/5] dump : $(du -h "$WORK/portfolio.dump" | cut -f1), media.tgz : $(du -h "$WORK/media.tgz" | cut -f1)"
fi
[ -f "$WORK/media.tgz" ] || tar czf "$WORK/media.tgz" --files-from /dev/null

# --- 2. Restauration dans une base temporaire --------------------------------
dropdb --if-exists "$RESTORE_DB"
createdb "$RESTORE_DB"
pg_restore -d "$RESTORE_DB" "$WORK/portfolio.dump"
echo "[2/5] restauration pg_restore → $RESTORE_DB : OK"

# --- 3. manage.py check + comptages sur la base restaurée --------------------
export DATABASE_URL="postgres://$PGUSER@$PGHOST:$PGPORT/$RESTORE_DB"
"$PY" manage.py check --database default
"$PY" manage.py shell -c "
from django.apps import apps
counts = {m._meta.label: m.objects.count() for m in apps.get_models() if m._meta.app_config.name.startswith('apps.')}
[print(f'    {k:35} {v}') for k, v in sorted(counts.items())]
assert sum(counts.values()) > 0, 'base restaurée vide !'
print(f'    TOTAL objets métier : {sum(counts.values())}')"
echo "[3/5] manage.py check + comptages : OK"

# --- 4. Restauration media ---------------------------------------------------
mkdir -p "$WORK/media-restore"
tar xzf "$WORK/media.tgz" -C "$WORK/media-restore"
N_SRC=$(find "$MEDIA_DIR" -type f 2>/dev/null | wc -l)
N_RST=$(find "$WORK/media-restore" -type f | wc -l)
echo "[4/5] media : $N_SRC fichier(s) source, $N_RST restauré(s)"
[ "$N_RST" -ge "$N_SRC" ] || { echo "ÉCHEC : media incomplets"; exit 1; }

# --- 5. Nettoyage ------------------------------------------------------------
dropdb "$RESTORE_DB"
rm -rf "$WORK"
echo "[5/5] base temporaire supprimée — TEST DE RESTAURATION : OK"
