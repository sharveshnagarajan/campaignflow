# Deployment preparation (not production approved)
Build from repository root: docker build -f deploy/Dockerfile -t campaignflow:local .
Use DATABASE_URL to configure SQLAlchemy. PostgreSQL requires a compatible psycopg driver, a provisioned database and migration verification; the Compose configuration has passed isolated GitHub Actions validation.
Run migrations before starting the service. Do not expose this image publicly: identity verification, recovery, cookie/CSRF protection and production operational controls are outstanding. Docker runtime was not detected on the development machine.

## Local identity validation

After migrating through 0009, run `python -m unittest discover -s backend/tests -p test_identity.py`.
For HTTPS cookie tests set `CF_COOKIE_SESSIONS=1` and `CF_ORIGIN` to the exact HTTPS origin without a trailing slash. Send that Origin and `X-CF-CSRF: 1` on writes. Bearer sessions remain the development default.
`CF_REQUIRE_VERIFIED=1` gates login and existing sessions. Verification and recovery use a process-local outbox only when `CF_TEST_MAIL=1`. Keep test mail disabled outside isolated tests. No external mail delivery exists. Enabling verification without delivery locks out unverified users. Throttling is per process.

## Scheduled retention

Run from the project root with an explicit DATABASE_URL in the scheduler environment. Preview the scope with `python -m backend.retention --organization 42 --days 365`, substituting the intended organization and retention period. Only rows older than the cutoff qualify. After validating the preview and backup, an example daily crontab entry is

    15 3 * * * cd /path/to/campaignflow && .venv/bin/python -m backend.retention --organization 42 --days 365 --apply

Each run commits deletion and its audit event together. Configure one entry per opted-in organization. No schedule is installed automatically.
## Local PostgreSQL Compose draft

Set CF_DB_PASSWORD and CF_DATABASE_URL in your shell or an untracked environment file. The URL must use the postgresql+psycopg scheme, user campaignflow, host db, port 5432 and database campaignflow; URL-encode the password. Run docker compose -f deploy/compose.yaml up --build. The application binds to loopback port 8001; the database has no published host port. The application command runs Alembic before startup. Stop with docker compose -f deploy/compose.yaml down (without -v to retain data).

The PostgreSQL driver range is provisional and must be pinned and audited before release. Image build, PostgreSQL startup, migration to revision 0008, health endpoint and container regression suite passed GitHub Actions run 49258535335. The regression suite primarily uses SQLite fixtures; dedicated PostgreSQL application integration remains pending. This is local development only.
