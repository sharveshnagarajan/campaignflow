import unittest
from backend.eds import transform

class EDSTests(unittest.TestCase):
    def test_transform(self):
        html=transform([{"type":"hero","text":"<script>alert(1)</script>"},{"type":"cta","text":"Explore","url":"https://example.test"},{"type":"image","text":"Banner","asset_id":1},{"type":"enquiry","text":"Contact"}])
        self.assertIn('class="campaign-banner"',html)
        self.assertIn('&lt;script&gt;',html)
        self.assertNotIn('<script>',html)
        self.assertIn('class="campaign-action"',html)
        self.assertIn('Asset 1:',html)
        self.assertNotIn('<form',html)

import test_auth

class ExportTests(test_auth.AuthTests):
    def test_export_permissions(self):
        a=self.account("a@example.test")
        b=self.account("b@example.test")
        org=self.client.post("/api/v1/organizations",headers=a,json={"name":"Alpha","slug":"alpha"}).json()["id"]
        base=f"/api/v1/organizations/{org}"
        brand=self.client.post(base+"/brands",headers=a,json={"name":"North"}).json()["id"]
        c=base+"/campaigns/"+str(self.client.post(base+"/campaigns",headers=a,json={"brand_id":brand,"slug":"summer","title":"Summer"}).json()["id"])
        self.assertEqual(self.client.get(c+"/eds",headers=a).status_code,409)
        self.assertEqual(self.client.get(c+"/eds",headers=b).status_code,403)
        blocks=[{"type":"hero","text":"Hello"},{"type":"text","text":"Description"},{"type":"cta","text":"Explore","url":"https://example.test"}]
        self.assertEqual(self.client.put(c+"/content",headers=a,json={"version":0,"blocks":blocks}).status_code,200)
        for status in ("in_review","approved","published"):
            self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":status}).status_code,200)
        manifest = c + "/eds/manifest"
        self.assertEqual(self.client.get(manifest, headers=b).status_code, 403)
        info = self.client.get(manifest, headers=a).json()
        self.assertEqual(info["order"], ["hero", "text", "cta"])
        self.assertEqual(info["assets"], [])
        self.assertFalse(info["needs_enquiry_integration"])
        result=self.client.get(c+"/eds",headers=a)
        self.assertEqual(result.status_code,200)
        self.assertIn("campaign-banner",result.text)
        self.assertEqual(self.client.get(c+"/eds",headers=b).status_code,403)
        self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":"draft"}).status_code,200)
        self.assertEqual(self.client.get(c+"/eds",headers=a).status_code,409)
