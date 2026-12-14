"""Render only published snapshots, never drafts."""
import json
from html import escape
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.auth import db
from backend.models import Campaign, Publication, Organization
from backend.content import Block

router = APIRouter()

@router.get("/p/{organization}/{slug}", response_class=HTMLResponse)
def page(organization: str, slug: str, session: Session = Depends(db)):
    snapshot = session.scalar(select(Publication).join(Campaign, Campaign.id == Publication.campaign_id).join(Organization, Organization.id == Campaign.organization_id).where(Organization.slug == organization, Campaign.slug == slug, Campaign.status == "published"))
    if snapshot is None:
        raise HTTPException(404, "Page not found")
    from backend.analytics import increment
    from backend.catalog import lock_campaign
    campaign = session.get(Campaign, snapshot.campaign_id)
    campaign = lock_campaign(session, campaign.organization_id, campaign.id)
    if campaign.status != "published": raise HTTPException(404, "Page not found")
    increment(session, campaign, "views")
    session.commit()
    parts = []
    for raw in json.loads(snapshot.blocks):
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
    return HTMLResponse('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/workspace/public.css"><title>'+escape(snapshot.title)+'</title><main>'+''.join(parts)+'</main></html>', headers={"Content-Security-Policy":"default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; style-src 'self'; img-src 'self'", "X-Content-Type-Options":"nosniff","Cache-Control":"no-store","Referrer-Policy":"no-referrer"})
