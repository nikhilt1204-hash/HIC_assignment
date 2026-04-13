from fastapi import APIRouter

from app.api.v1.vms import get_service
from app.models.flavor import FlavorListResponse

router = APIRouter(prefix="/flavors", tags=["Flavors"])


@router.get("", response_model=FlavorListResponse)
async def list_flavors() -> FlavorListResponse:
    return get_service().list_flavors()
