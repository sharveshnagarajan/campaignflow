import test_auth

class ContentTests(test_auth.AuthTests):
    def test_content_permissions_versions_and_validation(self):
        a = self.account("a@example.test")
        b = self.account("b@example.test")
        org = self.client.post("/api/v1/organizations", headers=a, json={"name":"Alpha","slug":"alpha"}).json()["id"]
        base = f"/api/v1/organizations/{org}"
        brand = self.client.post(base+"/brands",headers=a,json={"name":"North"}).json()["id"]
        campaign = self.client.post(base+"/campaigns",headers=a,json={"brand_id":brand,"slug":"summer","title":"Summer"}).json()["id"]
        path = base+f"/campaigns/{campaign}/content"
        data = {"version":0,"blocks":[{"type":"hero","text":"Hello"},{"type":"cta","text":"Visit","url":"https://example.test"}]}
        self.assertEqual(self.client.get(path,headers=b).status_code,403)
        self.assertEqual(self.client.put(path,headers=b,json=data).status_code,403)
        self.assertEqual(self.client.put(path,headers=a,json={"version":0,"blocks":[{"type":"cta","text":"Bad","url":"javascript:alert(1)"}]}).status_code,422)
        self.assertEqual(self.client.put(path,headers=a,json=data).json()["version"],1)
        self.assertEqual(self.client.put(path,headers=a,json=data).status_code,409)
        data["version"]=1
        data["blocks"].reverse()
        self.assertEqual(self.client.put(path,headers=a,json=data).json()["version"],2)
        self.assertEqual(self.client.get(path,headers=a).json()["blocks"][0]["type"],"cta")
        self.assertEqual(self.client.get(path+"/quality",headers=a).json()["valid"],False)
        self.assertEqual(self.client.get(path+"/history",headers=b).status_code,403)
        self.assertEqual(self.client.get(path+"/history",headers=a).json(),[2,1])
        self.assertEqual(self.client.post(path+"/restore",headers=a,json={"version":2,"source":1}).json()["version"],3)
        data = {"version":0,"blocks":[{"type":"hero","text":"Hello"},{"type":"text","text":"Description"},{"type":"cta","text":"Explore","url":"https://example.test"}]}
        data["version"]=3
        self.assertEqual(self.client.put(path,headers=a,json=data).status_code,200)
        self.assertTrue(self.client.get(path+"/quality",headers=a).json()["valid"])
        self.assertEqual(self.client.post(base+f"/campaigns/{campaign}/transition",headers=a,json={"status":"in_review"}).status_code,200)
        data["version"]=4
        self.assertEqual(self.client.put(path,headers=a,json=data).status_code,409)
