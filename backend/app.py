"""CampaignFlow local API."""
from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from backend.quality import validate_campaign

app = FastAPI(title="CampaignFlow API", version="2.0.0-rc.1")

class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=500)
    brand: str = Field(default="", max_length=120)
    headline: str = Field(default="", max_length=200)
    cta_url: str = Field(default="", max_length=2048)

@app.get("/api/v1/health")
def health():
    return {"status": "ok"}

@app.post("/api/v1/quality")
def quality(draft: Draft):
    findings = validate_campaign(draft.model_dump())
    return {"valid": not findings, "findings": findings}

@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    if request.url.path.startswith("/api/v1/auth/"):
        return JSONResponse({"detail": "Invalid authentication input"}, status_code=422)
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Invalid request input"}, status_code=422)
    return await request_validation_exception_handler(request, exc)


from backend.auth import check_origin, router as auth_router
app.include_router(auth_router)

from backend.catalog import router as catalog_router
app.include_router(catalog_router)

from pathlib import Path
from fastapi.staticfiles import StaticFiles
app.mount("/workspace", StaticFiles(directory=Path(__file__).parent / "dashboard", html=True), name="workspace")

from backend.content import router as content_router
app.include_router(content_router)

from backend.public import router as public_router
app.include_router(public_router)

from backend.leads import router as leads_router
app.include_router(leads_router)

from backend.media import router as media_router
app.include_router(media_router)

from backend.analytics import router as analytics_router
app.include_router(analytics_router)

from backend.eds import router as eds_router
app.include_router(eds_router)

from backend.body_limit import BodyLimit
app.add_middleware(BodyLimit)

@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
    if request.url.path.startswith(("/api/", "/workspace", "/p/")):
        response.headers["Cache-Control"] = "no-store"
    if request.url.path.startswith("/workspace"):
        response.headers.setdefault("Content-Security-Policy", "default-src 'self'; img-src 'self' blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
    return response

from backend.identity import router as identity_router
app.include_router(identity_router, dependencies=[Depends(check_origin)])
from backend.governance import router as governance_router
app.include_router(governance_router)
from backend.jobs import router as jobs_router
from backend.notices import router as notices_router
app.include_router(jobs_router)
app.include_router(notices_router)
from backend.assistance import router as assistance_router
app.include_router(assistance_router)
from backend.operations import observe, router as operations_router
app.middleware("http")(observe)
app.include_router(operations_router)
