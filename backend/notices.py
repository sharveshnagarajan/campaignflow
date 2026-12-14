"""Transactional inbox with optional, local-only SMTP capture."""
import os
import smtplib
import time
from email.message import EmailMessage

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session as DB

from backend.auth import current_session, db
from backend.models import Membership, Notice, Preference, Session, User

router = APIRouter(prefix="/api/v1/notifications")


def notify(session, event, org=None, user=None):
    recipients = [user] if user else session.scalars(select(Membership.user_id).where(
        Membership.organization_id == org, Membership.role.in_(["owner", "admin"])))
    now = int(time.time())
    for uid in recipients:
        prefs = session.get(Preference, uid)
        if prefs and not prefs.enabled and org is not None:
            continue
        session.add(Notice(user_id=uid, organization_id=org, event=event, created=now,
                           delivery="queued" if prefs and prefs.email else "off", due=now))


def visible(uid):
    orgs = select(Membership.organization_id).where(
        Membership.user_id == uid, Membership.role.in_(["owner", "admin"]))
    return (Notice.user_id == uid, Notice.organization_id.is_(None) | Notice.organization_id.in_(orgs))


@router.get("")
def inbox(actor: Session = Depends(current_session), session: DB = Depends(db)):
    filters = visible(actor.user_id)
    rows = session.scalars(select(Notice).where(*filters).order_by(Notice.id.desc()).limit(50))
    pref = session.get(Preference, actor.user_id)
    return {"enabled": pref.enabled if pref else True, "email": pref.email if pref else False,
            "unread": session.scalar(select(func.count(Notice.id)).where(*filters, Notice.seen.is_(False))),
            "items": [{"event": r.event, "created": r.created, "organization": r.organization_id,
                       "read": r.seen, "delivery": r.delivery} for r in rows]}


class Settings(BaseModel):
    email: bool
    enabled: bool


@router.put("")
def configure(data: Settings, actor: Session = Depends(current_session), session: DB = Depends(db)):
    session.merge(Preference(user_id=actor.user_id, **data.model_dump()))
    session.commit()
    return data


@router.post("/read")
def read(actor: Session = Depends(current_session), session: DB = Depends(db)):
    session.execute(update(Notice).where(*visible(actor.user_id)).values(seen=True))
    session.commit()
    return {"read": True}


def deliver(engine, now):
    host = os.getenv("CF_SMTP_HOST", "")
    if host not in {"127.0.0.1", "mailpit"}:
        return
    with DB(engine) as session, session.begin():
        nid = session.scalar(select(Notice.id).where(Notice.delivery == "queued",
                              Notice.due <= now).order_by(Notice.id).limit(1))
        if nid is None or not session.execute(update(Notice).where(
                Notice.id == nid, Notice.delivery == "queued", Notice.due <= now
        ).values(attempts=Notice.attempts + 1)).rowcount:
            return
        row = session.get(Notice, nid)
        pref = session.get(Preference, row.user_id)
        user = session.get(User, row.user_id)
        if (not pref or not pref.email or not user.verified or not user.email.endswith(".test")
                or not session.scalar(select(Notice.id).where(Notice.id == nid, *visible(row.user_id)))):
            row.delivery = "skipped"
            return
        message = EmailMessage()
        message["From"] = "workspace@campaignflow.test"
        message["To"] = user.email
        message["Subject"] = "CampaignFlow local activity"
        message["Message-ID"] = f"<notice-{nid}@campaignflow.test>"
        message.set_content(row.event)
        try:
            with smtplib.SMTP(host, int(os.getenv("CF_SMTP_PORT", "1025")), timeout=4) as smtp:
                smtp.send_message(message)
            row.delivery = "sent"
        except (OSError, ValueError, smtplib.SMTPException):
            row.due = now + 60 * row.attempts
            if row.attempts >= 3:
                row.delivery = "failed"
