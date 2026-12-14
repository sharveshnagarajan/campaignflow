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
