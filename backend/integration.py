"""Exercise the real app against an isolated, migrated test database."""
import io
import sys
from PIL import Image
from statistics import median
from time import perf_counter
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
    draft["blocks"].extend([
        {"type": "text", "text": "Summer news"},
        {"type": "cta", "text": "Browse summer collection", "url": "https://example.test"},
        {"type": "enquiry", "text": "Ask about summer"},
    ])
    race(lambda c: c.put(path, headers=headers, json=draft), [200, 409])
    assert client.get(path).json()["version"] == 1
    transition = path.removesuffix("/content") + "/transition"
    for status in ("in_review", "approved", "published"):
        race(lambda c: c.post(transition, headers=headers, json={"status": status}), [200, 409])
    public = f"/p/{key}/summer"
    race(lambda c: c.get(public), [200, 200])
    form = {"name": "Visitor", "email": "guest@example.test", "message": "Hello", "consent": "yes"}
    race(lambda c: c.post(public + "/enquiry", data=form), [200, 200])
    metrics = client.get(base + "/analytics").json()[0]
    assert (metrics["views"], metrics["enquiries"]) == (2, 2)
    assert len(client.get(base + "/leads").json()) == 2
    assert client.post(transition, json={"status": "draft"}).is_success
    image = io.BytesIO()
    Image.new("RGB", (1, 1)).save(image, format="PNG")
    race(lambda c: c.post(base + "/assets", headers=headers, content=image.getvalue()), [201, 201])
    assert len(client.get(base + "/assets").json()) == 2
    assert client.post(auth + "recovery/request", json={"email": credentials["email"]}).is_success
    reset = {"token": outbox[-1][2], "password": uuid4().hex}
    race(lambda c: c.post(auth + "recovery/confirm", json=reset), [200, 400])
    assert client.get(root).status_code == 401
    credentials["password"] = reset["password"]
    client.headers["Authorization"] = "Bearer " + client.post(auth + "login", json=credentials).json()["access_token"]
    assert client.get(base).json()["role"] == "owner"
    return path


def measure(label, task):
    samples = []
    for index in range(55):
        start = perf_counter()
        task()
        if index >= 5:
            samples.append((perf_counter() - start) * 1000)
    print(f"{engine.dialect.name} {label} n=50 median={median(samples):.3f}ms "
          f"p95={sorted(samples)[47]:.3f}ms")


def benchmark(client, path):
    version = 1

    def write():
        nonlocal version
        data = {"version": version, "blocks": [{"type": "hero", "text": f"Draft {version}"}]}
        response = client.put(path, json=data)
        response.raise_for_status()
        version += 1
        assert response.json()["version"] == version

    measure("organizations", lambda: client.get("/api/v1/organizations").raise_for_status())
    base = path.split("/campaigns/")[0]
    for suffix in ("campaigns", "assets", "analytics"):
        measure(suffix, lambda: client.get(f"{base}/{suffix}").raise_for_status())
    measure("revision-write", write)
    measure("content-read", lambda: client.get(path).raise_for_status())
    campaign = int(path.split("/")[-2])
    with engine.connect() as conn:
        query = text("SELECT version FROM content_revisions WHERE campaign_id=:cid "
                     "ORDER BY version DESC LIMIT 1")

        def latest():
            assert conn.scalar(query, {"cid": campaign}) == version

        measure("latest-revision-sql", latest)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions must be enabled")
    if sys.argv[1:] == ["postgres"]:
        assert engine.dialect.name == "postgresql" and engine.url.database == "cf_test"
    elif sys.argv[1:] != ["sqlite"] or engine.dialect.name != "sqlite":
        raise SystemExit("Use postgres or sqlite on a disposable database")
    with engine.connect() as conn:
        assert conn.scalar(text("select version_num from alembic_version")) == "0009"
    with TestClient(app) as client:
        benchmark(client, exercise(client))
