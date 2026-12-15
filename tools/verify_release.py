"""Offline local release drill. Uses only disposable, fictional SQLite databases."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Barrier
from time import perf_counter

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


def snapshot(source, destination):
    assert not destination.exists()
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as db, closing(
            sqlite3.connect(destination)) as target:
        db.backup(target)
        assert target.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert not target.execute("PRAGMA foreign_key_check").fetchall()
        assert target.execute("SELECT version_num FROM alembic_version").fetchone() == ("0011",)
        for table in ("organizations", "memberships", "campaigns", "content_revisions",
                      "publications", "leads", "consents", "jobs", "notices"):
            query = f"SELECT * FROM {table} ORDER BY rowid"
            rows = db.execute(query).fetchall()
            assert rows and rows == target.execute(query).fetchall(), table


def login(client, password, user="owner"):
    result = client.post("/api/v1/auth/login", json={"email": f"{user}@example.test", "password": password})
    return {"Authorization": "Bearer " + result.raise_for_status().json()["access_token"]}


def drill(directory):
    # Set the environment before importing any application module that creates an engine.
    config = Config("backend/alembic.ini")
    os.environ.update(DATABASE_URL=f"sqlite:///{directory}/integration.db", CF_LIMIT_MODE="database",
                      CF_TEST_MAIL="1", CF_REQUIRE_VERIFIED="1", CF_COOKIE_SESSIONS="0",
                      CF_MODERATORS="", CF_OPERATORS="", CF_SMTP_HOST="", CF_OLLAMA_MODEL="")
    command.upgrade(config, "0009")
    command.upgrade(config, "head")
    subprocess.run([sys.executable, "-m", "backend.integration", "sqlite"], check=True)
    command.downgrade(config, "base")
    command.upgrade(config, "head")

    live = directory / "fixture.db"
    backup = directory / "snapshot.db"
    os.environ.update(DATABASE_URL=f"sqlite:///{live}", CF_MODERATORS="1", CF_OPERATORS="1")
    command.upgrade(config, "head")
    from backend.app import app
    from backend.auth import engine
    from backend.demo import seed
    from backend.identity import outbox

    password = secrets.token_urlsafe(24)
    with TestClient(app) as client:
        seed(client, outbox, password)
        owner = login(client, password)
    with closing(sqlite3.connect(live)) as db:
        org, draft = db.execute("SELECT organization_id,id FROM campaigns WHERE slug='materials'").fetchone()
        public = db.execute("SELECT id FROM campaigns WHERE slug='spring'").fetchone()[0]
    base = f"/api/v1/organizations/{org}"
    content = f"{base}/campaigns/{draft}/content"
    export = f"{base}/campaigns/{public}/eds"
    barrier = Barrier(4, timeout=15)

    def exercise(operation):
        with TestClient(app, headers=owner) as client:
            barrier.wait()
            for version in range(1, 51):
                if operation == "edit":
                    updated = client.put(content, json={"version": version, "blocks": [
                        {"type": "hero", "text": f"Fictional revision {version}"}]})
                    assert updated.raise_for_status().json()["version"] == version + 1
                else:
                    client.get(operation).raise_for_status()

    start = perf_counter()
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(exercise, ("edit", content, export, "/p/juniper/spring")))
    print(f"200 mixed in-process requests passed in {perf_counter() - start:.3f}s")
    engine.dispose()
    snapshot(live, backup)
    live.rename(directory / "offline.db")
    snapshot(backup, live)
    # Invalidate credentials only in this disposable restored copy before reopening.
    with closing(sqlite3.connect(live)) as db:
        db.execute("DELETE FROM sessions")
        db.execute("DELETE FROM identity_tokens")
        db.commit()
    with TestClient(app) as client:
        assert client.get(content, headers=owner).status_code == 401
        owner = login(client, password)
        other = login(client, password, "review")
        assert client.get(content, headers=owner).json()["version"] == 51
        assert len(client.get(base + "/leads", headers=owner).json()) == 3
        assert "campaign-banner" in client.get(export, headers=owner).raise_for_status().text
        assert client.get(export + "/manifest", headers=owner).json()["needs_enquiry_integration"]
        for path in (content, export, export + "/manifest", base + "/leads"):
            assert client.get(path, headers=other).status_code == 403
        assert client.get("/p/juniper/spring").is_success
    engine.dispose()
    print("SQLite restore, session invalidation, tenant access, published page and EDS handoff passed")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    with TemporaryDirectory() as tmp:
        drill(Path(tmp).resolve())
