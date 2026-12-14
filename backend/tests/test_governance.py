import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.orm import Session

import test_auth
from backend.models import Consent, User


class Governance(unittest.TestCase):
    setUp = test_auth.AuthTests.setUp
    tearDown = test_auth.AuthTests.tearDown
    account = test_auth.AuthTests.account

    def campaign(self, publish=True):
        self.owner = self.account("owner@example.test")
        self.other = self.account("other@example.test")
        self.root = "/api/v1/organizations/1"
        self.path = self.root + "/campaigns/1"
        self.public = "/p/tenant/sale"
        def post(path, **data):
            self.assertTrue(self.client.post(path, headers=self.owner, json=data).is_success)
        post("/api/v1/organizations", name="Tenant", slug="tenant")
        post(self.root + "/brands", name="Brand")
        post(self.root + "/campaigns", brand_id=1, title="Sale", slug="sale")
        blocks = [{"type": t, "text": "Sale"} for t in ("hero", "text", "enquiry")]
        blocks.append({"type": "cta", "text": "Shop sale", "url": "https://example.test"})
        self.assertTrue(self.client.put(self.path + "/content", headers=self.owner,
                                       json={"version": 0, "blocks": blocks}).is_success)
        for state in ["in_review", "approved"] + (["published"] if publish else []):
            post(self.path + "/transition", status=state)

    def enquire(self):
        self.assertTrue(self.client.post(self.public + "/enquiry", data={
            "name": "Test", "message": "Hello", "email": "guest@example.test", "consent": "yes"
        }).is_success)

    def test_privacy(self):
        self.campaign()
        for action in ("withdraw", "erase"):
            self.enquire()
            with Session(self.engine) as db:
                lead = db.scalar(select(Consent.lead_id))
            path = self.root + f"/leads/{lead}/privacy"
            self.assertEqual(self.client.get(path, headers=self.other).status_code, 403)
            receipt = self.client.get(path, headers=self.owner).json()["consent"]
            self.assertEqual(receipt["policy"], "enquiry-v1")
            self.assertGreater(receipt["accepted"], 0)
            self.assertTrue(receipt["purpose"])
            for headers, code in [(self.other, 403), (self.owner, 200), (self.owner, 404)]:
                self.assertEqual(self.client.delete(path + "?reason=" + action, headers=headers).status_code, code)
            with Session(self.engine) as db:
                self.assertIsNone(db.get(Consent, lead))

    @patch.dict(os.environ, CF_MODERATORS="1,2")
    def test_moderation(self):
        self.campaign()
        for _ in range(2):
            self.assertTrue(self.client.post(self.public + "/report", data={"category": "spam"}).is_success)
        path = "/api/v1/moderation"
        self.assertEqual(self.client.get(path, headers=self.other).status_code, 403)
        with Session(self.engine) as db, db.begin():
            for user in db.scalars(select(User)):
                user.verified = True
        self.assertEqual(self.client.get(path, headers=self.owner).json(), [])
        reports = self.client.get(path, headers=self.other).json()
        self.assertEqual([r["category"] for r in reports], ["spam"])
        for action, code in [("review", 200), ("suspend", 404), ("restore", 200)]:
            body = {"action": action, "note": "Reviewed fixture"}
            for headers, expected in [(self.owner, 404), (self.other, 200)]:
                self.assertEqual(self.client.post(path + "/1", headers=headers, json=body).status_code, expected)
            self.assertEqual(self.client.get(self.public).status_code, code)
        self.assertEqual(len(self.client.get(path, headers=self.other).json()[0]["history"]), 3)

    def test_shared_processes(self):
        script = """
from backend.db import make_engine
from backend.limits import shared
from fastapi import HTTPException
engine = make_engine()
for _ in range(6):
    try:
        shared(engine, [('fixture', 7)])
        print(200)
    except HTTPException as e:
        print(e.status_code)
"""
        workers = [subprocess.Popen([sys.executable, "-c", script], stdout=subprocess.PIPE,
                   env=dict(os.environ, DATABASE_URL=str(self.engine.url))) for _ in range(3)]
        results = []
        for process in workers:
            results.extend(process.communicate(timeout=30)[0].split())
            self.assertEqual(process.returncode, 0)
        self.assertEqual(sorted(results), [b"200"] * 7 + [b"429"] * 11)

    @patch.dict(os.environ, CF_LIMIT_MODE="database", CF_LIMIT_IDENTITY="1")
    def test_shared_login(self):
        for status in (401, 429):
            res = self.client.post("/api/v1/auth/login", headers={"X-Forwarded-For": str(status)},
                                   json={"email": "test@example.test", "password": "fake-password"})
            self.assertEqual(res.status_code, status)
        os.environ["CF_LIMIT_MODE"] = "unknown"
        self.assertEqual(self.client.post("/api/v1/auth/recovery/request",
                         json={"email": "x@example.test"}).status_code, 503)

    def test_authority_and_scope(self):
        self.campaign()
        self.enquire()
        for role in ("viewer", "author", "reviewer", "admin"):
            result = self.client.put(self.root + "/members", headers=self.owner,
                                     json={"email": "other@example.test", "role": role})
            self.assertTrue(result.is_success)
            for path in ("/leads/1/privacy", "/jobs/preview?days=30"):
                self.assertEqual(self.client.get(self.root + path, headers=self.other).status_code, 403)
            self.assertEqual(self.client.get("/api/v1/moderation", headers=self.other).status_code, 403)
        self.assertEqual(self.client.get(self.root + "/campaigns?query=%25", headers=self.owner).json(), [])
        self.assertEqual(len(self.client.get(self.root + "/campaigns?query=sale", headers=self.owner).json()), 1)
