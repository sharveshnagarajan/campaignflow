"""Run once per scheduled organization. Preview by default."""
import argparse
import os
import time
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from backend.db import make_engine
from backend.models import AuditEvent, Campaign, Lead, Organization


def run(session, org_id, days, apply=False, expected_slug=None):
    if not 30 <= days <= 3650 or not session.get(Organization, org_id):
        raise ValueError("Invalid retention period or organization")
    if expected_slug is not None and session.get(Organization, org_id).slug != expected_slug:
        raise ValueError("Organization slug mismatch")
    campaigns = select(Campaign.id).where(Campaign.organization_id == org_id)
    filters = (Lead.campaign_id.in_(campaigns), Lead.created < int(time.time()) - days * 86400)
    if not apply:
        return session.scalar(select(func.count(Lead.id)).where(*filters))
    count = session.execute(delete(Lead).where(*filters).execution_options(
        synchronize_session=False)).rowcount
    if count:
        session.add(AuditEvent(organization_id=org_id, action="scheduled_lead_retention",
                               created=int(time.time())))
    return count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--organization", required=True, type=int)
    parser.add_argument("--expected-slug", help="Refuse a mismatched organization")
    parser.add_argument("--days", required=True, type=int)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not os.getenv("DATABASE_URL"):
        parser.error("Set DATABASE_URL explicitly")
    with Session(make_engine()) as session, session.begin():
        count = run(session, args.organization, args.days, args.apply, args.expected_slug)
    print("Deleted" if args.apply else "Would delete", count, "leads")
