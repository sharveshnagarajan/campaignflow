"""Disposable portfolio data. Run as python -m backend.demo [--check]."""
import argparse
from datetime import datetime, timedelta, timezone
from getpass import getpass
import os
from secrets import token_urlsafe
from tempfile import TemporaryDirectory


def seed(client, outbox, password):
    auth = "/api/v1/auth/"
    root = "/api/v1/organizations"
    for email in ("review@example.test", "owner@example.test"):
        data = {"email": email, "password": password}
        client.post(auth + "register", json=data).raise_for_status()
        client.post(auth + "verification/confirm", json={"token": outbox[-1][2]}).raise_for_status()
    token = client.post(auth + "login", json=data).json()["access_token"]
    client.headers["Authorization"] = "Bearer " + token

    def post(url, **body):
        return client.post(url, json=body).raise_for_status().json()

    post(root, name="Northwind Paper", slug="northwind")
    org = post(root, name="Juniper Workshop", slug="juniper")
    base = root + "/" + str(org["id"])
    brands = [post(base + "/brands", name=name)["id"] for name in ("Studio editions", "Field notes")]
    examples = [("Spring collection", "spring", "published"), ("Studio visits", "visits", "published"),
                ("Summer sketchbook", "summer", "approved"), ("New materials", "materials", "draft")]
    for n, (title, slug, target) in enumerate(examples):
        campaign = post(base + "/campaigns", title=title, slug=slug, brand_id=brands[n % 2])
        path = base + "/campaigns/" + str(campaign["id"])
        blocks = [{"type": "hero", "text": title}, {"type": "text", "text": "Fictional studio preview."},
                  {"type": "cta", "text": "Explore the studio", "url": "https://example.test"},
                  {"type": "enquiry", "text": "Ask about the collection"}]
        client.put(path + "/content", json={"version": 0, "blocks": blocks}).raise_for_status()
        if target == "draft":
            continue
        for state in ("in_review", "approved"):
            post(path + "/transition", status=state)
        if target == "approved":
            when = datetime.now(timezone.utc) + timedelta(days=7)
            post(base + "/jobs", kind="publish", campaign_id=campaign["id"], due=when.isoformat())
            continue
        post(path + "/transition", status="published")
        public = "/p/juniper/" + slug
        for _ in range(6 + 7 * n):
            client.get(public).raise_for_status()
        for i in range(n + 1):
            client.post(public + "/enquiry", data={"name": f"Visitor {i}", "email": f"visitor{i}@example.test",
                        "message": "May I see the next collection?", "consent": "yes"}).raise_for_status()
    client.post(public + "/report", data={"category": "misleading"}).raise_for_status()
    assert sum(x["views"] for x in client.get(base + "/analytics").json()) == 19
    assert len(client.get(base + "/leads").json()) == 3
    assert client.get("/api/v1/notifications").json()["unread"] >= 3
    client.post(auth + "logout").raise_for_status()
    data["email"] = "review@example.test"
    token = client.post(auth + "login", json=data).json()["access_token"]
    client.headers["Authorization"] = "Bearer " + token
    assert len(client.get("/api/v1/moderation").json()) == 1
    client.post(auth + "logout").raise_for_status()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    password = token_urlsafe(24) if check else getpass("Temporary demo password (12–128 characters): ")
    if not 12 <= len(password) <= 128:
        parser.error("Invalid password length")
    with TemporaryDirectory() as directory:
        os.environ.update(DATABASE_URL=f"sqlite:///{directory}/demo.sqlite3", CF_TEST_MAIL="1",
                          CF_REQUIRE_VERIFIED="1", CF_MODERATORS="1", CF_OPERATORS="1",
                          CF_LIMIT_MODE="database", CF_COOKIE_SESSIONS="0", CF_SMTP_HOST="")
        from alembic import command
        from alembic.config import Config
        command.upgrade(Config("backend/alembic.ini"), "head")
        from fastapi.testclient import TestClient
        from backend.app import app
        from backend.identity import outbox
        with TestClient(app) as client:
            seed(client, outbox, password)
        print("Verified fictional demo, two organizations, four campaigns, 19 views, three enquiries.")
        if not check:
            import uvicorn
            print("Open http://127.0.0.1:18767/workspace/ as owner@example.test or review@example.test")
            uvicorn.run(app, host="127.0.0.1", port=18767, access_log=False, proxy_headers=False)


if __name__ == "__main__":
    main()
