"""Local test identity transport; never expose the outbox over HTTP."""
import os
import secrets
import time
from collections import deque
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session as DBSession
from backend.auth import db, digest, hasher, throttle, audit
from backend.models import IdentityToken, User, Session

router = APIRouter(prefix="/api/v1/auth")
outbox = deque(maxlen=100)

def issue(session, user, purpose):
    if os.environ.get("CF_TEST_MAIL") != "1":
        return
    session.execute(update(User).where(User.id==user.id).values(verified=User.verified))
    if purpose == "verify" and session.scalar(select(User.verified).where(User.id == user.id)):
        return None
    session.execute(delete(IdentityToken).where(IdentityToken.user_id==user.id,IdentityToken.purpose==purpose))
    token=secrets.token_urlsafe(32)
    session.add(IdentityToken(token_hash=digest(token),user_id=user.id,purpose=purpose,expires=int(time.time())+900))
    return user.email, purpose, token


def deliver(message):
    # Call only after the account and code transaction commits.
    if message is not None:
        outbox.append(message)


def limit_confirmation(request):
    peer = request.client.host if request.client else "unknown"
    throttle(peer, "confirm:" + peer)


class EmailInput(BaseModel):
    email: str = Field(max_length=254)

class TokenInput(BaseModel):
    token: str = Field(min_length=32,max_length=128)

class ResetInput(TokenInput):
    password: str = Field(min_length=12,max_length=128)

@router.post("/verification/request")
@router.post("/recovery/request")
def request_token(data:EmailInput,request:Request,session:DBSession=Depends(db)):
    email=data.email.strip().lower()
    throttle(request.client.host if request.client else "unknown",email)
    user=session.scalar(select(User).where(User.email==email))
    purpose="verify" if "/verification/" in request.url.path else "reset"
    if user and (purpose=="reset" or not user.verified):
        message = issue(session, user, purpose)
        session.commit()
        deliver(message)
    return {"accepted":True}

def consume(session,token,purpose):
    key=digest(token)
    row=session.get(IdentityToken,key)
    if not row or row.purpose!=purpose or row.expires<=int(time.time()):
        raise HTTPException(400,"Invalid or expired token")
    uid=row.user_id
    session.execute(update(User).where(User.id==uid).values(verified=User.verified))
    result=session.execute(delete(IdentityToken).where(IdentityToken.token_hash==key,IdentityToken.purpose==purpose,IdentityToken.expires>int(time.time())))
    if result.rowcount!=1: raise HTTPException(400,"Invalid or expired token")
    return session.get(User,uid)

@router.post("/verification/confirm")
def verify(data:TokenInput,request:Request,session:DBSession=Depends(db)):
    limit_confirmation(request)
    user=consume(session,data.token,"verify")
    user.verified=True
    audit(session,user.id,None,"email_verified")
    session.commit()
    return {"verified":True}

@router.post("/recovery/confirm")
def reset(data:ResetInput,request:Request,session:DBSession=Depends(db)):
    limit_confirmation(request)
    user=consume(session,data.token,"reset")
    user.password_hash=hasher.hash(data.password)
    session.execute(delete(Session).where(Session.user_id==user.id))
    # consume already removed the reset code. Verification has its own lifetime.
    audit(session,user.id,None,"password_reset")
    session.commit()
    return {"reset":True}
