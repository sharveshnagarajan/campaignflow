import test_auth
from backend.models import Membership
from sqlalchemy.orm import Session

class CatalogTests(test_auth.AuthTests):
    def test_catalog_permissions_and_lifecycle(self):
        a = self.account("a@example.test")
        b = self.account("b@example.test")
        def org(headers, slug):
            return self.client.post("/api/v1/organizations", headers=headers, json={"name":slug,"slug":slug}).json()["id"]
        x, y = org(a,"alpha"), org(b,"beta")
        p = f"/api/v1/organizations/{x}"
        q = f"/api/v1/organizations/{y}"
        brand = self.client.post(p+"/brands", headers=a, json={"name":"North"}).json()["id"]
        payload = {"brand_id":brand,"slug":"summer","title":"Summer"}
        self.assertEqual(self.client.post(q+"/campaigns", headers=b, json=payload).status_code,404)
        self.assertEqual(self.client.get(p+"/brands", headers=b).status_code,403)
        self.assertEqual(self.client.put(p+f"/brands/{brand}", headers=b,json={"name":"Bad"}).status_code,403)
        self.assertEqual(self.client.get(q+f"/brands/{brand}", headers=b).status_code,404)
        self.assertEqual(self.client.put(p+f"/brands/{brand}", headers=a,json={"name":"New"}).status_code,200)
        result = self.client.post(p+"/campaigns",headers=a,json=payload)
        self.assertEqual(result.status_code,201)
        c = p+"/campaigns/"+str(result.json()["id"])
        self.assertEqual(self.client.post(p+"/campaigns",headers=a,json=payload).status_code,409)
        self.assertEqual(self.client.delete(p+f"/brands/{brand}",headers=a).status_code,409)
        self.assertEqual(self.client.put(c,headers=a,json=dict(payload,title="Updated")).status_code,200)
        self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":"published"}).status_code,409)
        with Session(self.engine) as session:
            session.add(Membership(user_id=2,organization_id=x,role="viewer"))
            session.commit()
        self.assertEqual(self.client.get(c,headers=b).status_code,200)
        self.assertEqual(self.client.delete(c,headers=b).status_code,403)
        self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":"in_review"}).status_code,409)
        self.assertEqual(self.client.put(c+"/content",headers=a,json={"version":0,"blocks":[{"type":"hero","text":"Hello"},{"type":"text","text":"Description"},{"type":"cta","text":"Explore","url":"https://example.test"}]}).status_code,200)
        self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":"in_review"}).status_code,200)
        self.assertEqual(self.client.put(c,headers=a,json=payload).status_code,409)
        self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":"draft"}).status_code,200)
        self.assertEqual(self.client.delete(c,headers=a).status_code,204)
        self.assertEqual(self.client.delete(p+f"/brands/{brand}",headers=a).status_code,204)

    def test_brand_page_query_budget(self):
        from sqlalchemy import event
        from backend.models import Brand
        headers = self.account("brands@example.test")
        org = self.client.post("/api/v1/organizations", headers=headers,
                               json={"name": "Catalog", "slug": "catalog"}).json()["id"]
        with Session(self.engine) as db, db.begin():
            db.add_all(Brand(name=str(i), organization_id=org) for i in range(100))
        queries = []
        event.listen(self.engine, "before_cursor_execute", lambda *args: queries.append(1))
        rows = self.client.get(f"/api/v1/organizations/{org}/brands", headers=headers).json()
        self.assertEqual(len(rows), 100)
        self.assertTrue(all(r["logo_id"] is None for r in rows))
        self.assertLessEqual(len(queries), 4)
