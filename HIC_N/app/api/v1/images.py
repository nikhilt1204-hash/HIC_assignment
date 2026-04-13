from fastapi import APIRouter

from app.api.v1.vms import get_service
from app.models.image import ImageListResponse

router = APIRouter(prefix="/images", tags=["Images"])


@router.get("", response_model=ImageListResponse)
async def list_images() -> ImageListResponse:
    return get_service().list_images()
