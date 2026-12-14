"""Low-cardinality process metrics and operator-only database counters."""
import json
import logging
import os
import resource
import time
import uuid
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session as DB

from backend.auth import current_session, db
from backend.models import AuditEvent, Job, JobRun, Notice, Session, User

router = APIRouter()
lock = Lock()
started = time.monotonic()
counts = {"requests": 0, "errors": 0, "duration_ms": 0, "limited": 0}


async def observe(request, call_next):
    key = uuid.uuid4().hex
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = key
        return response
    finally:
        duration = round((time.perf_counter() - start) * 1000, 2)
        with lock:
            counts["requests"] += 1
            counts["duration_ms"] += duration
            counts["errors"] += int(status >= 500)
            counts["limited"] += int(status == 429)
        if os.getenv("CF_LOG_REQUESTS") == "1":
            logging.getLogger("uvicorn.error").info(json.dumps({
                "request_id": key, "status": status, "duration_ms": duration}))


@router.get("/api/v1/ready")
def ready(session: DB = Depends(db)):
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable") from None
    return {"database": "ok"}


@router.get("/api/v1/operations")
def dashboard(actor: Session = Depends(current_session), session: DB = Depends(db)):
    if (str(actor.user_id) not in os.getenv("CF_OPERATORS", "").split(",")
            or not session.get(User, actor.user_id).verified):
        raise HTTPException(403, "Verified operator required")
    with lock:
        snapshot = counts.copy()
    n = max(snapshot["requests"], 1)
    snapshot.update(uptime_s=int(time.monotonic() - started), process=os.getpid(),
                    mean_ms=round(snapshot.pop("duration_ms") / n, 2),
                    error_percent=round(100 * snapshot["errors"] / n, 2),
                    rss_native=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    cpu_s=round(time.process_time(), 2))
    for key, model, condition in [
        ("scheduled", Job, Job.state == "queued"), ("failed", Job, Job.state == "failed"),
        ("outbox", Notice, Notice.delivery == "queued"), ("delivery_failed", Notice, Notice.delivery == "failed"),
        ("login_failures_24h", AuditEvent, (AuditEvent.action == "login_failed") &
         (AuditEvent.created >= int(time.time()) - 86400))]:
        snapshot[key] = session.scalar(select(func.count()).select_from(model).where(condition))
    snapshot["last_run_utc"] = session.scalar(select(func.max(JobRun.at)))
    return dict(snapshot, database="ok")
