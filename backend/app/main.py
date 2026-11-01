"""
FastAPI Main Application.
Sets up routers, CORS, database initializations, and the signed license enforcement middleware.
"""
from fastapi import FastAPI, Request, APIRouter, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.app.database import init_db
from backend.app.licensing import license_manager
from backend.app.routes import (
    health,
    reports,
    lookup,
    map as map_route,
    alerts,
    challenges,
    license as license_route,
    admin,
    ocr
)

# Initialize DB tables
init_db()

app = FastAPI(
    title="Community Scam Map API",
    description="Privacy-First Platform to Detect, Report, and Track Community-Reported Scams",
    version="1.0.0"
)

# CORS configuration for frontend web client
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

from starlette.types import ASGIApp, Scope, Receive, Send
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

class LicenseEnforcementMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        raw_path = scope.get("path", "")
        # Normalize by stripping /api prefix if present for uniform check
        check_path = raw_path[4:] if raw_path.startswith("/api") else raw_path
        if not check_path.startswith("/"):
            check_path = "/" + check_path

        # Publicly accessible paths even when expired
        exempt_paths = [
            "/health",
            "/license",
            "/docs",
            "/openapi.json",
            "/redoc"
        ]

        is_exempt = any(check_path == ep or check_path.startswith(ep + "/") for ep in exempt_paths)
        
        # Protected endpoints that require active license
        is_protected = (
            check_path.startswith("/reports") or
            check_path.startswith("/lookup") or
            check_path.startswith("/map") or
            check_path.startswith("/alerts") or
            check_path.startswith("/challenges") or
            check_path.startswith("/admin") or
            check_path.startswith("/ocr")
        )

        if not is_exempt and is_protected:
            is_active, reason = license_manager.is_active()
            if not is_active:
                # PRD requirement: Return HTTP 403 {"error": "LICENSE_EXPIRED"}
                response = JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={"error": "LICENSE_EXPIRED"}
                )
                await response(scope, receive, send)
                return

        await self.app(scope, receive, send)

app.add_middleware(LicenseEnforcementMiddleware)

# Register API Routers at root (per exact PRD specification: GET /lookup, POST /reports, etc.)
app.include_router(health.router)
app.include_router(reports.router)
app.include_router(lookup.router)
app.include_router(map_route.router)
app.include_router(alerts.router)
app.include_router(challenges.router)
app.include_router(license_route.router)
app.include_router(admin.router)
app.include_router(ocr.router)

# Also register with /api prefix so web frontend requests work seamlessly in both dev and standalone production
api_router = APIRouter(prefix="/api")
api_router.include_router(health.router, include_in_schema=False)
api_router.include_router(reports.router, include_in_schema=False)
api_router.include_router(lookup.router, include_in_schema=False)
api_router.include_router(map_route.router, include_in_schema=False)
api_router.include_router(alerts.router, include_in_schema=False)
api_router.include_router(challenges.router, include_in_schema=False)
api_router.include_router(license_route.router, include_in_schema=False)
api_router.include_router(admin.router, include_in_schema=False)
api_router.include_router(ocr.router, include_in_schema=False)
app.include_router(api_router)

# Mount frontend production build if available
frontend_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend/dist"))
if os.path.exists(frontend_dist):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        file_path = os.path.join(frontend_dist, full_path)
        if os.path.exists(file_path) and os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_dist, "index.html"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
