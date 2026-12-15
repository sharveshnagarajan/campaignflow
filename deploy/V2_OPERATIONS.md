# Local deployment, recovery and testing

## Isolated development

Start in a fresh checkout, never against the v1 demo database. Use Python 3.13, Node 24, Chrome and the locked dependencies in the root guide. Keep a separate terminal for the worker. Set the same DATABASE_URL in both terminals. Run migrations before either process. Set the quota mode explicitly for multiple workers.

```sh
export DATABASE_URL=sqlite:///./campaignflow-v2.sqlite3
export CF_LIMIT_MODE=database
.venv/bin/alembic -c backend/alembic.ini upgrade head
.venv/bin/python -m backend.worker
```

An active worker is necessary for scheduled actions and SMTP. Configure the task under Schedule. Inspect the preview before enabling a recurring deletion. A cancelled job remains in history. Do not combine a daily task and a cron purge for the same tenant.

| Environment | Meaning |
|---|---|
| DATABASE_URL | SQLAlchemy SQLite path or postgresql+psycopg URL |
| CF_LIMIT_MODE | memory by default, database for shared counters |
| CF_LIMIT_WINDOW, CF_LIMIT_PEER | Shared window seconds and aggregate peer cap, defaults 60 and 60 |
| CF_LIMIT_IDENTITY, CF_LIMIT_MAIL, CF_LIMIT_CONFIRM, CF_LIMIT_ENQUIRY | Per-subject caps, each defaults to 10. The rolling enquiry quota also applies. |
| CF_COOKIE_SESSIONS, CF_ORIGIN | Set 1 and an exact HTTPS origin for cookie authentication |
| CF_REQUIRE_VERIFIED, CF_TEST_MAIL | Isolated verification tests use 1 for both. The test outbox is local to a process and has no retrieval API. Leave both off for ordinary bearer evaluation. |
| CF_MODERATORS, CF_OPERATORS | Comma-separated verified account IDs without spaces, empty by default |
| CF_OLLAMA_MODEL | Installed, local-only model on the same host. Empty disables creative generation. Rule-based editorial advice remains available. |
| CF_SMTP_HOST, CF_SMTP_PORT | Only 127.0.0.1 or mailpit, port 1025 by default. Only verified .test recipients with email enabled. |
| CF_LOG_REQUESTS | 1 enables request ID, duration and status logs. Disable access logs separately. |

## PostgreSQL, worker and trusted test HTTPS

Use an existing Compose-compatible engine. No Docker Desktop subscription is required by the project. Use a dedicated PostgreSQL volume. At the repository root on a POSIX host with OpenSSL supporting addext, create ephemeral settings as follows.

```sh
export CF_DB_PASSWORD="$(openssl rand -hex 24)"
export CF_DATABASE_URL="postgresql+psycopg://campaignflow:${CF_DB_PASSWORD}@db:5432/campaignflow"
export CF_CERT_DIR="$(mktemp -d)"
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=localhost \
  -addext subjectAltName=DNS:localhost -keyout "$CF_CERT_DIR/local.key" -out "$CF_CERT_DIR/local.crt"
export CF_COOKIE_SESSIONS=1
```

Keep the database password available securely across restarts. For a persistent volume reuse its original password. Give only the unprivileged proxy user read access to the certificate and key. On the disposable Linux runner the certificate directory has group 101, mode 750 and the private key mode 640. Host volume permission mapping differs by engine. Never check in these files or add them to system trust.

```sh
docker compose -f deploy/compose.yaml --profile automation --profile tls up -d --build
curl --cacert "$CF_CERT_DIR/local.crt" https://localhost:18443/api/v1/ready
docker compose -f deploy/compose.yaml --profile automation --profile tls down
```

The API port 18001 binds only to IPv4 loopback. Use the TLS endpoint for cookie writes. The unprivileged Nginx proxy terminates TLS 1.2/1.3, overwrites forwarding headers and limits request bodies. The application ignores forwarded identity. A browser needs an explicitly trusted local certificate to avoid warnings. Do not bypass certificate validation. For a separate optional test sink, set CF_SMTP_HOST=mailpit and add --profile mail with automation. Its viewer is on loopback 18025. Do not configure external relays. The Compose test covers automation and TLS. The local SMTP protocol test uses its own loopback receiver.

## Observability

Sign in as a verified operator and open Operations. Refresh for the responding process ID, uptime, mean duration, error percentage, 429 count, process CPU seconds, peak resident usage, database readiness, queued and failed jobs, last execution, login failures in 24 hours and pending or failed mail. RSS is in bytes on macOS and KiB on Linux. Request metrics are per process. Job and inbox counters are shared. Check /api/v1/ready before accepting work. Inspect worker exit status and logs if due tasks do not advance. A recent idle system may have no execution timestamp. Logs avoid message content and credentials. Never paste raw logs into public reports. External Prometheus and Grafana services are deferred to keep the evaluation footprint small.

## Disposable release drill

Run `.venv/bin/python -m tools.verify_release` from the repository root. The drill migrates isolated SQLite files, runs paired races, mixes reads with draft writes, backs up a fictional workspace and reopens a restored copy with credentials invalidated. It checks access boundaries and EDS output. It never runs Restic or contacts a live database. See the [release ledger](../docs/product/LOCAL_RELEASE.md) for the distinction between local and previous CI checks.

## Backup and restore

Stop writers or use a consistent database snapshot. Before upgrades, save a verified backup. Keep the Restic password file outside both repository and vault, mode 600. Use a distinct local vault per database. Install Restic and matching PostgreSQL client utilities. Set PGHOST, PGUSER and PGDATABASE, using a private PostgreSQL password file for authentication. For a new dedicated vault only, initialize once.

```sh
export RESTIC_REPOSITORY=/absolute/private/vault
export RESTIC_PASSWORD_FILE=/absolute/private/restic-password
restic init
bash deploy/backup.sh postgres
restic snapshots
restic check --read-data
```

For SQLite use a separate vault and run `bash deploy/backup.sh sqlite /absolute/path/to/campaignflow-v2.sqlite3`. The helper uses the SQLite backup API, checks integrity and removes the temporary copy on ordinary exit. Place TMPDIR on encrypted storage. The PostgreSQL path streams the archive directly. CF_KEEP_DAILY defaults to seven. Removal is a preview unless CF_APPLY_RETENTION is explicitly set to 1. Never enable pruning until a recovery test succeeds. Backup failure writes a diagnostic and exits nonzero. Have the local scheduler capture stderr and alert on nonzero exits. An example daily cron entry, assuming a private environment wrapper that exports those variables, is

    15 2 * * * cd /path/to/campaignflow && /path/to/private-env bash deploy/backup.sh postgres

No host schedule was installed. The recovery point is the last successful snapshot. A daily schedule can lose a day of writes or more after failures. Restore into a **new empty** destination. Never direct these examples to a running application database.

```sh
set -o pipefail
createdb cf_restore_sandbox
restic dump latest /campaignflow.dump | pg_restore --exit-on-error --no-owner -d cf_restore_sandbox
psql -d cf_restore_sandbox -c 'select version_num from alembic_version'
```

For SQLite choose a new file and use shell noclobber.

```sh
set -C
restic dump latest /campaignflow.sqlite3 > restored-v2.sqlite3
sqlite3 restored-v2.sqlite3 'PRAGMA integrity_check; PRAGMA foreign_key_check; SELECT version_num FROM alembic_version;'
```

Verify counts, ownership, session invalidation, mail and schedule state before reopening. A backup retains old personal data until it expires. Reconcile authorized erasures against a separately controlled request register before restoring access. There is no automatic tombstone replay. Keep workers and outbound delivery off throughout recovery.

Upgrade a copy of 0009 with `alembic -c backend/alembic.ini upgrade head`. Check revision 0011. Downgrading to 0009 discards v2 tables, including consent, moderation, notifications and scheduling data. Resolve suspended campaigns and export necessary records before rollback. Prefer restoring the pre-upgrade snapshot. Never downgrade a live dataset merely to test compatibility.

## Testing and troubleshooting

Run the root checks and `python -m backend.demo --check`. Use `python tools/workload.py` only with port 18766 available. This creates an isolated SQLite database and two Uvicorn processes. The Chrome test uses 18765. For axe, point CF_AXE_PATH at a local axe-core 4.10.3 axe.min.js file. CI installs that testing dependency separately. Set CF_CAPTURE_DEMO=1 only when refreshing v2 screenshots.

- A 403 on a cookie write usually means origin or header mismatch. Compare the scheme and port.
- A 409 on scheduling requires a current approval, an existing schedule edit or a refreshed version.
- A 429 can affect all clients behind one proxy. Wait for expiry and review configuration. A 503 in shared mode warrants checking migration state, database availability and limits.
- If Chrome startup times out, check CHROME, loopback access and available profile storage. Keep browser isolation enabled.
- A PostgreSQL archive-version error requires compatible dump and restore clients. CI uses the same service image for both ends.
- Match the runner's Python version when binary wheels are unavailable. For AI failures check the local model inventory and process memory. Core editing works with the provider disabled.
