import io
import json
from PIL import Image, ImageOps
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select, update, func
from sqlalchemy.orm import Session as DBSession
from backend.auth import db, current_session, require_role
from backend.catalog import READ, EDIT, MANAGE, save, scoped
from backend.models import Asset, Organization, Campaign, ContentRevision, Publication, Session, Brand, BrandLogo

router = APIRouter()
prefix = "/api/v1/organizations/{org_id}/assets"

def lock_org(session, org_id):
    session.execute(update(Organization).where(Organization.id==org_id).values(name=Organization.name))

def asset(session, org_id, asset_id):
    row=session.scalar(select(Asset).where(Asset.id==asset_id,Asset.organization_id==org_id))
    if row is None: raise HTTPException(404,"Asset not found")
    return row

def image_response(row):
    return Response(row.content,media_type="image/webp",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})

@router.post(prefix,status_code=201)
async def upload(org_id:int,request:Request,name:str="Image",record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,EDIT)
    body=bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body)>5_000_000: raise HTTPException(413,"Image too large")
    try:
        with Image.open(io.BytesIO(body)) as im:
            if im.format not in {"JPEG","PNG","WEBP"} or im.width*im.height>16_000_000 or getattr(im,"n_frames",1)!=1:
                raise ValueError()
            im.load()
            clean=ImageOps.exif_transpose(im).convert("RGBA")
            clean.thumbnail((1600,1600))
            out=io.BytesIO()
            clean.save(out,format="WEBP",quality=82)
            content=out.getvalue()
    except (OSError,ValueError,Image.DecompressionBombError):
        raise HTTPException(422,"Invalid or unsupported image")
    lock_org(session,org_id)
    count,total=session.execute(select(func.count(Asset.id),func.coalesce(func.sum(func.length(Asset.content)),0)).where(Asset.organization_id==org_id)).one()
    if count>=100 or total+len(content)>50_000_000: raise HTTPException(409,"Media quota exceeded")
    row=Asset(organization_id=org_id,name=name.strip()[:120] or "Image",content=content)
    session.add(row);save(session)
    return {"id":row.id,"name":row.name}

@router.get(prefix)
def listing(org_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,READ)
    return [{"id":r.id,"name":r.name} for r in session.execute(select(Asset.id, Asset.name).where(Asset.organization_id==org_id).order_by(Asset.id))]

@router.get(prefix+"/{asset_id}")
def private_image(org_id:int,asset_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,READ)
    return image_response(asset(session,org_id,asset_id))

@router.delete(prefix+"/{asset_id}",status_code=204)
def delete(org_id:int,asset_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,MANAGE)
    lock_org(session,org_id)
    row=asset(session,org_id,asset_id)
    for blocks in session.scalars(select(ContentRevision.blocks).join(Campaign).where(Campaign.organization_id==org_id)):
        if any(b.get("asset_id")==asset_id for b in json.loads(blocks)): raise HTTPException(409,"Asset is referenced by a revision")
    if session.scalar(select(BrandLogo).where(BrandLogo.asset_id==asset_id).limit(1)): raise HTTPException(409,"Asset is a brand logo")
    session.delete(row);save(session)

@router.get("/p/{organization}/{slug}/assets/{asset_id}")
def public_image(organization:str,slug:str,asset_id:int,session:DBSession=Depends(db)):
    result=session.execute(select(Publication,Campaign.organization_id).join(Campaign).join(Organization).where(Organization.slug==organization,Campaign.slug==slug,Campaign.status=="published")).first()
    if not result or not any(b.get("asset_id")==asset_id for b in json.loads(result[0].blocks)):
        raise HTTPException(404,"Asset not found")
    return image_response(asset(session,result[1],asset_id))

from pydantic import BaseModel, Field

class LogoInput(BaseModel):
    asset_id: int | None = Field(default=None,gt=0)

@router.put("/api/v1/organizations/{org_id}/brands/{brand_id}/logo")
def logo(org_id:int,brand_id:int,payload:LogoInput,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    require_role(session,record.user_id,org_id,MANAGE)
    lock_org(session,org_id)
    scoped(session,Brand,org_id,brand_id)
    row=session.get(BrandLogo,brand_id)
    if payload.asset_id:
        asset(session,org_id,payload.asset_id)
        if row: row.asset_id=payload.asset_id
        else: session.add(BrandLogo(brand_id=brand_id,asset_id=payload.asset_id))
    elif row: session.delete(row)
    save(session)
    return {"asset_id":payload.asset_id}
