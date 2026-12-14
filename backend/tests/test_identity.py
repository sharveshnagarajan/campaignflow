import os
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.app import app
from backend.auth import digest
from backend.identity import outbox
from backend.models import IdentityToken
import test_auth

AUTH = "/api/v1/auth/"
ORIGIN = "https://workspace.test"
HEADERS = {"Origin": ORIGIN, "X-CF-CSRF": "1"}
DATA = {"email": "person@example.test", "password": "long-test-password"}


class IdentityTests(test_auth.AuthTests):
    def setUp(self):
        super().setUp()
        env = patch.dict(os.environ, CF_TEST_MAIL="1", CF_REQUIRE_VERIFIED="0",
                         CF_COOKIE_SESSIONS="0", CF_ORIGIN=ORIGIN)
        env.start()
        self.addCleanup(env.stop)
        outbox.clear()
        self.addCleanup(outbox.clear)

    def post(self, path, body=DATA):
        return self.client.post(AUTH + path, json=body)

    def test_verification(self):
        self.assertEqual(self.post("register").status_code, 201)
        original = outbox[-1][2]
        headers = {"Authorization": "Bearer " + self.post("login").json()["access_token"]}
        os.environ["CF_REQUIRE_VERIFIED"] = "1"
        self.assertEqual(self.client.get("/api/v1/organizations", headers=headers).status_code, 403)
        self.assertEqual(self.post("login").status_code, 403)
        self.post("verification/request")
        token = {"token": outbox[-1][2]}
        self.assertEqual(self.post("verification/confirm", {"token": original}).status_code, 400)
        self.assertEqual(self.post("verification/confirm", token).status_code, 200)
        self.assertEqual(self.post("verification/confirm", token).status_code, 400)
        self.assertEqual(self.post("login").status_code, 200)

    def test_reset(self):
        headers = self.account(DATA["email"])
        known = self.post("recovery/request")
        unknown = self.post("recovery/request", {"email": "absent@example.test"})
        self.assertEqual(known.json(), unknown.json())
        token = outbox[-1][2]
        self.assertEqual(self.post("verification/confirm", {"token": token}).status_code, 400)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(IdentityToken, token))
            db.get(IdentityToken, digest(token)).expires = 0
            db.commit()
        body = {"password": "replacement-password", "token": token}
        self.assertEqual(self.post("recovery/confirm", body).status_code, 400)
        self.post("recovery/request")
        body["token"] = outbox[-1][2]
        self.assertEqual(self.post("recovery/confirm", body).status_code, 200)
        self.assertEqual(self.post("recovery/confirm", body).status_code, 400)
        self.assertEqual(self.client.get("/api/v1/organizations", headers=headers).status_code, 401)
        self.assertEqual(self.post("login", dict(DATA, password="test-password-only-123")).status_code, 401)
        self.assertEqual(self.post("login", dict(DATA, password=body["password"])).status_code, 200)

    def test_cookie(self):
        os.environ["CF_COOKIE_SESSIONS"] = "1"
        with TestClient(app, base_url=ORIGIN) as client:
            for path in ("register", "login", "recovery/request"):
                self.assertEqual(client.post(AUTH + path, json=DATA).status_code, 403)
            client.headers.update(HEADERS)
            self.assertEqual(client.post(AUTH + "register", json=DATA).status_code, 201)
            result = client.post(AUTH + "login", json=DATA)
            self.assertEqual(result.json(), {"expires_in": 3600})
            for flag in ("__Host-cf-session=", "Secure", "HttpOnly", "SameSite=strict", "Path=/"):
                self.assertIn(flag, result.headers["set-cookie"])
            self.assertEqual(client.get("/api/v1/organizations").status_code, 200)
            for bad in ({"Origin": "https://other.test"}, {"X-CF-CSRF": "0"}):
                self.assertEqual(client.post(AUTH + "logout", headers=bad).status_code, 403)
            self.assertEqual(client.post(AUTH + "revoke-all").status_code, 200)
            self.assertNotIn("__Host-cf-session", client.cookies)
            self.assertEqual(client.get("/api/v1/organizations").status_code, 401)

    def test_redaction_and_mail_disabled(self):
        os.environ["CF_TEST_MAIL"] = "0"
        self.post("register")
        self.post("recovery/request")
        self.assertFalse(outbox)
        result = self.post("recovery/confirm", {"token": "secret", "password": "secret"})
        self.assertEqual(result.status_code, 422)
        self.assertNotIn("secret", result.text)

    def test_registration_privacy_and_validation(self):
        os.environ["CF_REQUIRE_VERIFIED"] = "1"
        first = self.post("register")
        duplicate = self.post("register")
        self.assertEqual((first.status_code, first.json()), (duplicate.status_code, duplicate.json()))
        self.assertEqual(len(outbox), 1)
        self.assertEqual(first.headers["cache-control"], "no-store")
        invalid = self.client.post("/api/v1/quality", json={"extra": "confidential"})
        self.assertNotIn("confidential", invalid.text)
        self.assertEqual(invalid.headers["cross-origin-resource-policy"], "same-origin")

    def test_atomic_signup(self):
        from backend.models import User
        from sqlalchemy import select
        from sqlalchemy.exc import IntegrityError

        with patch("backend.identity.issue", side_effect=IntegrityError(None, None, Exception())):
            self.assertEqual(self.post("register").status_code, 409)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(User.id)))
            self.assertIsNone(db.scalar(select(IdentityToken.user_id)))
        self.assertFalse(outbox)
        self.assertEqual(self.post("register").status_code, 201)

    def test_required_mail_unavailable(self):
        with patch.dict(os.environ, CF_TEST_MAIL="0", CF_REQUIRE_VERIFIED="1"):
            self.assertEqual(self.post("register").status_code, 503)
        self.assertEqual(self.post("register").status_code, 201)

    def test_reset_preserves_verification_and_replaces_old_reset(self):
        self.assertEqual(self.post("register").status_code, 201)
        verification = outbox[-1][2]
        self.post("recovery/request")
        old = outbox[-1][2]
        self.post("recovery/request")
        password = "another-fictional-passphrase"
        for code, status in [(old, 400), (outbox[-1][2], 200)]:
            self.assertEqual(self.post("recovery/confirm", {"token": code, "password": password}).status_code, status)
        self.assertEqual(self.post("verification/confirm", {"token": verification}).status_code, 200)

    def test_confirmation_limit(self):
        for attempt in range(11):
            result = self.post("verification/confirm", {"token": "x" * 43})
            self.assertEqual(result.status_code, 400 if attempt < 10 else 429)
        self.assertEqual(result.headers["retry-after"], "60")

    def test_reset_between_password_check_and_session_creation(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        from backend.auth import hasher
        from backend.models import Session as Login
        from sqlalchemy import select

        self.assertEqual(self.post("register").status_code, 201)
        self.assertEqual(self.post("login").status_code, 200)
        self.post("recovery/request")
        body = {"token": outbox[-1][2], "password": "fictional-replacement-only"}
        checked, resume = Event(), Event()
        original = hasher.verify

        def pause(*args):
            valid = original(*args)
            checked.set()
            if not resume.wait(10):
                raise RuntimeError("Reset timed out")
            return valid

        with TestClient(app) as other, ThreadPoolExecutor(1) as pool, patch("backend.auth.hasher") as verifier:
            verifier.verify.side_effect = pause
            pending = pool.submit(other.post, AUTH + "login", json=DATA)
            try:
                self.assertTrue(checked.wait(10))
                self.assertEqual(self.post("recovery/confirm", body).status_code, 200)
            finally:
                resume.set()
            self.assertEqual(pending.result(timeout=10).status_code, 401)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(Login.user_id)))
