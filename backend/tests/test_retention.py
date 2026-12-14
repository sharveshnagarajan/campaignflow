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
