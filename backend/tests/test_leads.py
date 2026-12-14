import test_auth
from backend.leads import safe

class LeadTests(test_auth.AuthTests):
    def test_lead_workflow(self):
        a=self.account("a@example.test")
        b=self.account("b@example.test")
        org=self.client.post("/api/v1/organizations",headers=a,json={"name":"Alpha","slug":"alpha"}).json()["id"]
        base=f"/api/v1/organizations/{org}"
        brand=self.client.post(base+"/brands",headers=a,json={"name":"North"}).json()["id"]
        c=base+"/campaigns/"+str(self.client.post(base+"/campaigns",headers=a,json={"brand_id":brand,"slug":"summer","title":"Summer"}).json()["id"])
        report = "/p/alpha/summer/report"
        public="/p/alpha/summer/enquiry"
        form={"name":"=1+1","email":"test@example.test","message":"Interested","consent":"yes"}
        self.assertEqual(self.client.post(report).status_code,404)
        self.assertEqual(self.client.post(public,data=form).status_code,404)
        blocks=[{"type":"hero","text":"Hello"},{"type":"text","text":"Description"},{"type":"cta","text":"Explore","url":"https://example.test"},{"type":"enquiry","text":"Contact"}]
        self.assertEqual(self.client.put(c+"/content",headers=a,json={"version":0,"blocks":blocks}).status_code,200)
        for status in ("in_review","approved","published"):
            self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":status}).status_code,200)
        for _ in range(2):
            self.assertEqual(self.client.post(report).status_code, 200)
        events = self.client.get(base + "/audit", headers=a).json()
        self.assertEqual(sum(e["action"].startswith("campaign_reported_") for e in events), 1)
        self.assertEqual(self.client.get(base + "/audit", headers=b).status_code, 403)
        self.assertIn('name="consent"',self.client.get("/p/alpha/summer").text)
        self.assertEqual(self.client.post(public,data=dict(form,consent="no")).status_code,422)
        self.assertEqual(self.client.post(public,data=dict(form,website="spam")).status_code,200)
        self.assertEqual(self.client.get(base+"/leads",headers=a).json(),[])
        for _ in range(10):
            self.assertEqual(self.client.post(public,data=form).status_code,200)
        self.assertEqual(self.client.post(public,data=form).status_code,429)
        self.assertEqual(self.client.get(base+"/leads",headers=b).status_code,403)
        self.assertEqual(self.client.get(base+"/leads.csv",headers=b).status_code,403)
        row=self.client.get(base+"/leads",headers=a).json()[0]
        path=base+"/leads/"+str(row["id"])
        self.assertEqual(self.client.put(path,headers=a,json={"status":"qualified"}).json()["status"],"qualified")
        self.assertIn("'=1+1",self.client.get(base+"/leads.csv",headers=a).text)
        self.assertEqual(self.client.delete(path,headers=a).status_code,204)
        self.assertEqual(self.client.get(base+"/analytics",headers=b).status_code,403)
        metric=self.client.get(base+"/analytics",headers=a).json()[0]
        self.assertEqual((metric["views"],metric["enquiries"]),(1,10))
        self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":"draft"}).status_code,200)
        self.assertEqual(self.client.post(report).status_code,404)
        self.assertEqual(self.client.post(public,data=form).status_code,404)
        self.assertEqual(safe("  @SUM(1)"),"'  @SUM(1)")
