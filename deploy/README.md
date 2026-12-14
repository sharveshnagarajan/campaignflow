# Deployment preparation (not production approved)
Build from repository root: docker build -f deploy/Dockerfile -t campaignflow:local .
Use DATABASE_URL to configure SQLAlchemy. PostgreSQL requires a compatible psycopg driver, a provisioned database and migration verification; none has been tested here.
Run migrations before starting the service. Do not expose this image publicly: identity verification, recovery, cookie/CSRF protection and production operational controls are outstanding. Docker runtime was not detected on the development machine.

## Local PostgreSQL Compose draft

Set CF_DB_PASSWORD and CF_DATABASE_URL in your shell or an untracked environment file. The URL must use the postgresql+psycopg scheme, user campaignflow, host db, port 5432 and database campaignflow; URL-encode the password. Run docker compose -f deploy/compose.yaml up --build. The application binds to loopback port 8001; the database has no published host port. The application command runs Alembic before startup. Stop with docker compose -f deploy/compose.yaml down (without -v to retain data).

The PostgreSQL driver range is provisional and must be pinned and audited before release. Neither image build nor PostgreSQL migrations have been runtime-tested. This is local development only.
