"""Run each direct AuthTests scenario in a new migrated database on a local test cluster."""
import os
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError

from backend.db import make_engine


def migrated_engine(case):
    url = make_url(os.environ["DATABASE_URL"])
    local_socket = (not url.host and set(url.query) == {"host"}
                    and isinstance(url.query["host"], str) and url.query["host"].startswith("/")
                    and "," not in url.query["host"])
    local_tcp = not url.query and url.host in {"localhost", "127.0.0.1"}
    if (url.drivername != "postgresql+psycopg" or url.database != "cf_test"
            or not (local_socket or local_tcp)):
        raise ValueError("Use a dedicated local PostgreSQL cluster and cf_test database")
    name = "cf_case_" + uuid4().hex
    admin = make_engine(url).execution_options(isolation_level="AUTOCOMMIT")
    case.addCleanup(admin.dispose)
    with admin.connect() as connection:
        connection.exec_driver_sql(f'CREATE DATABASE "{name}"')

    def cleanup():
        with admin.connect() as connection:
            connection.exec_driver_sql(f'DROP DATABASE "{name}"')

    case.addCleanup(cleanup)
    target = url.set(database=name)
    engine = make_engine(target)
    case.addCleanup(engine.dispose)
    case.assertEqual(engine.dialect.name, "postgresql")
    with patch.dict(os.environ, DATABASE_URL=target.render_as_string(hide_password=False)):
        config = Config("backend/alembic.ini")
        command.upgrade(config, "head")
        if isinstance(case, Rollback):
            command.downgrade(config, "base")
            command.upgrade(config, "head")
    with engine.connect() as connection:
        case.assertEqual(connection.scalar(text("SELECT current_database()")), name)
        case.assertEqual(connection.scalar(text("SELECT version_num FROM alembic_version")), "0009")
    return engine


class Rollback(unittest.TestCase):
    def test_transaction(self):
        engine = migrated_engine(self)
        with self.assertRaises(IntegrityError), engine.begin() as db:
            db.execute(text("INSERT INTO organizations(name, slug) VALUES ('North','same')"))
            db.execute(text("INSERT INTO organizations(name, slug) VALUES ('South','same')"))
        with engine.connect() as db:
            self.assertEqual(db.scalar(text("SELECT count(*) FROM organizations")), 0)


def cases(suite):
    for case in suite:
        if isinstance(case, unittest.TestSuite):
            yield from cases(case)
        else:
            yield case


if __name__ == "__main__":
    loader = unittest.TestLoader()
    discovered = loader.discover(str(Path("backend/tests")))
    if loader.errors:
        raise RuntimeError(loader.errors)
    import test_auth
    selected = unittest.TestSuite([Rollback("test_transaction")])
    for case in cases(discovered):
        if isinstance(case, test_auth.AuthTests) and case._testMethodName in vars(type(case)):
            case.engine_factory = migrated_engine
            selected.addTest(case)
    if selected.countTestCases() < 20:
        raise RuntimeError("Application suite discovery incomplete")
    result = unittest.TextTestRunner(verbosity=2).run(selected)
    raise SystemExit(not result.wasSuccessful() or bool(result.skipped))
