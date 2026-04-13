from __future__ import annotations

import enum
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class VMStatus(str, enum.Enum):
    BUILD = "BUILD"
    ACTIVE = "ACTIVE"
    SHUTOFF = "SHUTOFF"
    REBOOT = "REBOOT"
    RESIZE = "RESIZE"
    VERIFY_RESIZE = "VERIFY_RESIZE"
    ERROR = "ERROR"
    DELETED = "DELETED"


VALID_TRANSITIONS: dict[VMStatus, dict[str, VMStatus]] = {
    VMStatus.BUILD: {
        "provisioning_complete": VMStatus.ACTIVE,
        "provisioning_failed": VMStatus.ERROR,
        "delete": VMStatus.DELETED,
    },
    VMStatus.ACTIVE: {
        "stop": VMStatus.SHUTOFF,
        "reboot": VMStatus.REBOOT,
        "resize": VMStatus.RESIZE,
        "snapshot": VMStatus.ACTIVE,
        "delete": VMStatus.DELETED,
    },
    VMStatus.SHUTOFF: {
        "start": VMStatus.ACTIVE,
        "delete": VMStatus.DELETED,
    },
    VMStatus.REBOOT: {
        "reboot_complete": VMStatus.ACTIVE,
    },
    VMStatus.RESIZE: {
        "resize_complete": VMStatus.VERIFY_RESIZE,
    },
    VMStatus.VERIFY_RESIZE: {
        "confirm_resize": VMStatus.ACTIVE,
    },
    VMStatus.ERROR: {
        "delete": VMStatus.DELETED,
    },
}


class VMCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    flavor_id: str = Field(..., min_length=1)
    image_id: str = Field(..., min_length=1)
    metadata: dict[str, str] = Field(default_factory=dict)


class RebootRequest(BaseModel):
    type: str = Field(default="SOFT", pattern="^(SOFT|HARD)$")


class ResizeRequest(BaseModel):
    flavor_id: str = Field(..., min_length=1)


class SnapshotRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)


class VMAddress(BaseModel):
    network: str
    address: str
    version: int = 4


class VMResponse(BaseModel):
    id: str
    name: str
    status: VMStatus
    flavor_id: str
    image_id: str
    addresses: list[VMAddress] = Field(default_factory=list)
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class VMListResponse(BaseModel):
    vms: list[VMResponse]
    total: int
    limit: int
    offset: int


class SnapshotResponse(BaseModel):
    id: str
    vm_id: str
    name: str
    status: str = "ACTIVE"
    created_at: datetime


class SnapshotListResponse(BaseModel):
    snapshots: list[SnapshotResponse]
    total: int


class VMInternalRecord(BaseModel):
    """Internal representation stored in the memory store."""

    id: str
    name: str
    status: VMStatus = VMStatus.BUILD
    flavor_id: str
    image_id: str
    addresses: list[VMAddress] = Field(default_factory=list)
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    pending_flavor_id: str | None = None

    def to_response(self) -> VMResponse:
        return VMResponse(
            id=self.id,
            name=self.name,
            status=self.status,
            flavor_id=self.flavor_id,
            image_id=self.image_id,
            addresses=self.addresses,
            metadata=self.metadata,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )
