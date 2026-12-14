"""Exercise the real app against an isolated, migrated test database."""
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text
from backend.app import app
from backend.auth import engine
from backend.identity import outbox


def race(call, expected):
    gate = Barrier(2, timeout=10)

    def worker(_):
        with TestClient(app) as client:
            gate.wait()
            return call(client).status_code

    with ThreadPoolExecutor(2) as pool:
        results = sorted(pool.map(worker, range(2)))
    print("Concurrent responses", results)
    assert results == expected, results


def exercise(client):
    auth = "/api/v1/auth/"
    key = uuid4().hex
    credentials = {"email": key + "@example.test", "password": uuid4().hex}
    assert client.post(auth + "register", json=credentials).status_code == 201
    assert client.post(auth + "login", json=credentials).status_code == 403
    token = outbox[-1][2]
    race(lambda c: c.post(auth + "verification/confirm", json={"token": token}), [200, 400])
    login = client.post(auth + "login", json=credentials).json()
    headers = {"Authorization": "Bearer " + login["access_token"]}
    client.headers.update(headers)
    root = "/api/v1/organizations"
    org = client.post(root, json={"name": "Test", "slug": key}).json()["id"]
    base = f"{root}/{org}"
    brand = client.post(base + "/brands", json={"name": "Example"}).json()["id"]
    data = {"brand_id": brand, "slug": "summer", "title": "Summer"}
    campaign = client.post(base + "/campaigns", json=data).json()["id"]
    path = f"{base}/campaigns/{campaign}/content"
    draft = {"version": 0, "blocks": [{"type": "hero", "text": "Welcome"}]}
    race(lambda c: c.put(path, headers=headers, json=draft), [200, 409])
    assert client.get(path).json()["version"] == 1
    assert client.post(auth + "recovery/request", json={"email": credentials["email"]}).is_success
    reset = {"token": outbox[-1][2], "password": uuid4().hex}
    race(lambda c: c.post(auth + "recovery/confirm", json=reset), [200, 400])
    assert client.get(root).status_code == 401
    credentials["password"] = reset["password"]
    client.headers["Authorization"] = "Bearer " + client.post(auth + "login", json=credentials).json()["access_token"]
    assert client.get(base).json()["role"] == "owner"
    return path


if __name__ == "__main__":
    if sys.argv[1:] == ["postgres"]:
        assert engine.dialect.name == "postgresql" and engine.url.database == "cf_test"
    elif sys.argv[1:] != ["sqlite"] or engine.dialect.name != "sqlite":
        raise SystemExit("Use postgres or sqlite on a disposable database")
    with engine.connect() as conn:
        assert conn.scalar(text("select version_num from alembic_version")) == "0009"
    with TestClient(app) as client:
        exercise(client)
