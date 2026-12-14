# Deployment preparation (not production approved)
Build from repository root: docker build -f deploy/Dockerfile -t campaignflow:local .
Use DATABASE_URL to configure SQLAlchemy. PostgreSQL requires a compatible psycopg driver, a provisioned database and migration verification; none has been tested here.
Run migrations before starting the service. Do not expose this image publicly: identity verification, recovery, cookie/CSRF protection and production operational controls are outstanding. Docker runtime was not detected on the development machine.

## Local identity validation

After migrating through 0009, run `python -m unittest discover -s backend/tests -p test_identity.py`.
For HTTPS cookie tests set `CF_COOKIE_SESSIONS=1` and `CF_ORIGIN` to the exact HTTPS origin without a trailing slash. Send that Origin and `X-CF-CSRF: 1` on writes. Bearer sessions remain the development default.
`CF_REQUIRE_VERIFIED=1` gates login and existing sessions. Verification and recovery use a process-local outbox only when `CF_TEST_MAIL=1`. Keep test mail disabled outside isolated tests. No external mail delivery exists. Enabling verification without delivery locks out unverified users. Throttling is per process.

## Scheduled retention

Run from the project root with an explicit DATABASE_URL in the scheduler environment. Preview the scope with `python -m backend.retention --organization 42 --days 365`, substituting the intended organization and retention period. Only rows older than the cutoff qualify. After validating the preview and backup, an example daily crontab entry is

    15 3 * * * cd /path/to/campaignflow && .venv/bin/python -m backend.retention --organization 42 --days 365 --apply

Each run commits deletion and its audit event together. Configure one entry per opted-in organization. No schedule is installed automatically.
