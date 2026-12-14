import os
from unittest import TestCase
from unittest.mock import patch
from sqlalchemy.orm import Session
import test_auth
from backend.models import User


class Operations(TestCase):
    setUp = test_auth.AuthTests.setUp
    tearDown = test_auth.AuthTests.tearDown
    account = test_auth.AuthTests.account

    @patch.dict(os.environ, CF_OPERATORS="1")
    def test_private_dashboard(self):
        path = "/api/v1/operations"
        self.assertEqual(self.client.get(path).status_code, 401)
        headers = self.account("ops@example.test")
        self.assertEqual(self.client.get(path, headers=headers).status_code, 403)
        with Session(self.engine) as db, db.begin():
            db.get(User, 1).verified = True
        result = self.client.get(path, headers=headers)
        self.assertEqual(result.json()["database"], "ok")
        self.assertEqual(result.json()["failed"], 0)
        self.assertNotIn("ops@example", result.text)
        self.assertEqual(len(result.headers["x-request-id"]), 32)
        self.assertEqual(self.client.get("/api/v1/ready").status_code, 200)
