import io
from PIL import Image
import test_auth

class MediaTests(test_auth.AuthTests):
    def test_media_lifecycle(self):
        a=self.account("a@example.test")
        b=self.account("b@example.test")
        org=self.client.post("/api/v1/organizations",headers=a,json={"name":"Alpha","slug":"alpha"}).json()["id"]
        base=f"/api/v1/organizations/{org}"
        path=base+"/assets"
        out=io.BytesIO()
        Image.new("RGB",(2000,100),"red").save(out,format="PNG")
        self.assertEqual(self.client.post(path,headers=a,content=b"not image").status_code,422)
        result=self.client.post(path,headers=a,content=out.getvalue())
        self.assertEqual(result.status_code,201)
        aid=result.json()["id"]
        private=path+"/"+str(aid)
        self.assertEqual(self.client.get(private,headers=b).status_code,403)
        image=self.client.get(private,headers=a)
        self.assertEqual(Image.open(io.BytesIO(image.content)).size,(1600,80))
        brand=self.client.post(base+"/brands",headers=a,json={"name":"North"}).json()["id"]
        self.assertEqual(self.client.put(base+f"/brands/{brand}/logo",headers=b,json={"asset_id":aid}).status_code,403)
        self.assertEqual(self.client.put(base+f"/brands/{brand}/logo",headers=a,json={"asset_id":aid}).status_code,200)
        self.assertEqual(self.client.delete(private,headers=a).status_code,409)
        self.assertEqual(self.client.get(base+f"/brands/{brand}",headers=a).json()["logo_id"],aid)
        self.assertEqual(self.client.post(path,headers=a,content=b"x"*5000001).status_code,413)
        c=base+"/campaigns/"+str(self.client.post(base+"/campaigns",headers=a,json={"brand_id":brand,"slug":"summer","title":"Summer"}).json()["id"])
        blocks=[{"type":"hero","text":"Hello"},{"type":"text","text":"Description"},{"type":"cta","text":"Explore","url":"https://example.test"},{"type":"image","text":"Red banner","asset_id":aid}]
        self.assertEqual(self.client.put(c+"/content",headers=a,json={"version":0,"blocks":blocks}).status_code,200)
        self.assertEqual(self.client.delete(private,headers=a).status_code,409)
        public=f"/p/alpha/summer/assets/{aid}"
        self.assertEqual(self.client.get(public).status_code,404)
        for status in ("in_review","approved","published"):
            self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":status}).status_code,200)
        self.assertEqual(self.client.get(public).status_code,200)
        self.assertIn('alt="Red banner"',self.client.get("/p/alpha/summer").text)
        self.assertEqual(self.client.post(c+"/transition",headers=a,json={"status":"draft"}).status_code,200)
        self.assertEqual(self.client.get(public).status_code,404)


    def test_asset_count_quota(self):
        from backend.models import Asset
        from sqlalchemy.orm import Session
        a=self.account("quota@example.test")
        org=self.client.post("/api/v1/organizations",headers=a,json={"name":"Quota","slug":"quota"}).json()["id"]
        out=io.BytesIO()
        Image.new("RGB",(1,1)).save(out,format="WEBP")
        with Session(self.engine) as session:
            session.add_all([Asset(organization_id=org,name="Fixture",content=out.getvalue()) for _ in range(100)])
            session.commit()
        self.assertEqual(self.client.post(f"/api/v1/organizations/{org}/assets",headers=a,content=out.getvalue()).status_code,409)


    def test_asset_byte_limit(self):
        from sqlalchemy import text
        from sqlalchemy.orm import Session
        headers = self.account("bytes@example.test")
        org = self.client.post("/api/v1/organizations", headers=headers,
                               json={"name": "Bytes", "slug": "bytes"}).json()["id"]
        with Session(self.engine) as db, db.begin():
            db.execute(text("INSERT INTO assets (organization_id, name, content) "
                            "VALUES (:org, 'Quota fixture', :content)"),
                       {"org": org, "content": bytes(50_000_000)})
        image = io.BytesIO()
        Image.new("RGB", (1, 1)).save(image, format="PNG")
        result = self.client.post(f"/api/v1/organizations/{org}/assets",
                                  headers=headers, content=image.getvalue())
        self.assertEqual(result.status_code, 409)
