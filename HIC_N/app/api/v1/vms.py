from fastapi import APIRouter, Query, status

from app.models.vm import (
    RebootRequest,
    ResizeRequest,
    SnapshotListResponse,
    SnapshotRequest,
    SnapshotResponse,
    VMCreateRequest,
    VMListResponse,
    VMResponse,
)
from app.services.vm_service import VMService

router = APIRouter(prefix="/vms", tags=["Virtual Machines"])

_service: VMService | None = None


def get_service() -> VMService:
    global _service
    if _service is None:
        _service = VMService()
    return _service


def set_service(service: VMService) -> None:
    """Allow injection of a custom service instance (used by tests)."""
    global _service
    _service = service


@router.post("", response_model=VMResponse, status_code=status.HTTP_201_CREATED)
async def create_vm(req: VMCreateRequest) -> VMResponse:
    return get_service().create_vm(req)


@router.get("", response_model=VMListResponse)
async def list_vms(
    status_filter: str | None = Query(None, alias="status"),
    name: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> VMListResponse:
    return get_service().list_vms(
        status=status_filter, name=name, limit=limit, offset=offset,
    )


@router.get("/{vm_id}", response_model=VMResponse)
async def get_vm(vm_id: str) -> VMResponse:
    return get_service().get_vm(vm_id)


@router.delete("/{vm_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vm(vm_id: str) -> None:
    get_service().delete_vm(vm_id)


# ── Lifecycle actions ──


@router.post("/{vm_id}/actions/start", response_model=VMResponse)
async def start_vm(vm_id: str) -> VMResponse:
    return get_service().start_vm(vm_id)


@router.post("/{vm_id}/actions/stop", response_model=VMResponse)
async def stop_vm(vm_id: str) -> VMResponse:
    return get_service().stop_vm(vm_id)


@router.post("/{vm_id}/actions/reboot", response_model=VMResponse)
async def reboot_vm(vm_id: str, req: RebootRequest | None = None) -> VMResponse:
    reboot_type = req.type if req else "SOFT"
    return get_service().reboot_vm(vm_id, reboot_type)


@router.post("/{vm_id}/actions/resize", response_model=VMResponse)
async def resize_vm(vm_id: str, req: ResizeRequest) -> VMResponse:
    return get_service().resize_vm(vm_id, req.flavor_id)


@router.post("/{vm_id}/actions/confirm_resize", response_model=VMResponse)
async def confirm_resize(vm_id: str) -> VMResponse:
    return get_service().confirm_resize(vm_id)


@router.post("/{vm_id}/actions/snapshot", response_model=SnapshotResponse, status_code=status.HTTP_201_CREATED)
async def snapshot_vm(vm_id: str, req: SnapshotRequest) -> SnapshotResponse:
    return get_service().snapshot_vm(vm_id, req.name)


@router.get("/{vm_id}/snapshots", response_model=SnapshotListResponse)
async def list_snapshots(vm_id: str) -> SnapshotListResponse:
    return get_service().list_snapshots(vm_id)
