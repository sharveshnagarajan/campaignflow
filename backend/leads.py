import csv
import io
import time
from urllib.parse import parse_qs
from typing import Literal
from backend.limits import guard
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select, func
from sqlalchemy.orm import Session as DBSession
from backend.auth import db, current_session, require_role
from backend.catalog import MANAGE, lock_campaign, save
from backend.models import Campaign, Organization, Publication, Lead, Session
import json

router = APIRouter()
class Enquiry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1,max_length=120)
    email: str = Field(max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    message: str = Field(min_length=1,max_length=2000)
    website: str = Field(default="",max_length=200)
    consent: Literal["yes"]

@router.post("/p/{organization}/{slug}/enquiry",response_class=HTMLResponse)
async def submit(organization: str, slug: str, request: Request, session: DBSession=Depends(db)):
    if request.headers.get("content-type","").split(";")[0] != "application/x-www-form-urlencoded":
        raise HTTPException(415,"Unsupported form")
    body=bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body)>16000:
            raise HTTPException(413,"Form too large")
    try:
        fields=parse_qs(body.decode("utf-8"),keep_blank_values=True,max_num_fields=6)
        if any(len(v)!=1 for v in fields.values()):
            raise ValueError()
        data=Enquiry.model_validate({k:v[0] for k,v in fields.items()})
    except (ValueError,ValidationError):
        raise HTTPException(422,"Invalid enquiry")
    guard(request, session, organization + "/" + slug, "enquiry")
    item=session.scalar(select(Campaign).join(Organization).where(Organization.slug==organization,Campaign.slug==slug))
    if item is None:
        raise HTTPException(404,"Page not found")
    item=lock_campaign(session,item.organization_id,item.id)
    snapshot=session.get(Publication,item.id)
    if item.status!="published" or snapshot is None or not any(b["type"]=="enquiry" for b in json.loads(snapshot.blocks)):
        raise HTTPException(404,"Page not found")
    if not data.website:
        count=session.scalar(select(func.count()).select_from(Lead).where(Lead.campaign_id==item.id,Lead.created>=int(time.time())-60))
        if count>=10:
            raise HTTPException(429,"Please try again later")
        from backend.models import Consent
        lead = Lead(campaign_id=item.id, name=data.name, email=data.email, message=data.message,
                    status="new", created=int(time.time()))
        session.add(lead)
        session.flush()
        session.add(Consent(lead_id=lead.id, accepted=lead.created, policy="enquiry-v1",
                            purpose="Respond to this enquiry"))
        from backend.analytics import increment
        increment(session,item,"enquiries")
        from backend.notices import notify
        notify(session, "new_enquiry", org=item.organization_id)
        save(session)
    return HTMLResponse("<!doctype html><html lang=en><title>Enquiry received</title><h1>Thank you for your enquiry.</h1></html>",headers={"Cache-Control":"no-store","Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'"})

def query(org_id):
    return select(Lead).join(Campaign).where(Campaign.organization_id==org_id)

def data(row):
    return {k:getattr(row,k) for k in ("id","campaign_id","name","email","message","status","created")}

@router.get("/api/v1/organizations/{org_id}/leads")
def list_leads(org_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,MANAGE)
    return [data(r) for r in session.scalars(query(org_id).order_by(Lead.id.desc()).limit(100))]

class LeadStatus(BaseModel):
    status: Literal["new","contacted","qualified","closed"]

@router.put("/api/v1/organizations/{org_id}/leads/{lead_id}")
def change(org_id:int,lead_id:int,payload:LeadStatus,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,MANAGE)
    row=session.scalar(query(org_id).where(Lead.id==lead_id))
    if row is None: raise HTTPException(404,"Lead not found")
    from backend.auth import audit
    audit(session,record.user_id,org_id,"lead_status_changed")
    row.status=payload.status
    save(session)
    return data(row)

@router.delete("/api/v1/organizations/{org_id}/leads/{lead_id}",status_code=204)
def remove(org_id:int,lead_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,MANAGE)
    row=session.scalar(query(org_id).where(Lead.id==lead_id))
    if row is None: raise HTTPException(404,"Lead not found")
    from backend.auth import audit
    audit(session,record.user_id,org_id,"lead_deleted")
    session.delete(row)
    save(session)

def safe(value):
    value=str(value)
    return "'"+value if value.lstrip().startswith(("=","+","-","@")) or value.startswith(("\t","\r","\n")) else value

@router.get("/api/v1/organizations/{org_id}/leads.csv")
def export(org_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,MANAGE)
    stream=io.StringIO()
    writer=csv.writer(stream)
    writer.writerow(["id","campaign_id","name","email","message","status","created"])
    for row in session.scalars(query(org_id).order_by(Lead.id).limit(10000)):
        writer.writerow([safe(v) for v in data(row).values()])
    return Response(stream.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=leads.csv","Cache-Control":"no-store"})

@router.delete("/api/v1/organizations/{org_id}/leads/retention/purge")
def purge(org_id:int,days:int=365,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    from backend.auth import audit
    require_role(session,record.user_id,org_id,{"owner"})
    if not 30<=days<=3650: raise HTTPException(422,"Retention must be 30 to 3650 days")
    rows=list(session.scalars(query(org_id).where(Lead.created<int(time.time())-days*86400)))
    for row in rows: session.delete(row)
    audit(session,record.user_id,org_id,"lead_retention_purge")
    save(session)
    return {"deleted":len(rows)}
