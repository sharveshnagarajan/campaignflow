"""Exercise the isolated Compose application through a trusted disposable certificate."""
import http.cookiejar
import json
import os
import ssl
import urllib.request

origin = "https://localhost:18443"
ctx = ssl.create_default_context(cafile=os.path.join(os.environ["CF_CERT_DIR"], "local.crt"))
jar = http.cookiejar.CookieJar()
client = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx),
                                     urllib.request.HTTPCookieProcessor(jar))
for op in ("register", "login"):
    payload = json.dumps({"email": "tls@example.test", "password": "fictional-https-only"}).encode()
    req = urllib.request.Request(origin + "/api/v1/auth/" + op, data=payload,
          headers={"Origin": origin, "X-CF-CSRF": "1", "Content-Type": "application/json"})
    with client.open(req, timeout=10) as result:
        assert "access_token" not in json.load(result)
assert any(c.secure and c.name == "__Host-cf-session" for c in jar)
with client.open(origin + "/api/v1/organizations", timeout=10) as result:
    assert result.status == 200
print("TLS and secure session verified")
