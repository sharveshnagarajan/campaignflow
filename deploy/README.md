# Deployment preparation (not production approved)
Build from repository root: docker build -f deploy/Dockerfile -t campaignflow:local .
Use DATABASE_URL to configure SQLAlchemy. PostgreSQL requires a compatible psycopg driver, a provisioned database and migration verification; the Compose configuration has passed isolated GitHub Actions validation.
Run migrations before starting the service. Do not expose this image publicly: identity verification, recovery, cookie/CSRF protection and production operational controls are outstanding. Docker runtime was not detected on the development machine.

## Local PostgreSQL Compose draft

Set CF_DB_PASSWORD and CF_DATABASE_URL in your shell or an untracked environment file. The URL must use the postgresql+psycopg scheme, user campaignflow, host db, port 5432 and database campaignflow; URL-encode the password. Run docker compose -f deploy/compose.yaml up --build. The application binds to loopback port 8001; the database has no published host port. The application command runs Alembic before startup. Stop with docker compose -f deploy/compose.yaml down (without -v to retain data).

The PostgreSQL driver range is provisional and must be pinned and audited before release. Image build, PostgreSQL startup, migration to revision 0008, health endpoint and container regression suite passed GitHub Actions run 49258535335. The regression suite primarily uses SQLite fixtures; dedicated PostgreSQL application integration remains pending. This is local development only.
