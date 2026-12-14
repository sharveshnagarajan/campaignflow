import test_auth
from backend.models import Membership
from sqlalchemy.orm import Session

class PublicationTests(test_auth.AuthTests):
    def test_publish_permissions_and_snapshot(self):
        a = self.account("a@example.test")
        b = self.account("b@example.test")
        org = self.client.post("/api/v1/organizations",headers=a,json={"name":"Alpha","slug":"alpha"}).json()["id"]
        base = f"/api/v1/organizations/{org}"
        brand = self.client.post(base+"/brands",headers=a,json={"name":"North"}).json()["id"]
        c = base+"/campaigns/"+str(self.client.post(base+"/campaigns",headers=a,json={"brand_id":brand,"slug":"summer","title":"Summer"}).json()["id"])
        public = "/p/alpha/summer"
        data = {"version":0,"blocks":[{"type":"hero","text":"<script>alert(1)</script>"},{"type":"text","text":"Description"},{"type":"cta","text":"Explore","url":"https://example.test"}]}
        self.assertEqual(self.client.put(c+"/content",headers=a,json=data).status_code,200)
        def transition(headers,status):
            return self.client.post(c+"/transition",headers=headers,json={"status":status}).status_code
        self.assertEqual(self.client.get(public).status_code,404)
        self.assertEqual(transition(a,"in_review"),200)
        self.assertEqual(transition(b,"approved"),403)
        with Session(self.engine) as session:
            session.add(Membership(user_id=2,organization_id=org,role="reviewer"))
            session.commit()
        self.assertEqual(transition(b,"approved"),200)
        self.assertEqual(self.client.get(public).status_code,404)
        self.assertEqual(transition(b,"published"),403)
        self.assertEqual(transition(a,"published"),200)
        events = self.client.get(base + "/audit", headers=a).json()
        approvals = [event for event in events if event["action"].endswith("_approved")]
        self.assertEqual([event["actor_id"] for event in approvals], [2])
        response=self.client.get(public)
        self.assertEqual(response.status_code,200)
        self.assertIn("&lt;script&gt;",response.text)
        self.assertNotIn("<script>",response.text)
        self.assertIn("default-src 'none'",response.headers["content-security-policy"])
        data["version"]=1
        self.assertEqual(self.client.put(c+"/content",headers=a,json=data).status_code,409)
        self.assertEqual(transition(a,"draft"),200)
        self.assertEqual(self.client.get(public).status_code,404)
