import unittest
import tempfile
import os
from unittest.mock import patch
from alembic.config import Config
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from backend.db import make_engine

class DatabaseTests(unittest.TestCase):
    def test_migration_and_tenant_constraint(self):
        with tempfile.TemporaryDirectory() as directory:
            url = "sqlite:///" + directory + "/test.sqlite3"
            with patch.dict(os.environ, {"DATABASE_URL": url}):
                config = Config("backend/alembic.ini")
                command.upgrade(config, "head")
                engine = make_engine(url)
                self.assertIn("campaigns", inspect(engine).get_table_names())
                with engine.begin() as conn:
                    conn.execute(text("INSERT INTO organizations VALUES (1,'A','a'),(2,'B','b')"))
                    conn.execute(text("INSERT INTO brands (id,organization_id,name) VALUES (1,1,'Brand')"))
                with self.assertRaises(IntegrityError):
                    with engine.begin() as conn:
                        conn.execute(text("INSERT INTO campaigns (id,organization_id,brand_id,slug,title,status) VALUES (1,2,1,'x','X','draft')"))
                engine.dispose()
                command.downgrade(config, "base")
                engine = make_engine(url)
                self.assertNotIn("campaigns", inspect(engine).get_table_names())
                engine.dispose()
