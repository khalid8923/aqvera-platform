import sys
import os

# Make the project-root `ai/` package importable from the backend.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.api import courses
from app.api import chat
from app.api import auth
from app.api import materials
from app.api import tutor
from app.api import study
from app.api import student
from app.api import tools
from app.api import agent
from app.api import voice
from app.api import academic
from app.api import adaptive
from app.api import content
from app.api import domains
from app.api import diagnostic
from app.api import learning_paths
from app.api import admin_content
from app.api import media
from app.api import providers
from app.api import execution
from app.api.materials import ensure_worker
from app.db.session import SessionLocal, engine
from app.db.schema_compat import ensure_schema_compat
from app.services.academic_registry import seed_registry
import app.models  # noqa: F401  register all models with Base metadata
from app.models import base as models_base

# Create tables in development/test environments. Production uses Alembic
# migrations (alembic upgrade head) at build time instead of create_all().
if settings.APP_ENV != "production":
    models_base.Base.metadata.create_all(bind=engine)

ensure_schema_compat()

# Seed the academic source registry in development/test environments so that
# academic knowledge features have source data without requiring a manual
# ingestion run. Existing rows are not overwritten (idempotent).
if settings.APP_ENV != "production":
    db = SessionLocal()
    try:
        seed_registry(db)
        from app.services import domain_service

        domain_service.seed_domain_catalog(db)
    finally:
        db.close()

# Apply the anonymous demo-session retention policy at startup. Expired demo
# identities are deactivated, not deleted, so demonstration data remains
# available for operational review without being reachable by a browser.
if settings.DEMO_MODE_ENABLED:
    db = SessionLocal()
    try:
        from app.services import demo_session as demo_session_service

        demo_session_service.deactivate_stale_demo_users(db)
    finally:
        db.close()

app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG)

# Start the persistent background processing worker (DB-backed, survives restarts).
ensure_worker()

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(Exception)
async def production_error_handler(request: Request, exc: Exception):
    """Mask internal errors in production to prevent information leakage."""
    if settings.APP_ENV == "production":
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )
    raise exc

app.include_router(courses.router)
app.include_router(chat.router)
app.include_router(auth.router)
app.include_router(materials.router)
app.include_router(tutor.router)
app.include_router(study.router)
app.include_router(student.router)
app.include_router(tools.router)
app.include_router(agent.router)
app.include_router(voice.router)
app.include_router(academic.router)
app.include_router(adaptive.router)
app.include_router(content.router)
app.include_router(domains.router)
app.include_router(diagnostic.router)
app.include_router(learning_paths.router)
app.include_router(admin_content.router)
app.include_router(media.router)
app.include_router(providers.router)
app.include_router(execution.router)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "env": settings.APP_ENV}
