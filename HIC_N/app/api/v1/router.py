from fastapi import APIRouter

from app.api.v1 import flavors, images, vms

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(vms.router)
api_v1_router.include_router(flavors.router)
api_v1_router.include_router(images.router)
