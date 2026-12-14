"""Structured draft revisions; no executable HTML."""
import json
from typing import Literal
from urllib.parse import urlsplit
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from backend.auth import current_session, db, require_role
from backend.catalog import READ, EDIT, scoped, save, lock_campaign
from backend.models import Campaign, ContentRevision, Session

router = APIRouter(prefix="/api/v1/organizations/{org_id}/campaigns/{item_id}/content")

class Block(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["hero", "heading", "text", "cta", "enquiry", "image"]
    text: str = Field(min_length=1, max_length=2000)
    asset_id: int | None = Field(default=None, gt=0)
    url: str = Field(default="", max_length=2048)

    @model_validator(mode="after")
    def validate_url(self):
        if self.type == "image":
            if not self.asset_id or not self.text.strip():
                raise ValueError("Image requires asset and alternative text")
        elif self.asset_id is not None:
            raise ValueError("Asset only allowed for image")
        if self.type == "cta":
            try:
                u = urlsplit(self.url)
                valid = u.scheme == "https" and u.hostname and not u.username and not u.password and not any(c.isspace() or ord(c)<32 for c in self.url)
            except ValueError:
                valid = False
            if not valid:
                raise ValueError("CTA requires a valid HTTPS URL")
        elif self.url:
            raise ValueError("URL is only allowed for CTA")
        return self

class DraftContent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=0)
    blocks: list[Block] = Field(max_length=40)

def latest(session, item_id):
    return session.scalar(select(ContentRevision).where(ContentRevision.campaign_id == item_id).order_by(ContentRevision.version.desc()).limit(1))

def output(row):
    return {"version": row.version, "blocks": json.loads(row.blocks)} if row else {"version": 0, "blocks": []}

@router.get("")
def read_content(org_id: int, item_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, READ)
    scoped(session, Campaign, org_id, item_id)
    return output(latest(session, item_id))

@router.put("")
def write_content(org_id: int, item_id: int, data: DraftContent, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, EDIT)
    from backend.media import lock_org, asset
    lock_org(session, org_id)
    for block in data.blocks:
        if block.asset_id: asset(session, org_id, block.asset_id)
    item = lock_campaign(session, org_id, item_id)
    if item.status != "draft":
        raise HTTPException(409, "Only drafts can be edited")
    previous = latest(session, item_id)
    if data.version != (previous.version if previous else 0):
        raise HTTPException(409, "Draft changed; reload before saving")
    row = ContentRevision(campaign_id=item_id, version=data.version+1, blocks=json.dumps([b.model_dump() for b in data.blocks]))
    session.add(row)
    save(session)
    return output(row)

@router.get("/quality")
def quality_report(org_id: int, item_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    from backend.quality import validate_blocks
    require_role(session, record.user_id, org_id, READ)
    scoped(session, Campaign, org_id, item_id)
    data = output(latest(session, item_id))
    findings = validate_blocks(data["blocks"])
    return {"version": data["version"], "valid": not any(f["severity"] == "critical" for f in findings), "findings": findings}

@router.get("/history")
def history(org_id: int, item_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, READ)
    scoped(session, Campaign, org_id, item_id)
    return [r.version for r in session.scalars(select(ContentRevision).where(ContentRevision.campaign_id == item_id).order_by(ContentRevision.version.desc()).limit(100))]

class RestoreInput(BaseModel):
    version: int = Field(ge=0)
    source: int = Field(gt=0)

@router.post("/restore")
def restore(org_id: int, item_id: int, data: RestoreInput, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, EDIT)
    scoped(session, Campaign, org_id, item_id)
    row = session.get(ContentRevision, (item_id, data.source))
    if row is None:
        raise HTTPException(404, "Revision not found")
    return write_content(org_id, item_id, DraftContent(version=data.version, blocks=json.loads(row.blocks)), record, session)
