"""Organization-scoped catalog operations."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as DBSession
from backend.auth import current_session, db, require_role
from backend.models import Brand, Campaign, Session, BrandLogo

router = APIRouter(prefix="/api/v1/organizations/{org_id}")
READ = {"owner", "admin", "author", "viewer", "reviewer"}
MANAGE = {"owner", "admin"}
EDIT = MANAGE | {"author"}
REVIEW = MANAGE | {"reviewer"}

class BrandInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)

class CampaignInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    brand_id: int = Field(gt=0)
    slug: str = Field(max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    title: str = Field(min_length=1, max_length=200)

class Transition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str

def scoped(session, model, org_id, item_id):
    item = session.scalar(select(model).where(model.organization_id == org_id, model.id == item_id))
    if item is None:
        raise HTTPException(404, "Resource not found")
    return item

def lock_campaign(session, org_id, item_id):
    # Acquire a database write lock before reading lifecycle state.
    result = session.execute(update(Campaign).where(Campaign.organization_id == org_id, Campaign.id == item_id).values(status=Campaign.status))
    if result.rowcount != 1:
        raise HTTPException(404, "Resource not found")
    return session.get(Campaign, item_id, populate_existing=True)

def save(session):
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Resource conflict")

def brand_data(item, session):
    logo = session.get(BrandLogo, item.id)
    return {"id": item.id, "name": item.name, "logo_id": logo.asset_id if logo else None}

def campaign_data(item):
    return {"id": item.id, "brand_id": item.brand_id, "slug": item.slug, "title": item.title, "status": item.status}

@router.get("/brands")
def list_brands(org_id: int, offset: int = 0, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, READ)
    rows = session.execute(select(Brand.id, Brand.name, BrandLogo.asset_id)
                           .outerjoin(BrandLogo, BrandLogo.brand_id == Brand.id)
                           .where(Brand.organization_id == org_id)
                           .order_by(Brand.id).offset(max(0, offset)).limit(100))
    return [{"id": brand_id, "name": name, "logo_id": asset} for brand_id, name, asset in rows]

@router.post("/brands", status_code=201)
def create_brand(org_id: int, data: BrandInput, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, MANAGE)
    item = Brand(organization_id=org_id, name=data.name)
    session.add(item)
    save(session)
    return brand_data(item, session)

@router.get("/brands/{item_id}")
def get_brand(org_id: int, item_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, READ)
    return brand_data(scoped(session, Brand, org_id, item_id), session)

@router.put("/brands/{item_id}")
def update_brand(org_id: int, item_id: int, data: BrandInput, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, MANAGE)
    item = scoped(session, Brand, org_id, item_id)
    item.name = data.name
    save(session)
    return brand_data(item, session)

@router.delete("/brands/{item_id}", status_code=204)
def delete_brand(org_id: int, item_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, MANAGE)
    session.delete(scoped(session, Brand, org_id, item_id))
    save(session)

@router.get("/campaigns")
def list_campaigns(org_id: int, offset: int = 0, limit: int = 100, query: str = "", status: str = "",
                   sort: str = "id", record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, READ)
    rows = select(Campaign).where(Campaign.organization_id == org_id)
    if query:
        rows = rows.where(Campaign.title.icontains(query[:120], autoescape=True))
    if status:
        rows = rows.where(Campaign.status == status)
    order = {"recent": Campaign.id.desc(), "title": Campaign.title}.get(sort, Campaign.id)
    return [campaign_data(x) for x in session.scalars(rows.order_by(order, Campaign.id)
            .offset(max(0, offset)).limit(min(100, max(1, limit))))]

@router.post("/campaigns", status_code=201)
def create_campaign(org_id: int, data: CampaignInput, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, EDIT)
    scoped(session, Brand, org_id, data.brand_id)
    item = Campaign(organization_id=org_id, **data.model_dump(), status="draft")
    session.add(item)
    save(session)
    return campaign_data(item)

@router.get("/campaigns/{item_id}")
def get_campaign(org_id: int, item_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, READ)
    return campaign_data(scoped(session, Campaign, org_id, item_id))

@router.put("/campaigns/{item_id}")
def update_campaign(org_id: int, item_id: int, data: CampaignInput, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, EDIT)
    item = lock_campaign(session, org_id, item_id)
    if item.status != "draft":
        raise HTTPException(409, "Only drafts can be edited")
    scoped(session, Brand, org_id, data.brand_id)
    for key, value in data.model_dump().items():
        setattr(item, key, value)
    save(session)
    return campaign_data(item)

@router.delete("/campaigns/{item_id}", status_code=204)
def delete_campaign(org_id: int, item_id: int, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    require_role(session, record.user_id, org_id, MANAGE)
    item = lock_campaign(session, org_id, item_id)
    if item.status != "draft":
        raise HTTPException(409, "Only drafts can be deleted")
    session.delete(item)
    save(session)

@router.post("/campaigns/{item_id}/transition")
def transition(org_id: int, item_id: int, data: Transition, record: Session = Depends(current_session), session: DBSession = Depends(db)):
    item = apply_transition(org_id, item_id, data, record.user_id, session)
    save(session)
    return campaign_data(item)


def apply_transition(org_id, item_id, data, uid, session):
    require_role(session, uid, org_id, EDIT | REVIEW)
    item = lock_campaign(session, org_id, item_id)
    allowed = {("draft", "in_review"): EDIT, ("in_review", "draft"): REVIEW,
               ("in_review", "approved"): REVIEW, ("approved", "published"): MANAGE,
               ("approved", "draft"): REVIEW, ("published", "draft"): MANAGE,
               ("in_review", "archived"): MANAGE, ("draft", "archived"): MANAGE}
    roles = allowed.get((item.status, data.status))
    if roles is None:
        raise HTTPException(409, "Transition unavailable")
    require_role(session, uid, org_id, roles)
    if data.status in {"in_review", "approved", "published"}:
        from backend.content import latest, output
        from backend.quality import validate_blocks
        findings = validate_blocks(output(latest(session, item_id))["blocks"])
        if any(f["severity"] == "critical" for f in findings):
            raise HTTPException(409, "Resolve critical content quality findings before review")
    from backend.models import Publication
    if data.status == "approved":
        row = latest(session, item_id)
        session.add(Publication(campaign_id=item_id, version=row.version, title=item.title, blocks=row.blocks))
    elif data.status == "published":
        snapshot = session.get(Publication, item_id)
        if snapshot is None or snapshot.version != latest(session, item_id).version:
            raise HTTPException(409, "Approval snapshot missing or outdated")
    elif data.status == "draft":
        snapshot = session.get(Publication, item_id)
        if snapshot:
            # A new approval of unchanged copy must not revive an older schedule.
            from backend.models import Job
            session.execute(update(Job).where(Job.campaign_id == item_id,
                            Job.state == "queued").values(revision=None))
            session.delete(snapshot)
    item.status = data.status
    from backend.notices import notify
    from backend.auth import audit
    audit(session, uid, org_id, "campaign_" + data.status)
    if data.status in {"approved", "published", "draft"}:
        notify(session, "campaign_" + data.status, org=org_id)
    return item
