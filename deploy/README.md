# Deployment preparation (not production approved)
Build from repository root: docker build -f deploy/Dockerfile -t campaignflow:local .
Use DATABASE_URL to configure SQLAlchemy. PostgreSQL requires a compatible psycopg driver, a provisioned database and migration verification; none has been tested here.
Run migrations before starting the service. Do not expose this image publicly: identity verification, recovery, cookie/CSRF protection and production operational controls are outstanding. Docker runtime was not detected on the development machine.
