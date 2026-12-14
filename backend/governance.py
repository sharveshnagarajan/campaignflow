"""Owner-assisted privacy requests and independent, verified moderation."""
import os
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session as DB

from backend.auth import audit, current_session, db, require_role
from backend.catalog import lock_campaign
from backend.models import Campaign, Consent, Decision, Lead, Membership, Report, Session, User

router = APIRouter(prefix="/api/v1")
privacy = "/organizations/{org_id}/leads/{lead_id}/privacy"


def owned(session, actor, org_id, lead_id):
    require_role(session, actor.user_id, org_id, {"owner"})
    row = session.scalar(select(Lead).join(Campaign).where(
        Campaign.organization_id == org_id, Lead.id == lead_id))
    if not row:
        raise HTTPException(404, "Enquiry not found")
    return row


@router.get(privacy)
def export(org_id: int, lead_id: int, actor: Session = Depends(current_session), session: DB = Depends(db)):
    from backend.leads import data
    row = owned(session, actor, org_id, lead_id)
    receipt = session.get(Consent, lead_id)
    result = {"enquiry": data(row), "consent": None if not receipt else {
        "accepted": receipt.accepted, "policy": receipt.policy, "purpose": receipt.purpose}}
    audit(session, actor.user_id, org_id, "privacy_export")
    session.commit()
    return result


@router.delete(privacy)
def erase(org_id: int, lead_id: int, reason: Literal["withdraw", "erase"],
          actor: Session = Depends(current_session), session: DB = Depends(db)):
    row = owned(session, actor, org_id, lead_id)
    session.delete(row)
    audit(session, actor.user_id, org_id, "privacy_" + reason)
    session.commit()
    return {"removed": True}


def moderator(actor: Session = Depends(current_session), session: DB = Depends(db)):
    user = session.get(User, actor.user_id)
    if not user.verified or str(user.id) not in os.getenv("CF_MODERATORS", "").split(","):
        raise HTTPException(403, "Independent moderator required")
    return user.id


@router.get("/moderation")
def queue(offset: int = 0, uid: int = Depends(moderator), session: DB = Depends(db)):
    excluded = select(Membership.organization_id).where(Membership.user_id == uid)
    rows = session.execute(select(Report, Campaign).join(Campaign).where(
        Campaign.organization_id.not_in(excluded)).order_by(Report.id.desc()).offset(max(offset, 0)).limit(50))
    return [{"id": r.id, "campaign": c.title, "category": r.category, "status": r.status,
             "created": r.created, "history": [{"action": d.action, "note": d.note, "at": d.created}
             for d in session.scalars(select(Decision).where(Decision.report_id == r.id).order_by(Decision.id))]}
            for r, c in rows]


class Review(BaseModel):
    action: Literal["review", "dismiss", "suspend", "restore"]
    note: str = Field(min_length=1, max_length=500)


@router.post("/moderation/{rid}")
def decide(rid: int, body: Review, uid: int = Depends(moderator), session: DB = Depends(db)):
    org = session.scalar(select(Campaign.organization_id).join(Report).where(Report.id == rid))
    if org is None or session.get(Membership, (uid, org)):
        raise HTTPException(404, "Report unavailable")
    cid = session.scalar(select(Report.campaign_id).where(Report.id == rid))
    campaign = lock_campaign(session, org, cid)
    report = session.get(Report, rid)
    allowed = {"open": {"review", "dismiss", "suspend"}, "review": {"dismiss", "suspend"},
               "suspend": {"restore"}}
    if body.action not in allowed.get(report.status, set()) or not body.note.strip():
        raise HTTPException(409, "Review transition unavailable")
    if body.action in ("suspend", "restore"):
        previous, target = ("published", "suspended") if body.action == "suspend" else ("suspended", "published")
        if campaign.status != previous:
            raise HTTPException(409, "Campaign state changed")
        campaign.status = target
    report.status = body.action
    session.add(Decision(report_id=rid, actor=uid, action=body.action, note=body.note, created=int(time.time())))
    audit(session, uid, org, "moderation_" + body.action)
    session.commit()
    return {"status": body.action}
