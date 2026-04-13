from datetime import datetime, timezone

from app.models.vm import SnapshotResponse, VMAddress, VMInternalRecord, VMStatus
from app.store.memory_store import MemoryStore


def _make_record(vm_id: str = "vm-test1", name: str = "test", status: VMStatus = VMStatus.ACTIVE) -> VMInternalRecord:
    now = datetime.now(timezone.utc)
    return VMInternalRecord(
        id=vm_id,
        name=name,
        status=status,
        flavor_id="fl-1",
        image_id="img-1",
        addresses=[VMAddress(network="private", address="10.0.0.5", version=4)],
        created_at=now,
        updated_at=now,
    )


class TestMemoryStoreVM:
    def test_create_and_get(self) -> None:
        store = MemoryStore()
        record = _make_record()
        store.create_vm(record)
        fetched = store.get_vm("vm-test1")
        assert fetched is not None
        assert fetched.id == "vm-test1"
        assert fetched.name == "test"

    def test_get_nonexistent(self) -> None:
        store = MemoryStore()
        assert store.get_vm("nope") is None

    def test_list_empty(self) -> None:
        store = MemoryStore()
        records, total = store.list_vms()
        assert records == []
        assert total == 0

    def test_list_with_records(self) -> None:
        store = MemoryStore()
        store.create_vm(_make_record("vm-1", "alpha"))
        store.create_vm(_make_record("vm-2", "beta"))
        records, total = store.list_vms()
        assert total == 2
        assert len(records) == 2

    def test_list_filter_by_status(self) -> None:
        store = MemoryStore()
        store.create_vm(_make_record("vm-1", "alpha", VMStatus.ACTIVE))
        store.create_vm(_make_record("vm-2", "beta", VMStatus.SHUTOFF))
        records, total = store.list_vms(status="ACTIVE")
        assert total == 1
        assert records[0].id == "vm-1"

    def test_list_filter_by_name(self) -> None:
        store = MemoryStore()
        store.create_vm(_make_record("vm-1", "web-server"))
        store.create_vm(_make_record("vm-2", "db-server"))
        records, total = store.list_vms(name="web")
        assert total == 1
        assert records[0].name == "web-server"

    def test_list_pagination(self) -> None:
        store = MemoryStore()
        for i in range(5):
            store.create_vm(_make_record(f"vm-{i}", f"vm-{i}"))
        records, total = store.list_vms(limit=2, offset=1)
        assert total == 5
        assert len(records) == 2

    def test_update(self) -> None:
        store = MemoryStore()
        store.create_vm(_make_record())
        updated = store.update_vm("vm-test1", {"status": VMStatus.SHUTOFF})
        assert updated is not None
        assert updated.status == VMStatus.SHUTOFF

    def test_update_nonexistent(self) -> None:
        store = MemoryStore()
        assert store.update_vm("nope", {"status": VMStatus.SHUTOFF}) is None

    def test_delete(self) -> None:
        store = MemoryStore()
        store.create_vm(_make_record())
        assert store.delete_vm("vm-test1") is True
        assert store.get_vm("vm-test1") is None

    def test_delete_nonexistent(self) -> None:
        store = MemoryStore()
        assert store.delete_vm("nope") is False

    def test_clear(self) -> None:
        store = MemoryStore()
        store.create_vm(_make_record())
        store.clear()
        _, total = store.list_vms()
        assert total == 0


class TestMemoryStoreSnapshots:
    def test_add_and_list_snapshots(self) -> None:
        store = MemoryStore()
        now = datetime.now(timezone.utc)
        snap = SnapshotResponse(id="snap-1", vm_id="vm-1", name="snap", created_at=now)
        store.add_snapshot("vm-1", snap)
        snaps = store.list_snapshots("vm-1")
        assert len(snaps) == 1
        assert snaps[0].id == "snap-1"

    def test_list_snapshots_empty(self) -> None:
        store = MemoryStore()
        assert store.list_snapshots("vm-nonexistent") == []
