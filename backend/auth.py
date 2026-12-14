"""Local-development authentication. Public registration is not release-ready."""
import hashlib
import os
import secrets
import time
from threading import Lock
from collections import OrderedDict
from typing import Literal
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select, delete, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from backend.db import make_engine
from backend.models import User, Session, Membership, Organization, AuditEvent

router = APIRouter(prefix="/api/v1")
hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_urlsafe(32))
bearer = HTTPBearer(auto_error=False)
engine = make_engine()

def db():
    with DBSession(engine) as session:
        yield session

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=12, max_length=128)

class OrgInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

def check_origin(request: Request):
    if os.getenv("CF_COOKIE_SESSIONS") != "1" or request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    origin = os.getenv("CF_ORIGIN", "")
    if (not origin.startswith("https://") or request.headers.getlist("origin") != [origin]
            or request.headers.getlist("x-cf-csrf") != ["1"]):
        raise HTTPException(403, "CSRF check failed")


def current_session(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                    session: DBSession = Depends(db)):
    cookie_mode = os.environ.get("CF_COOKIE_SESSIONS") == "1"
    token = request.cookies.get("__Host-cf-session") if cookie_mode else (credentials.credentials if credentials else None)
    check_origin(request)
    record = session.get(Session, digest(token)) if token else None
    if not record or record.expires <= int(time.time()):
        raise HTTPException(401, "Authentication required")
    if os.getenv("CF_REQUIRE_VERIFIED") == "1" and not session.get(User, record.user_id).verified:
        raise HTTPException(403, "Email verification required")
    return record

def require_role(session, user_id, org_id, roles):
    membership = session.get(Membership, (user_id, org_id))
    if not membership or membership.role not in roles:
        raise HTTPException(403, "Access denied")
    return membership

@router.post("/auth/register", status_code=201)
def register(data: Credentials, request: Request, session: DBSession = Depends(db)):
    check_origin(request)
    throttle(request.client.host if request.client else "unknown", data.email.strip().lower())
    if os.getenv("CF_REQUIRE_VERIFIED") == "1" and os.getenv("CF_TEST_MAIL") != "1":
        raise HTTPException(503, "Verification transport unavailable")
    from backend.identity import issue, deliver
    user = User(email=data.email.strip().lower(), password_hash=hasher.hash(data.password))
    session.add(user)
    try:
        session.flush()
        message = issue(session, user, "verify")
        session.commit()
    except IntegrityError:
        session.rollback()
        if os.getenv("CF_REQUIRE_VERIFIED") == "1":
            return {"registered": True}
        raise HTTPException(409, "Registration unavailable")
    deliver(message)
    return {"registered": True}

@router.post("/auth/login")
def login(data: Credentials, request: Request, response: Response, session: DBSession = Depends(db)):
    check_origin(request)
    throttle(request.client.host if request.client else "unknown", data.email.strip().lower())
    user = session.scalar(select(User).where(User.email == data.email.strip().lower()))
    try:
        valid = hasher.verify(user.password_hash if user else dummy_hash, data.password)
    except VerificationError:
        valid = False
    if not user or not valid:
        audit(session, None, None, "login_failed")
        session.commit()
        raise HTTPException(401, "Invalid credentials")
    if os.environ.get("CF_REQUIRE_VERIFIED") == "1" and not user.verified:
        raise HTTPException(403,"Email verification required")
    # Serialize session creation with recovery and reject stale password checks.
    locked = session.execute(update(User).where(
        User.id == user.id, User.password_hash == user.password_hash
    ).values(verified=User.verified))
    if locked.rowcount != 1:
        raise HTTPException(401, "Invalid credentials")
    token = secrets.token_urlsafe(32)
    audit(session, user.id, None, "login_success")
    session.execute(delete(Session).where(Session.user_id==user.id, Session.expires<=int(time.time())))
    session.add(Session(token_hash=digest(token), user_id=user.id, expires=int(time.time()) + 3600))
    session.commit()
    if os.environ.get("CF_COOKIE_SESSIONS") == "1":
        response.set_cookie("__Host-cf-session",token,max_age=3600,secure=True,httponly=True,samesite="strict",path="/")
        return {"expires_in":3600}
    return {"access_token": token, "token_type": "bearer", "expires_in": 3600}

@router.post("/auth/logout")
def logout(response: Response, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    audit(session, record.user_id, None, "logout")
    session.delete(record)
    session.commit()
    response.delete_cookie("__Host-cf-session",path="/",secure=True,httponly=True,samesite="strict")
    return {"logged_out": True}

@router.post("/organizations", status_code=201)
def create_org(data: OrgInput, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    org = Organization(name=data.name, slug=data.slug)
    session.add(org)
    try:
        session.flush()
        session.add(Membership(user_id=record.user_id, organization_id=org.id, role="owner"))
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Organization unavailable")
    return {"id": org.id, "name": org.name, "slug": org.slug}

@router.get("/organizations/{org_id}")
def get_org(org_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    membership = require_role(session, record.user_id, org_id, {"owner", "admin", "author", "viewer", "reviewer"})
    org = session.get(Organization, org_id)
    return {"id": org.id, "name": org.name, "role": membership.role}

@router.get("/organizations")
def list_organizations(record: Session = Depends(current_session), session: DBSession = Depends(db)):
    rows = session.execute(select(Organization, Membership.role).join(Membership, Membership.organization_id == Organization.id).where(Membership.user_id == record.user_id).order_by(Organization.id))
    return [{"id": org.id, "name": org.name, "slug": org.slug, "role": role} for org, role in rows]

attempts = OrderedDict()
attempt_lock = Lock()

def throttle(ip, email):
    now = time.monotonic()
    with attempt_lock:
        keys = [("ip", ip, 60), ("account", email, 10)]
        for kind, value, limit in keys:
            key = (kind, digest(value))
            start, count = attempts.get(key, (now, 0))
            if now-start >= 60:
                start, count = now, 0
            if count >= limit:
                raise HTTPException(429, "Too many login attempts", headers={"Retry-After":"60"})
            attempts[key] = (start, count+1)
            attempts.move_to_end(key)
        while len(attempts)>10000:
            attempts.popitem(last=False)

def audit(session, actor, org, action):
    session.add(AuditEvent(actor_id=actor, organization_id=org, action=action, created=int(time.time())))

@router.post("/auth/revoke-all")
def revoke_all(response: Response, record: Session=Depends(current_session), session: DBSession=Depends(db)):
    uid=record.user_id
    session.execute(delete(Session).where(Session.user_id==uid))
    audit(session,uid,None,"revoke_all")
    session.commit()
    response.delete_cookie("__Host-cf-session",path="/",secure=True,httponly=True,samesite="strict")
    return {"revoked":True}

class MemberInput(BaseModel):
    email: str = Field(max_length=254)
    role: Literal["admin","author","reviewer","viewer"]

@router.get("/organizations/{org_id}/members")
def members(org_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,{"owner"})
    return [{"user_id":u.id,"email":u.email,"role":m.role} for u,m in session.execute(select(User,Membership).join(Membership).where(Membership.organization_id==org_id))]

@router.put("/organizations/{org_id}/members")
def set_member(org_id:int,data:MemberInput,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    session.execute(update(Organization).where(Organization.id==org_id).values(name=Organization.name))
    require_role(session,record.user_id,org_id,{"owner"})
    user=session.scalar(select(User).where(User.email==data.email.strip().lower()))
    if not user: raise HTTPException(404,"Account not found")
    member=session.get(Membership,(user.id,org_id))
    if member and member.role=="owner": raise HTTPException(409,"Owner protected")
    if member: member.role=data.role
    else: session.add(Membership(user_id=user.id,organization_id=org_id,role=data.role))
    audit(session,record.user_id,org_id,"member_role_changed")
    session.commit()
    return {"updated":True}

@router.delete("/organizations/{org_id}/members/{uid}",status_code=204)
def remove_member(org_id:int,uid:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    session.execute(update(Organization).where(Organization.id==org_id).values(name=Organization.name))
    require_role(session,record.user_id,org_id,{"owner"})
    member=session.get(Membership,(uid,org_id))
    if not member: raise HTTPException(404,"Member not found")
    if member.role=="owner": raise HTTPException(409,"Owner protected")
    session.delete(member)
    audit(session,record.user_id,org_id,"member_removed")
    session.commit()

@router.get("/organizations/{org_id}/audit")
def audit_list(org_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,{"owner"})
    return [{"actor_id":r.actor_id,"action":r.action,"created":r.created} for r in session.scalars(select(AuditEvent).where(AuditEvent.organization_id==org_id).order_by(AuditEvent.id.desc()).limit(100))]
