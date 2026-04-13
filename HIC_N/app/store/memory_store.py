from __future__ import annotations

import threading
from typing import Any

from app.models.vm import SnapshotResponse, VMInternalRecord


class MemoryStore:
    """Thread-safe in-memory store for VM records and snapshots."""

    def __init__(self) -> None:
        self._vms: dict[str, VMInternalRecord] = {}
        self._snapshots: dict[str, list[SnapshotResponse]] = {}
        self._lock = threading.Lock()

    # ── VM operations ──

    def create_vm(self, record: VMInternalRecord) -> VMInternalRecord:
        with self._lock:
            self._vms[record.id] = record
            return record

    def get_vm(self, vm_id: str) -> VMInternalRecord | None:
        with self._lock:
            return self._vms.get(vm_id)

    def list_vms(
        self,
        *,
        status: str | None = None,
        name: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[VMInternalRecord], int]:
        with self._lock:
            records = list(self._vms.values())

        if status:
            records = [r for r in records if r.status.value == status]
        if name:
            records = [r for r in records if name.lower() in r.name.lower()]

        total = len(records)
        page = records[offset : offset + limit]
        return page, total

    def update_vm(self, vm_id: str, updates: dict[str, Any]) -> VMInternalRecord | None:
        with self._lock:
            record = self._vms.get(vm_id)
            if record is None:
                return None
            updated = record.model_copy(update=updates)
            self._vms[vm_id] = updated
            return updated

    def delete_vm(self, vm_id: str) -> bool:
        with self._lock:
            return self._vms.pop(vm_id, None) is not None

    # ── Snapshot operations ──

    def add_snapshot(self, vm_id: str, snapshot: SnapshotResponse) -> SnapshotResponse:
        with self._lock:
            self._snapshots.setdefault(vm_id, []).append(snapshot)
            return snapshot

    def list_snapshots(self, vm_id: str) -> list[SnapshotResponse]:
        with self._lock:
            return list(self._snapshots.get(vm_id, []))

    # ── Utility ──

    def clear(self) -> None:
        with self._lock:
            self._vms.clear()
            self._snapshots.clear()
