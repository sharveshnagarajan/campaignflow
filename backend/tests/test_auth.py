import unittest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session as DBSession
from sqlalchemy import select
from backend.app import app
from backend.auth import db, digest
from backend.db import make_engine
from backend.models import Base, User, Session, Membership

class AuthTests(unittest.TestCase):
    def setUp(self):
        from backend.auth import attempts
        attempts.clear()
        import tempfile
        self.directory = tempfile.TemporaryDirectory()
        if hasattr(self, "engine_factory"):
            self.engine = self.engine_factory(self)
            self.assertEqual(self.engine.dialect.name, "postgresql")
        else:
            self.engine = make_engine("sqlite:///" + self.directory.name + "/test.sqlite3")
            Base.metadata.create_all(self.engine)
        def override():
            with DBSession(self.engine) as session:
                yield session
        app.dependency_overrides[db] = override
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.engine.dispose()
        self.directory.cleanup()

    def account(self, email):
        data = {"email": email, "password": "test-password-only-123"}
        self.assertEqual(self.client.post("/api/v1/auth/register", json=data).status_code, 201)
        response = self.client.post("/api/v1/auth/login", json=data)
        self.assertEqual(response.status_code, 200)
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    def test_isolation_and_logout(self):
        a = self.account("a@example.test")
        b = self.account("b@example.test")
        result = self.client.post("/api/v1/organizations", headers=a, json={"name":"A","slug":"a"})
        self.assertEqual(result.status_code, 201)
        path = "/api/v1/organizations/" + str(result.json()["id"])
        self.assertEqual(self.client.get(path, headers=a).json()["role"], "owner")
        self.assertEqual(self.client.get(path, headers=b).status_code, 403)
        self.assertEqual(self.client.get(path).status_code, 401)
        self.assertEqual(self.client.post("/api/v1/auth/logout", headers=a).status_code, 200)
        self.assertEqual(self.client.get(path, headers=a).status_code, 401)

    def test_hash_and_expiry(self):
        headers = self.account("a@example.test")
        token = headers["Authorization"].split()[1]
        with DBSession(self.engine) as session:
            user = session.scalar(select(User))
            self.assertTrue(user.password_hash.startswith("$argon2id$"))
            record = session.get(Session, digest(token))
            self.assertNotEqual(record.token_hash, token)
            record.expires = 0
            session.commit()
        self.assertEqual(self.client.post("/api/v1/organizations", headers=headers, json={"name":"A","slug":"a"}).status_code, 401)

    def test_invalid_login(self):
        self.assertEqual(self.client.post("/api/v1/auth/login", json={"email":"missing@example.test","password":"wrong-password-123"}).status_code, 401)
