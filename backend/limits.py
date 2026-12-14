"""Fixed windows serialized across processes using the application database."""
import hashlib
import os
import time

from fastapi import HTTPException
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.models import Quota


def bounded(name, default):
    value = int(os.getenv(name, str(default)))
    if not 1 <= value <= 86400:
        raise ValueError(name)
    return value


def shared(engine, keys):
    try:
        window = bounded("CF_LIMIT_WINDOW", 60)
        with Session(engine) as db, db.begin():
            # Quotas commit independently of an unsuccessful authentication.
            if engine.dialect.name == "postgresql":
                db.execute(text("SELECT pg_advisory_xact_lock(7529411)"))
            elif engine.dialect.name == "sqlite":
                db.execute(text("BEGIN IMMEDIATE"))
            else:
                raise ValueError("Unsupported quota backend")
            now = int(time.time())
            db.execute(delete(Quota).where(Quota.expires <= now))
            size = db.scalar(select(func.count()).select_from(Quota))
            blocked = False
            for raw, limit in keys:
                key = hashlib.sha256(raw.encode()).hexdigest()
                bucket = db.get(Quota, key)
                if not bucket:
                    if size >= 10000:
                        raise HTTPException(503, "Request limit capacity reached")
                    bucket = Quota(key=key, hits=0, expires=now + window)
                    db.add(bucket)
                    size += 1
                if bucket.hits >= limit:
                    blocked = True
                    break
                bucket.hits += 1
        if blocked:
            raise HTTPException(429, "Request limit reached", headers={"Retry-After": str(window)})
    except (SQLAlchemyError, ValueError):
        raise HTTPException(503, "Request limiting unavailable") from None


def guard(request, session, subject, scope="identity"):
    # Use only the ASGI peer. Proxy trust belongs to the server allow-list.
    peer = request.client.host if request.client else "unknown"
    mode = os.getenv("CF_LIMIT_MODE", "memory")
    if mode == "memory":
        from backend.auth import throttle
        if scope != "enquiry":
            throttle(peer, scope + ":" + subject)
        return  # Enquiries also have a transactionally locked campaign quota.
    if mode != "database":
        raise HTTPException(503, "Request limiting unavailable")
    try:
        limit = bounded("CF_LIMIT_" + scope.upper(), 10)
        ip_limit = bounded("CF_LIMIT_PEER", 60)
    except ValueError:
        raise HTTPException(503, "Invalid request limits") from None
    peer_key = "peer:" + peer
    if scope == "enquiry":
        peer_key += ":" + subject
    shared(session.get_bind(), [(peer_key, ip_limit), (scope + ":" + subject, limit)])
