# Local API foundation
From repository root:
```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/alembic -c backend/alembic.ini upgrade head
.venv/bin/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8001
```
Open http://127.0.0.1:8001/docs. Health is process liveness only. POST /api/v1/quality validates a draft without saving it. No authenticated CRUD yet. Do not expose this development API publicly.
Run tests: .venv/bin/python -m unittest discover -s backend/tests -v

Development authentication: register and login at /api/v1/auth/register and /api/v1/auth/login; send returned bearer token in Authorization header. Sessions expire after one hour and logout revokes them. Organization creation grants owner membership. Organization reads require membership. Do not store tokens in browser localStorage. Public registration, email verification, rate limits, recovery, invitations, role administration and production session transport remain release blockers. Argon2id is a maintained hashing library, not a complete identity provider.
