"""Bound buffered JSON input, including requests without Content-Length."""
from fastapi.responses import JSONResponse


class BodyLimit:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        if (scope["type"] != "http" or scope["method"] not in {"POST", "PUT", "PATCH"}
                or not path.startswith("/api/") or path.rstrip("/").endswith("/assets")):
            return await self.app(scope, receive, send)
        limit = 8192 if path.startswith("/api/v1/auth/") else 1048576
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if len(body) + len(message["body"]) > limit:
                return await JSONResponse({"detail": "Request too large"}, status_code=413)(scope, receive, send)
            body.extend(message["body"])
            if not message.get("more_body"):
                break
        pending = True

        async def replay():
            nonlocal pending
            if pending:
                pending = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
