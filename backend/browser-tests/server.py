"""Loopback Chrome fixture. Send test codes only through the parent pipe."""
import os
import sys
from collections import deque
from pathlib import Path

import uvicorn
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend import identity
from backend.app import app


class MailPipe(deque):
    def append(self, item):
        os.write(3, (item[2] + "\n").encode("ascii"))


if __name__ == "__main__":
    from backend.assistance import provider

    class FictionalProvider:
        def suggest(self, brief):
            if brief.task in {"quality recommendations", "improvements"}:
                return {"suggestion": "Clarify the intended audience."}
            return {"suggestion": "Fictional suggestion for review"}

    if os.getenv("CF_REAL_AI") != "1":
        app.dependency_overrides[provider] = FictionalProvider
    identity.outbox = MailPipe()
    app.mount("/demo/eds", StaticFiles(directory="demo/eds", html=True))
    app.mount("/blocks", StaticFiles(directory="blocks"))
    uvicorn.run(app, host="127.0.0.1", port=18765, proxy_headers=False, access_log=False)
