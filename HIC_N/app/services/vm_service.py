"""Service layer orchestrating VM lifecycle operations.

Validates requests against reference data and delegates to the
mock OpenStack client for state-machine enforcement.
"""

from __future__ import annotations

from app.exceptions import (
    FlavorNotFoundError,
    ImageNotFoundError,
    VMNotFoundError,
)
from app.models.flavor import FlavorListResponse
from app.models.image import ImageListResponse
from app.models.vm import (
    SnapshotListResponse,
    SnapshotResponse,
    VMCreateRequest,
    VMListResponse,
    VMResponse,
)
from app.services.openstack_client import MockOpenStackClient
from app.store.memory_store import MemoryStore


class VMService:
    def __init__(self) -> None:
        self._store = MemoryStore()
        self._client = MockOpenStackClient(self._store)

    # ── VM CRUD ──

    def create_vm(self, req: VMCreateRequest) -> VMResponse:
        if self._client.get_flavor(req.flavor_id) is None:
            raise FlavorNotFoundError(req.flavor_id)
        if self._client.get_image(req.image_id) is None:
            raise ImageNotFoundError(req.image_id)

        record = self._client.create_vm(
            name=req.name,
            flavor_id=req.flavor_id,
            image_id=req.image_id,
            metadata=req.metadata,
        )
        return record.to_response()

    def get_vm(self, vm_id: str) -> VMResponse:
        record = self._store.get_vm(vm_id)
        if record is None:
            raise VMNotFoundError(vm_id)
        return record.to_response()

    def list_vms(
        self,
        *,
        status: str | None = None,
        name: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> VMListResponse:
        records, total = self._store.list_vms(
            status=status, name=name, limit=limit, offset=offset,
        )
        return VMListResponse(
            vms=[r.to_response() for r in records],
            total=total,
            limit=limit,
            offset=offset,
        )

    def delete_vm(self, vm_id: str) -> None:
        self._client.delete_vm(vm_id)

    # ── Lifecycle actions ──

    def start_vm(self, vm_id: str) -> VMResponse:
        record = self._client.start_vm(vm_id)
        return record.to_response()

    def stop_vm(self, vm_id: str) -> VMResponse:
        record = self._client.stop_vm(vm_id)
        return record.to_response()

    def reboot_vm(self, vm_id: str, reboot_type: str = "SOFT") -> VMResponse:
        record = self._client.reboot_vm(vm_id, reboot_type)
        return record.to_response()

    def resize_vm(self, vm_id: str, new_flavor_id: str) -> VMResponse:
        if self._client.get_flavor(new_flavor_id) is None:
            raise FlavorNotFoundError(new_flavor_id)
        record = self._client.resize_vm(vm_id, new_flavor_id)
        return record.to_response()

    def confirm_resize(self, vm_id: str) -> VMResponse:
        record = self._client.confirm_resize(vm_id)
        return record.to_response()

    def snapshot_vm(self, vm_id: str, snapshot_name: str) -> SnapshotResponse:
        return self._client.snapshot_vm(vm_id, snapshot_name)

    # ── Snapshots ──

    def list_snapshots(self, vm_id: str) -> SnapshotListResponse:
        record = self._store.get_vm(vm_id)
        if record is None:
            raise VMNotFoundError(vm_id)
        snaps = self._store.list_snapshots(vm_id)
        return SnapshotListResponse(snapshots=snaps, total=len(snaps))

    # ── Reference data ──

    def list_flavors(self) -> FlavorListResponse:
        return FlavorListResponse(flavors=self._client.list_flavors())

    def list_images(self) -> ImageListResponse:
        return ImageListResponse(images=self._client.list_images())
