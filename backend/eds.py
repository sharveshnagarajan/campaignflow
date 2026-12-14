"""Export validated published content as EDS-style semantic HTML."""
import json
from html import escape
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session as DBSession
from backend.auth import db, current_session, require_role
from backend.catalog import READ, scoped
from backend.models import Campaign, Publication, Session
from backend.content import Block

router = APIRouter()

def transform(blocks):
    parts = []
    for raw in blocks:
        block = Block.model_validate(raw)
        text = escape(block.text)
        if block.type == "hero":
            parts.append(f'<div class="campaign-banner"><div><div><h1>{text}</h1></div></div></div>')
        elif block.type == "cta":
            parts.append(f'<div class="campaign-action"><div><div><a href="{escape(block.url)}">{text}</a></div></div></div>')
        elif block.type == "image":
            parts.append(f'<div class="campaign-image"><div><div><p>{text}</p><p>Asset {block.asset_id}: upload image to authoring source</p></div></div></div>')
        elif block.type == "enquiry":
            parts.append(f'<div class="campaign-enquiry"><div><div><h2>{text}</h2><p>Connect an approved enquiry endpoint before publishing.</p></div></div></div>')
        else:
            tag = "h2" if block.type == "heading" else "p"
            parts.append(f'<{tag}>{text}</{tag}>')
    return '<main><div>'+''.join(parts)+'</div></main>'

@router.get("/api/v1/organizations/{org_id}/campaigns/{item_id}/eds",response_class=HTMLResponse)
def export(org_id:int,item_id:int,record:Session=Depends(current_session),session:DBSession=Depends(db)):
    snapshot = published(session, record, org_id, item_id)
    return HTMLResponse(transform(json.loads(snapshot.blocks)),headers={"Cache-Control":"no-store","Content-Disposition":"attachment; filename=campaign.plain.html","Content-Security-Policy":"default-src 'none'"})


def published(session, record, org_id, item_id):
    require_role(session,record.user_id,org_id,READ)
    campaign=scoped(session,Campaign,org_id,item_id)
    snapshot=session.get(Publication,item_id)
    if campaign.status!="published" or snapshot is None:
        raise HTTPException(409,"Publish campaign before exporting")
    return snapshot


@router.get("/api/v1/organizations/{org_id}/campaigns/{item_id}/eds/manifest")
def manifest(org_id: int, item_id: int, record: Session = Depends(current_session),
             session: DBSession = Depends(db)):
    snapshot = published(session, record, org_id, item_id)
    blocks = [Block.model_validate(raw) for raw in json.loads(snapshot.blocks)]
    return {"revision": snapshot.version, "title": snapshot.title,
            "assets": [{"position": n, "asset": block.asset_id, "alternative": block.text,
                        "download": f"/api/v1/organizations/{org_id}/assets/{block.asset_id}"}
                       for n, block in enumerate(blocks, 1) if block.type == "image"],
            "needs_enquiry_integration": any(b.type == "enquiry" for b in blocks),
            "order": [b.type for b in blocks]}
