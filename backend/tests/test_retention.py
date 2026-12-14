import time
import test_auth
from backend.models import Lead

class RetentionTests(test_auth.AuthTests):
    def test_retention_scope(self):
        a=self.account("owner@example.test")
        b=self.account("other@example.test")
        org=self.client.post("/api/v1/organizations",headers=a,json={"name":"Alpha","slug":"alpha"}).json()["id"]
        base=f"/api/v1/organizations/{org}"
        brand=self.client.post(base+"/brands",headers=a,json={"name":"North"}).json()["id"]
        campaign=self.client.post(base+"/campaigns",headers=a,json={"brand_id":brand,"slug":"summer","title":"Summer"}).json()["id"]
        path=base+"/leads/retention/purge"
        self.assertEqual(self.client.delete(path,headers=b).status_code,403)
        self.assertEqual(self.client.delete(path+"?days=29",headers=a).status_code,422)
        self.assertEqual(self.client.delete(path+"?days=3651",headers=a).status_code,422)
        self.assertEqual(self.client.delete(path+"?days=30",headers=a).json(),{"deleted":0})

    def test_scheduler(self):
        from unittest.mock import patch
        from sqlalchemy import select
        from sqlalchemy.orm import Session
        from backend.models import AuditEvent, Organization, Brand, Campaign
        from backend.retention import run

        now = 1800000000
        cutoff = now - 30 * 86400
        with Session(self.engine) as db, db.begin(), patch("backend.retention.time.time", return_value=now):
            for uid in (1, 2):
                db.add(Organization(id=uid, name="Org", slug=str(uid)))
                db.flush()
                db.add(Brand(id=uid, organization_id=uid, name="Brand"))
                db.flush()
                db.add(Campaign(id=uid, organization_id=uid, brand_id=uid, slug="sale", title="Sale"))
                db.flush()
                for created in (cutoff - 1, cutoff):
                    db.add(Lead(campaign_id=uid, created=created, name="Test",
                                email="name@example.test", message="Test"))
            db.flush()
            for org, days in ((1, 29), (1, 3651), (3, 30)):
                with self.assertRaises(ValueError):
                    run(db, org, days, True)
            with self.assertRaises(ValueError):
                run(db, 1, 30, True, "2")
            self.assertEqual(run(db, 1, 30, expected_slug="1"), 1)
            self.assertEqual(run(db, 1, 30, True), 1)
            self.assertEqual(run(db, 1, 30, True), 0)
            self.assertEqual(run(db, 2, 30), 1)
            self.assertEqual(db.scalars(select(Lead.created).where(Lead.campaign_id == 1)).all(), [cutoff])
            self.assertEqual(db.scalars(select(AuditEvent.organization_id)).all(), [1])
