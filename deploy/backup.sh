#!/bin/sh
# Daily pg_dump into /backups, keeps BACKUP_KEEP_DAYS (default 7) days.
set -eu
KEEP="${BACKUP_KEEP_DAYS:-7}"
# Wait first so the backend has run migrations (and so restarts don't create a dump each time)
sleep "${BACKUP_FIRST_DELAY_SECONDS:-600}"
while true; do
  FILE="/backups/urlindex-$(date +%Y%m%d-%H%M%S).sql.gz"
  if pg_dump -h db -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "$FILE.tmp"; then
    mv "$FILE.tmp" "$FILE"
    echo "backup ok: $FILE ($(du -h "$FILE" | cut -f1))"
  else
    rm -f "$FILE.tmp"
    echo "backup FAILED" >&2
  fi
  find /backups -name 'urlindex-*.sql.gz' -mtime +"$KEEP" -delete
  sleep "${BACKUP_INTERVAL_SECONDS:-86400}"
done
