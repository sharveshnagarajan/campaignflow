from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from backend.auth import db, current_session, require_role
from backend.catalog import MANAGE, lock_campaign
from backend.models import Campaign, CampaignMetric, Session

router=APIRouter()

def increment(session, campaign, field):
    lock_campaign(session,campaign.organization_id,campaign.id)
    row=session.get(CampaignMetric,campaign.id)
    if row is None:
        row=CampaignMetric(campaign_id=campaign.id,views=0,enquiries=0)
        session.add(row)
    setattr(row,field,getattr(row,field)+1)

@router.get("/api/v1/organizations/{org_id}/analytics")
def analytics(org_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,MANAGE)
    rows=session.execute(select(Campaign,CampaignMetric).outerjoin(CampaignMetric).where(Campaign.organization_id==org_id).order_by(Campaign.id).limit(100))
    return [{"id":c.id,"title":c.title,"views":m.views if m else 0,"enquiries":m.enquiries if m else 0} for c,m in rows]
