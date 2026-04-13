"""Mock OpenStack client simulating Nova API behaviour.

Enforces the VM state machine and handles background state transitions
(e.g. BUILD -> ACTIVE after a configurable delay).
"""

from __future__ import annotations

import random
import threading
import uuid
from datetime import datetime, timezone

from app.config import settings
from app.models.flavor import PREDEFINED_FLAVORS, Flavor
from app.models.image import PREDEFINED_IMAGES, Image
from app.models.vm import (
    VALID_TRANSITIONS,
    SnapshotResponse,
    VMAddress,
    VMInternalRecord,
    VMStatus,
)
from app.store.memory_store import MemoryStore


class MockOpenStackClient:
    """Simulates core OpenStack Nova operations backed by an in-memory store."""

    def __init__(self, store: MemoryStore) -> None:
        self._store = store
        self._flavors: dict[str, Flavor] = {f.id: f for f in PREDEFINED_FLAVORS}
        self._images: dict[str, Image] = {i.id: i for i in PREDEFINED_IMAGES}

    # ── Reference data ──

    def list_flavors(self) -> list[Flavor]:
        return list(self._flavors.values())

    def get_flavor(self, flavor_id: str) -> Flavor | None:
        return self._flavors.get(flavor_id)

    def list_images(self) -> list[Image]:
        return list(self._images.values())

    def get_image(self, image_id: str) -> Image | None:
        return self._images.get(image_id)

    # ── VM lifecycle ──

    def create_vm(
        self,
        name: str,
        flavor_id: str,
        image_id: str,
        metadata: dict[str, str],
    ) -> VMInternalRecord:
        vm_id = f"vm-{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc)

        record = VMInternalRecord(
            id=vm_id,
            name=name,
            status=VMStatus.BUILD,
            flavor_id=flavor_id,
            image_id=image_id,
            addresses=self._generate_addresses(),
            metadata=metadata,
            created_at=now,
            updated_at=now,
        )
        self._store.create_vm(record)
        self._schedule_transition(vm_id, "provisioning_complete", settings.build_to_active_delay)
        return record

    def start_vm(self, vm_id: str) -> VMInternalRecord:
        return self._apply_action(vm_id, "start")

    def stop_vm(self, vm_id: str) -> VMInternalRecord:
        return self._apply_action(vm_id, "stop")

    def reboot_vm(self, vm_id: str, reboot_type: str = "SOFT") -> VMInternalRecord:
        record = self._apply_action(vm_id, "reboot")
        delay = 1.0 if reboot_type == "SOFT" else 2.0
        self._schedule_transition(vm_id, "reboot_complete", delay)
        return record

    def resize_vm(self, vm_id: str, new_flavor_id: str) -> VMInternalRecord:
        self._apply_action(vm_id, "resize")
        self._store.update_vm(vm_id, {"pending_flavor_id": new_flavor_id})
        self._schedule_transition(vm_id, "resize_complete", 1.5)
        return self._store.get_vm(vm_id)  # type: ignore[return-value]

    def confirm_resize(self, vm_id: str) -> VMInternalRecord:
        record = self._store.get_vm(vm_id)
        if record and record.pending_flavor_id:
            self._store.update_vm(vm_id, {"flavor_id": record.pending_flavor_id, "pending_flavor_id": None})
        return self._apply_action(vm_id, "confirm_resize")

    def snapshot_vm(self, vm_id: str, snapshot_name: str) -> SnapshotResponse:
        self._apply_action(vm_id, "snapshot")
        now = datetime.now(timezone.utc)
        snap = SnapshotResponse(
            id=f"snap-{uuid.uuid4().hex[:12]}",
            vm_id=vm_id,
            name=snapshot_name,
            status="ACTIVE",
            created_at=now,
        )
        self._store.add_snapshot(vm_id, snap)
        return snap

    def delete_vm(self, vm_id: str) -> None:
        self._apply_action(vm_id, "delete")
        self._store.delete_vm(vm_id)

    # ── Internals ──

    def _apply_action(self, vm_id: str, action: str) -> VMInternalRecord:
        record = self._store.get_vm(vm_id)
        if record is None:
            from app.exceptions import VMNotFoundError
            raise VMNotFoundError(vm_id)

        transitions = VALID_TRANSITIONS.get(record.status, {})
        target_status = transitions.get(action)
        if target_status is None:
            from app.exceptions import InvalidStateTransitionError
            raise InvalidStateTransitionError(vm_id, record.status.value, action)

        updated = self._store.update_vm(
            vm_id,
            {"status": target_status, "updated_at": datetime.now(timezone.utc)},
        )
        return updated  # type: ignore[return-value]

    def _schedule_transition(self, vm_id: str, action: str, delay: float) -> None:
        """Background thread that moves a VM to the next state after *delay* seconds."""

        def _transition() -> None:
            record = self._store.get_vm(vm_id)
            if record is None:
                return
            transitions = VALID_TRANSITIONS.get(record.status, {})
            target = transitions.get(action)
            if target is not None:
                self._store.update_vm(
                    vm_id,
                    {"status": target, "updated_at": datetime.now(timezone.utc)},
                )

        timer = threading.Timer(delay, _transition)
        timer.daemon = True
        timer.start()

    @staticmethod
    def _generate_addresses() -> list[VMAddress]:
        return [
            VMAddress(
                network="private",
                address=f"10.0.0.{random.randint(2, 254)}",
                version=4,
            ),
        ]
