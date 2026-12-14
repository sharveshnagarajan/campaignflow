"""A due row and its effects commit together. Workers can restart between polls."""
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session as DB

from backend.auth import audit, current_session, db, require_role
from backend.catalog import MANAGE, Transition, apply_transition, lock_campaign
from backend.models import Job, JobRun, Organization, Publication, Session
from backend.notices import notify
from backend.retention import run

router = APIRouter(prefix="/api/v1/organizations/{org_id}/jobs")


class Plan(BaseModel):
    kind: Literal["publish", "withdraw", "retention"]
    due: AwareDatetime
    campaign_id: int | None = Field(None, gt=0)
    days: int | None = Field(None, ge=30, le=3650)


def authorize(session, uid, org, kind):
    require_role(session, uid, org, {"owner"} if kind == "retention" else MANAGE)


@router.get("")
def calendar(org_id: int, actor: Session = Depends(current_session), session: DB = Depends(db)):
    role = require_role(session, actor.user_id, org_id, MANAGE).role
    query = select(Job).where(Job.organization_id == org_id)
    if role != "owner":
        query = query.where(Job.kind != "retention")
    rows = session.scalars(query.order_by((Job.state == "queued").desc(), Job.due).limit(100))
    return [{"id": j.id, "kind": j.kind, "campaign": j.campaign_id, "due": j.due, "days": j.days,
             "state": j.state, "attempts": j.attempts, "history": [
                 {"at": r.at, "result": r.result, "affected": r.affected}
                 for r in session.scalars(select(JobRun).where(JobRun.job_id == j.id)
                                          .order_by(JobRun.id.desc()).limit(10))]} for j in rows]


@router.get("/preview")
def preview(org_id: int, days: int, actor: Session = Depends(current_session), session: DB = Depends(db)):
    authorize(session, actor.user_id, org_id, "retention")
    if not 30 <= days <= 3650:
        raise HTTPException(422, "Invalid retention")
    return {"eligible": run(session, org_id, days)}


def locked(session, org, jid):
    result = session.execute(update(Job).where(Job.organization_id == org, Job.id == jid,
                              Job.state == "queued").values(state="queued"))
    if not result.rowcount:
        raise HTTPException(409, "Job unavailable")
    return session.get(Job, jid, populate_existing=True)


@router.post("")
@router.put("/{jid}")
def plan(org_id: int, data: Plan, jid: int | None = None, actor: Session = Depends(current_session),
         session: DB = Depends(db)):
    authorize(session, actor.user_id, org_id, data.kind)
    due = int(data.due.timestamp())
    if not time.time() < due <= 2147483647:
        raise HTTPException(422, "Choose a future date before 2038")
    session.execute(update(Organization).where(Organization.id == org_id).values(name=Organization.name))
    job = locked(session, org_id, jid) if jid else Job(organization_id=org_id)
    if jid and (job.kind != data.kind or job.campaign_id != data.campaign_id):
        raise HTTPException(409, "Only timing and retention period are editable")
    if data.kind == "retention":
        if not data.days or data.campaign_id:
            raise HTTPException(422, "Specify retention days only")
    else:
        if not data.campaign_id or data.days:
            raise HTTPException(422, "Specify a campaign only")
        campaign = lock_campaign(session, org_id, data.campaign_id)
        snapshot = session.get(Publication, campaign.id)
        if not snapshot or campaign.status not in (["approved"] if data.kind == "publish" else ["approved", "published"]):
            raise HTTPException(409, "Approved snapshot required")
        job.revision = snapshot.version
    duplicate = session.scalar(select(Job.id).where(
        Job.organization_id == org_id, Job.kind == data.kind, Job.state == "queued",
        Job.campaign_id == data.campaign_id, Job.id != (jid or 0)))
    if duplicate:
        raise HTTPException(409, "Edit the existing schedule")
    job.actor, job.kind, job.due, job.campaign_id = actor.user_id, data.kind, due, data.campaign_id
    job.days, job.attempts = data.days, 0
    session.add(job)
    audit(session, actor.user_id, org_id, "schedule_" + data.kind)
    session.commit()
    return {"id": job.id}


@router.delete("/{jid}")
def cancel(org_id: int, jid: int, actor: Session = Depends(current_session), session: DB = Depends(db)):
    authorize(session, actor.user_id, org_id, "publish")
    job = locked(session, org_id, jid)
    authorize(session, actor.user_id, org_id, job.kind)
    job.state = "cancelled"
    audit(session, actor.user_id, org_id, "schedule_cancel")
    session.commit()
    return {"cancelled": True}


def execute(engine, jid, now):
    with DB(engine) as session, session.begin():
        if not session.execute(update(Job).where(Job.id == jid, Job.state == "queued",
                               Job.due <= now).values(attempts=Job.attempts + 1)).rowcount:
            return
        job = session.get(Job, jid)
        count = 0
        try:
            with session.begin_nested():
                authorize(session, job.actor, job.organization_id, job.kind)
                if job.kind == "retention":
                    count = run(session, job.organization_id, job.days, True)
                else:
                    if not job.campaign_id:
                        raise HTTPException(409)
                    campaign = lock_campaign(session, job.organization_id, job.campaign_id)
                    snap = session.get(Publication, campaign.id)
                    expected = "approved" if job.kind == "publish" else "published"
                    if campaign.status != expected or not snap or snap.version != job.revision:
                        raise HTTPException(409)
                    target = "published" if job.kind == "publish" else "draft"
                    apply_transition(job.organization_id, campaign.id, Transition(status=target), job.actor, session)
                    count = 1
            result = "success"
            job.attempts = 0
            if job.kind == "retention":
                job.due = now + 86400
            else:
                job.state = "done"
        except Exception as error:
            result = "blocked" if isinstance(error, HTTPException) else "error"
            if job.attempts >= 3 or result == "blocked":
                job.state = "failed"
                notify(session, "schedule_failed", org=job.organization_id)
            else:
                job.due = now + 60 * job.attempts
        session.add(JobRun(job_id=jid, at=now, result=result, affected=count))
        audit(session, job.actor, job.organization_id, "job_" + job.kind + "_" + result)


def tick(engine, now=None):
    now = int(time.time()) if now is None else now
    with DB(engine) as session:
        ids = list(session.scalars(select(Job.id).where(Job.due <= now, Job.state == "queued")
                                   .order_by(Job.due, Job.id).limit(50)))
    for jid in ids:
        execute(engine, jid, now)
