"""Render only published snapshots, never drafts."""
import json
import time
from html import escape
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.auth import db
from backend.models import Campaign, Publication, Organization
from backend.content import Block

router = APIRouter()

def locked_publication(session, organization, slug):
    """Resolve IDs only, then read lifecycle state and content under the write lock."""
    from backend.catalog import lock_campaign
    ids = session.execute(select(Campaign.organization_id, Campaign.id).join(Organization).where(
        Organization.slug == organization, Campaign.slug == slug, Campaign.status == "published"
    )).one_or_none()
    if ids is None:
        raise HTTPException(404, "Page not found")
    campaign = lock_campaign(session, *ids)
    snapshot = session.get(Publication, campaign.id)
    if campaign.status != "published" or campaign.slug != slug or snapshot is None:
        raise HTTPException(404, "Page not found")
    return campaign, snapshot


@router.get("/p/{organization}/{slug}", response_class=HTMLResponse)
def page(organization: str, slug: str, session: Session = Depends(db)):
    from backend.analytics import increment
    campaign, snapshot = locked_publication(session, organization, slug)
    title, blocks = snapshot.title, snapshot.blocks
    increment(session, campaign, "views")
    session.commit()
    parts = []
    for raw in json.loads(blocks):
        block = Block.model_validate(raw)
        text = escape(block.text)
        if block.type == "cta":
            parts.append(f'<p><a rel="noopener noreferrer" href="{escape(block.url, quote=True)}">{text}</a></p>')
        elif block.type == "image":
            parts.append(f'<img src="/p/{escape(organization,quote=True)}/{escape(slug,quote=True)}/assets/{block.asset_id}" alt="{text}" loading="lazy">')
        elif block.type == "enquiry":
            parts.append(f'<section><h2>{text}</h2><form method="post" action="/p/{escape(organization,quote=True)}/{escape(slug,quote=True)}/enquiry"><label>Name<input name="name" required maxlength="120"></label><label>Email<input name="email" type="email" required maxlength="254"></label><label>Message<textarea name="message" required maxlength="2000"></textarea></label><div hidden><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div><label><input type="checkbox" name="consent" value="yes" required> I agree to share these details with the campaign organization to respond to my enquiry.</label><button>Send enquiry</button></form></section>')
        else:
            tag = {"hero":"h1","heading":"h2","text":"p"}[block.type]
            parts.append(f"<{tag}>{text}</{tag}>")
    parts.append('<form method="post" action="'
                 f'/p/{escape(organization, quote=True)}/{escape(slug, quote=True)}/report">'
                 '<button>Report this campaign to the workspace owner</button></form>')
    return HTMLResponse('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/workspace/public.css"><title>'+escape(title)+'</title><main>'+''.join(parts)+'</main></html>', headers={"Content-Security-Policy":"default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; style-src 'self'; img-src 'self'", "X-Content-Type-Options":"nosniff","Cache-Control":"no-store","Referrer-Policy":"no-referrer"})


@router.post("/p/{organization}/{slug}/report", response_class=HTMLResponse)
def report(organization: str, slug: str, session: Session = Depends(db)):
    """Record at most one owner-visible flag per campaign per day, without visitor data."""
    from backend.auth import audit
    from backend.models import AuditEvent
    campaign, _ = locked_publication(session, organization, slug)
    cid, org_id = campaign.id, campaign.organization_id
    action = f"campaign_reported_{cid}"
    recent = session.scalar(select(AuditEvent.id).where(
        AuditEvent.organization_id == org_id, AuditEvent.action == action,
        AuditEvent.created > int(time.time()) - 86400).limit(1))
    if recent is None:
        audit(session, None, org_id, action)
        session.commit()
    return HTMLResponse('<!doctype html><html lang="en"><title>Report received</title>'
                        '<main><h1>Report received</h1><p>The workspace owner can review '
                        'this flag in the audit log.</p></main></html>')
