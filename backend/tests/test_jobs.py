import os
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from socketserver import StreamRequestHandler, TCPServer
from threading import Thread
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.db import make_engine
from backend.jobs import tick
from backend.models import Lead, User, JobRun, Notice
from backend.notices import deliver, notify
import test_governance


class Jobs(unittest.TestCase):
    setUp = test_governance.Governance.setUp
    tearDown = test_governance.Governance.tearDown
    account = test_governance.Governance.account
    campaign = test_governance.Governance.campaign
    enquire = test_governance.Governance.enquire

    def plan(self, kind, due, **fields):
        stamp = datetime.fromtimestamp(due, timezone.utc).isoformat()
        path = self.root + "/jobs"
        body = dict(kind=kind, due=stamp, **fields)
        self.assertEqual(self.client.post(path, headers=self.other, json=body).status_code, 403)
        result = self.client.post(path, headers=self.owner, json=body)
        self.assertEqual(result.status_code, 200, result.text)
        return path + "/" + str(result.json()["id"])

    def test_competing_workers_and_restart(self):
        self.campaign(False)
        due = int(time.time()) + 60
        self.plan("publish", due, campaign_id=1)
        self.plan("withdraw", due + 60, campaign_id=1)
        tick(self.engine, due - 1)
        self.assertEqual(self.client.get(self.public).status_code, 404)
        other = make_engine(str(self.engine.url))
        self.addCleanup(other.dispose)
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda engine: tick(engine, due), [self.engine, other]))
        self.assertEqual(self.client.get(self.public).status_code, 200)
        tick(other, due + 60)
        self.assertEqual(self.client.get(self.public).status_code, 404)
        with Session(self.engine) as db:
            self.assertEqual(list(db.scalars(select(JobRun.result))), ["success", "success"])

    def test_cancel_and_stale_approval(self):
        self.campaign(False)
        due = int(time.time()) + 60
        url = self.plan("publish", due, campaign_id=1)
        body = {"kind": "publish", "campaign_id": 1, "due": "2035-01-01T03:00:00"}
        self.assertEqual(self.client.put(url, headers=self.owner, json=body).status_code, 422)
        body["due"] += "+05:30"
        self.assertEqual(self.client.put(url, headers=self.owner, json=body).status_code, 200)
        self.assertTrue(self.client.delete(url, headers=self.owner).is_success)
        self.plan("publish", due, campaign_id=1)
        self.client.post(self.path + "/transition", json={"status": "draft"}, headers=self.owner)
        tick(self.engine, due)
        items = self.client.get("/api/v1/notifications", headers=self.owner).json()["items"]
        self.assertIn("schedule_failed", [i["event"] for i in items])
        self.assertEqual(self.client.get(self.public).status_code, 404)

    def test_reapproval_does_not_revive_plan(self):
        self.campaign(False)
        due = int(time.time()) + 120
        self.plan("publish", due, campaign_id=1)
        for state in ("draft", "in_review", "approved"):
            self.assertTrue(self.client.post(self.path + "/transition", headers=self.owner,
                                            json={"status": state}).is_success)
        tick(self.engine, due)
        self.assertEqual(self.client.get(self.public).status_code, 404)
        self.assertEqual(self.client.get(self.root + "/jobs", headers=self.owner).json()[0]["state"], "failed")

    def test_retention_retry_and_inbox(self):
        self.campaign()
        self.enquire()
        due = int(time.time()) + 80
        self.plan("retention", due, days=30)
        with Session(self.engine) as db, db.begin():
            db.scalar(select(Lead)).created = 1
        self.assertEqual(self.client.get(self.root + "/jobs/preview?days=30",
                         headers=self.owner).json()["eligible"], 1)
        with patch("backend.jobs.run", side_effect=OSError):
            tick(self.engine, due)
        tick(self.engine, due + 60)
        tick(self.engine, due + 61)
        history = self.client.get(self.root + "/jobs", headers=self.owner).json()[0]["history"]
        self.assertEqual([r["result"] for r in history], ["success", "error"])
        self.assertEqual(history[0]["affected"], 1)
        url = "/api/v1/notifications"
        self.assertEqual(self.client.get(url, headers=self.other).json()["unread"], 0)
        self.assertGreater(self.client.get(url, headers=self.owner).json()["unread"], 0)
        self.client.post(url + "/read", headers=self.owner)
        self.assertEqual(self.client.get(url, headers=self.owner).json()["unread"], 0)

    def test_smtp_capture(self):
        messages = []

        class Sink(StreamRequestHandler):
            def handle(self):
                self.wfile.write(b"220 localhost\r\n")
                for line in self.rfile:
                    if line.lower().startswith(b"quit"):
                        self.wfile.write(b"221 bye\r\n")
                        break
                    if line.lower().startswith(b"data"):
                        self.wfile.write(b"354 send\r\n")
                        messages.append(b"".join(iter(self.rfile.readline, b".\r\n")))
                    self.wfile.write(b"250 OK\r\n")

        headers = self.account("mail@example.test")
        self.client.put("/api/v1/notifications", headers=headers, json={"enabled": True, "email": True})
        with Session(self.engine) as db, db.begin():
            db.get(User, 1).verified = True
            notify(db, "security_test", user=1)
        with TCPServer(("127.0.0.1", 0), Sink) as server:
            server.timeout = 5
            thread = Thread(target=server.handle_request, daemon=True)
            thread.start()
            with patch.dict(os.environ, CF_SMTP_HOST="127.0.0.1", CF_SMTP_PORT=str(server.server_address[1])):
                for _ in range(2):
                    deliver(self.engine, int(time.time()))
            thread.join(6)
        self.assertEqual(len(messages), 1)
        self.assertIn(b"security_test", messages[0])
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(Notice.delivery)), "sent")
