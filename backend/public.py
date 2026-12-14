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
    parts = []
    for raw in json.loads(snapshot.blocks):
        block = Block.model_validate(raw)
        text = escape(block.text)
        if block.type == "cta":
            parts.append(f'<p><a rel="noopener noreferrer" href="{escape(block.url, quote=True)}">{text}</a></p>')
        else:
            tag = {"hero":"h1","heading":"h2","text":"p"}[block.type]
            parts.append(f"<{tag}>{text}</{tag}>")
    return HTMLResponse('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(snapshot.title)+'</title><main>'+''.join(parts)+'</main></html>', headers={"Content-Security-Policy":"default-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'", "X-Content-Type-Options":"nosniff","Cache-Control":"no-store","Referrer-Policy":"no-referrer"})
