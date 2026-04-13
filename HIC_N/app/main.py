from fastapi import FastAPI

from app.api.v1.router import api_v1_router
from app.config import settings
from app.exceptions import register_exception_handlers

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="REST API for managing OpenStack VM lifecycle operations (proof-of-concept).",
    docs_url="/docs",
    redoc_url="/redoc",
)

register_exception_handlers(app)
app.include_router(api_v1_router)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "healthy", "version": settings.app_version}
