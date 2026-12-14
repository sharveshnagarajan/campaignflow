import os
from sqlalchemy import create_engine, event

def make_engine(url=None):
    engine = create_engine(url or os.environ.get("DATABASE_URL", "sqlite:///campaignflow.sqlite3"))
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
    return engine
