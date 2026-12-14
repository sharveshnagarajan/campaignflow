# Deployment preparation (not production approved)
Build from repository root: docker build -f deploy/Dockerfile -t campaignflow:local .
Use DATABASE_URL to configure SQLAlchemy. PostgreSQL requires a compatible psycopg driver, a provisioned database and migration verification; the Compose configuration has passed isolated GitHub Actions validation.
Run migrations before starting the service. Do not expose this image publicly: external mail and production operational controls remain outstanding. Docker runtime was not detected on the development machine.

## Local identity validation

After migrating through 0009, run `python -m unittest discover -s backend/tests -p test_identity.py`.
For HTTPS cookie tests set `CF_COOKIE_SESSIONS=1` and `CF_ORIGIN` to the exact HTTPS origin without a trailing slash. Send that Origin and `X-CF-CSRF: 1` on writes. Bearer sessions remain the development default.
`CF_REQUIRE_VERIFIED=1` gates login and existing sessions. Verification and recovery use a process-local outbox only when `CF_TEST_MAIL=1`. Keep test mail disabled outside isolated tests. No external mail delivery exists. Enabling verification without delivery locks out unverified users. Throttling is per process.

## Scheduled retention

Run from the project root with an explicit DATABASE_URL in the scheduler environment. Preview the scope with `python -m backend.retention --organization 42 --days 365`, substituting the intended organization and retention period. Only rows older than the cutoff qualify. After validating the preview and backup, an example daily crontab entry is

    15 3 * * * cd /path/to/campaignflow && .venv/bin/python -m backend.retention --organization 42 --days 365 --apply

Each run commits deletion and its audit event together. Configure one entry per opted-in organization. No schedule is installed automatically.

## Local PostgreSQL Compose

Set CF_DB_PASSWORD and CF_DATABASE_URL in your shell or an untracked environment file. The URL must use the postgresql+psycopg scheme, user campaignflow, host db, port 5432 and database campaignflow; URL-encode the password. Run docker compose -f deploy/compose.yaml up --build. The application binds to loopback port 8001; the database has no published host port. The application command runs Alembic before startup. Stop with docker compose -f deploy/compose.yaml down (without -v to retain data).

The application uses psycopg 3.3.10. Compose checks migration 0009, workspace availability and container regressions with PostgreSQL 17. The separate Local release workflow runs real API requests against PostgreSQL 16. It uses a dedicated database named cf_test and fictional data. Never point it at a persistent database.

## Reproduce the local benchmark

With the repository virtual environment activated, run this in a subshell so the temporary database settings stay scoped to the test.

```sh
(
  set -e
  export DATABASE_URL="sqlite:///$(mktemp -d)/cf.sqlite3"
  export CF_TEST_MAIL=1 CF_REQUIRE_VERIFIED=1 CF_COOKIE_SESSIONS=0
  alembic -c backend/alembic.ini upgrade head
  python -m backend.integration sqlite
)
```

### Isolated follow-up validation

For scheduled retention, pass --expected-slug with the fictional organization's slug in addition to --organization and --days. A mismatch stops processing. Verify a backup and run the same command without --apply before enabling an operator schedule.

Run python -m backend.postgres_tests with DATABASE_URL pointing to a disposable local cf_test database using postgresql+psycopg. Use localhost or a private Unix socket, with database creation privileges only on the disposable cluster. This runner creates a new database per scenario and drops only its own random database names. Keep mail, verification and cookie switches unset for the suite. The separate backend.integration exercise needs CF_TEST_MAIL=1 and CF_REQUIRE_VERIFIED=1.

### Local SQLite container

Build the image as above. Use the non-root account's existing home directory. Create a new dedicated Docker volume mounted at /home/appuser, and set DATABASE_URL=sqlite:////home/appuser/campaignflow.sqlite3 for both migration and runtime. From the repository root run the following with an unused local port and fictional data.

```sh
docker run --rm -v cf-local-data:/home/appuser -e DATABASE_URL=sqlite:////home/appuser/campaignflow.sqlite3 campaignflow:local alembic -c backend/alembic.ini upgrade head
docker run --rm -v cf-local-data:/home/appuser -e DATABASE_URL=sqlite:////home/appuser/campaignflow.sqlite3 -p 127.0.0.1:8001:8001 campaignflow:local
```

The Compose application uses PostgreSQL instead. Keep the volume across restarts. The disposable CI SQLite check uses the home directory inside the container without mounting your volume.
