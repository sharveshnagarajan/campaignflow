"""Local-development authentication. Public registration is not release-ready."""
import hashlib
import secrets
import time
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from backend.db import make_engine
from backend.models import User, Session, Membership, Organization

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

def current_session(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                    session: DBSession = Depends(db)):
    record = session.get(Session, digest(credentials.credentials)) if credentials else None
    if not record or record.expires <= int(time.time()):
        raise HTTPException(401, "Authentication required")
    return record

def require_role(session, user_id, org_id, roles):
    membership = session.get(Membership, (user_id, org_id))
    if not membership or membership.role not in roles:
        raise HTTPException(403, "Access denied")
    return membership

@router.post("/auth/register", status_code=201)
def register(data: Credentials, session: DBSession = Depends(db)):
    session.add(User(email=data.email.strip().lower(), password_hash=hasher.hash(data.password)))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Registration unavailable")
    return {"registered": True}

@router.post("/auth/login")
def login(data: Credentials, session: DBSession = Depends(db)):
    user = session.scalar(select(User).where(User.email == data.email.strip().lower()))
    try:
        valid = hasher.verify(user.password_hash if user else dummy_hash, data.password)
    except VerificationError:
        valid = False
    if not user or not valid:
        raise HTTPException(401, "Invalid credentials")
    token = secrets.token_urlsafe(32)
    session.add(Session(token_hash=digest(token), user_id=user.id, expires=int(time.time()) + 3600))
    session.commit()
    return {"access_token": token, "token_type": "bearer", "expires_in": 3600}

@router.post("/auth/logout")
def logout(record: Session = Depends(current_session), session: DBSession = Depends(db)):
    session.delete(record)
    session.commit()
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
