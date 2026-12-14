import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from backend.auth import throttle, attempts
from fastapi import HTTPException

class RecoveryTests(unittest.TestCase):
    def test_sqlite_backup_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/"source.db"
            backup=Path(folder)/"backup.db"
            with closing(sqlite3.connect(source)) as db:
                db.execute("CREATE TABLE fixture (value TEXT)")
                db.execute("INSERT INTO fixture VALUES ('fictional')")
                db.commit()
                with closing(sqlite3.connect(backup)) as target:
                    db.backup(target)
            with closing(sqlite3.connect(backup)) as restored:
                self.assertEqual(restored.execute("PRAGMA integrity_check").fetchone()[0],"ok")
                self.assertEqual(restored.execute("SELECT value FROM fixture").fetchone()[0],"fictional")

    def test_concurrent_throttle(self):
        attempts.clear()
        def attempt(_):
            try:
                throttle("fixture","fixture@example.test")
                return True
            except HTTPException:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt,range(30))),10)
        attempts.clear()

    def test_application_backup(self):
        from backend.models import Base, Organization, User, Membership
        from backend.db import make_engine
        from sqlalchemy.orm import Session
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/"app.db"
            backup=Path(folder)/"restored.db"
            engine=make_engine("sqlite:///"+str(source))
            Base.metadata.create_all(engine)
            with Session(engine) as session:
                session.add_all([Organization(id=1,name="Fixture",slug="fixture"),User(id=1,email="fixture@example.test",password_hash="fixture")])
                session.flush()
                session.add(Membership(user_id=1,organization_id=1,role="owner"))
                session.commit()
            engine.dispose()
            with closing(sqlite3.connect(source)) as db, closing(sqlite3.connect(backup)) as target:
                db.backup(target)
                self.assertEqual(target.execute("PRAGMA integrity_check").fetchone()[0],"ok")
                self.assertEqual(target.execute("PRAGMA foreign_key_check").fetchall(),[])
            restored=make_engine("sqlite:///"+str(backup))
            with Session(restored) as session:
                self.assertEqual(session.get(Membership,(1,1)).role,"owner")
                self.assertEqual(session.get(Organization,1).slug,"fixture")
            restored.dispose()
