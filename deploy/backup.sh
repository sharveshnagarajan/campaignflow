#!/usr/bin/env bash
# Invoke from a scheduler. Use a dedicated Restic repository per database.
set -euo pipefail
umask 077
trap 'echo "CampaignFlow backup failed" >&2; exit 1' ERR
: "${RESTIC_REPOSITORY:?Set a dedicated local repository}" "${RESTIC_PASSWORD_FILE:?Set an external password file}"
[[ $RESTIC_REPOSITORY == /* && -r $RESTIC_PASSWORD_FILE ]]
keep=${CF_KEEP_DAILY:-7}
[[ $keep =~ ^[1-9][0-9]*$ ]]
case "$1" in
  postgres)
    if [[ -n ${CF_PG_CONTAINER:-} ]]; then
      docker exec "$CF_PG_CONTAINER" pg_dump -U postgres -Fc --no-owner "$PGDATABASE"
    else
      pg_dump -Fc --no-owner
    fi | restic backup --stdin --stdin-filename campaignflow.dump --tag cf-postgres
    ;;
  sqlite)
    test -f "$2"
    python3 - "$2" <<'PY' | restic backup --stdin --stdin-filename campaignflow.sqlite3 --tag cf-sqlite
from contextlib import closing
import sqlite3, sys, tempfile, shutil
with tempfile.TemporaryDirectory() as tmp:
    path = tmp + "/copy.db"
    with closing(sqlite3.connect(sys.argv[1])) as source, closing(sqlite3.connect(path)) as target:
        source.backup(target)
        if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("SQLite integrity failure")
    with open(path, "rb") as stream:
        shutil.copyfileobj(stream, sys.stdout.buffer)
PY
    ;;
  *) echo "Choose postgres or sqlite" >&2; exit 2 ;;
esac
restic check --read-data
restic forget --tag "cf-$1" --keep-daily "$keep" --dry-run
if [[ ${CF_APPLY_RETENTION:-0} == 1 ]]; then
  restic forget --tag "cf-$1" --keep-daily "$keep" --prune
fi
