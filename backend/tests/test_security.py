import test_auth

class SecurityTests(test_auth.AuthTests):
    def test_controls(self):
        a=self.account("owner@example.test")
        b=self.account("member@example.test")
        org=self.client.post("/api/v1/organizations",headers=a,json={"name":"Alpha","slug":"alpha"}).json()["id"]
        path=f"/api/v1/organizations/{org}"
        self.assertEqual(self.client.put(path+"/members",headers=b,json={"email":"member@example.test","role":"admin"}).status_code,403)
        self.assertEqual(self.client.put(path+"/members",headers=a,json={"email":"member@example.test","role":"reviewer"}).status_code,200)
        self.assertEqual(self.client.get(path,headers=b).json()["role"],"reviewer")
        self.assertEqual(self.client.put(path+"/members",headers=a,json={"email":"owner@example.test","role":"viewer"}).status_code,409)
        uid=next(m["user_id"] for m in self.client.get(path+"/members",headers=a).json() if m["role"]=="reviewer")
        self.assertEqual(self.client.delete(path+f"/members/{uid}",headers=a).status_code,204)
        self.assertEqual(self.client.get(path,headers=b).status_code,403)
        self.assertEqual(len(self.client.get(path+"/audit",headers=a).json()),2)
        self.assertEqual(self.client.post("/api/v1/auth/revoke-all",headers=a).status_code,200)
        self.assertEqual(self.client.get(path,headers=a).status_code,401)
        self.assertEqual(self.client.get("/workspace/").headers["x-frame-options"],"DENY")
        for _ in range(10):
            self.assertEqual(self.client.post("/api/v1/auth/login",json={"email":"unknown@example.test","password":"wrong-password"}).status_code,401)
        self.assertEqual(self.client.post("/api/v1/auth/login",json={"email":"unknown@example.test","password":"wrong-password"}).status_code,429)
