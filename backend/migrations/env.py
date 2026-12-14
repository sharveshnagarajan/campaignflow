from alembic import context
from backend.db import make_engine
from backend.models import Base

if context.is_offline_mode():
    raise RuntimeError("Offline migrations not configured")
engine = make_engine()
try:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
finally:
    engine.dispose()
