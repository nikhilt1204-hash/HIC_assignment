import time

import pytest

from app.exceptions import (
    FlavorNotFoundError,
    ImageNotFoundError,
    InvalidStateTransitionError,
    VMNotFoundError,
)
from app.models.vm import VMCreateRequest
from app.services.vm_service import VMService


@pytest.fixture()
def svc() -> VMService:
    return VMService()


def _wait_active(svc: VMService, vm_id: str, timeout: float = 5.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        vm = svc.get_vm(vm_id)
        if vm.status.value == "ACTIVE":
            return
        time.sleep(0.3)


class TestVMServiceCreate:
    def test_create_success(self, svc: VMService) -> None:
        req = VMCreateRequest(name="my-vm", flavor_id="fl-1", image_id="img-1")
        vm = svc.create_vm(req)
        assert vm.name == "my-vm"
        assert vm.status.value == "BUILD"

    def test_create_bad_flavor(self, svc: VMService) -> None:
        req = VMCreateRequest(name="my-vm", flavor_id="bad", image_id="img-1")
        with pytest.raises(FlavorNotFoundError):
            svc.create_vm(req)

    def test_create_bad_image(self, svc: VMService) -> None:
        req = VMCreateRequest(name="my-vm", flavor_id="fl-1", image_id="bad")
        with pytest.raises(ImageNotFoundError):
            svc.create_vm(req)


class TestVMServiceGet:
    def test_get_existing(self, svc: VMService) -> None:
        req = VMCreateRequest(name="my-vm", flavor_id="fl-1", image_id="img-1")
        created = svc.create_vm(req)
        fetched = svc.get_vm(created.id)
        assert fetched.id == created.id

    def test_get_nonexistent(self, svc: VMService) -> None:
        with pytest.raises(VMNotFoundError):
            svc.get_vm("vm-nope")


class TestVMServiceList:
    def test_list_empty(self, svc: VMService) -> None:
        result = svc.list_vms()
        assert result.total == 0
        assert result.vms == []

    def test_list_populated(self, svc: VMService) -> None:
        for i in range(3):
            svc.create_vm(VMCreateRequest(name=f"vm-{i}", flavor_id="fl-1", image_id="img-1"))
        result = svc.list_vms()
        assert result.total == 3


class TestVMServiceLifecycle:
    def test_stop_and_start(self, svc: VMService) -> None:
        vm = svc.create_vm(VMCreateRequest(name="lc", flavor_id="fl-1", image_id="img-1"))
        _wait_active(svc, vm.id)

        stopped = svc.stop_vm(vm.id)
        assert stopped.status.value == "SHUTOFF"

        started = svc.start_vm(vm.id)
        assert started.status.value == "ACTIVE"

    def test_reboot(self, svc: VMService) -> None:
        vm = svc.create_vm(VMCreateRequest(name="rb", flavor_id="fl-1", image_id="img-1"))
        _wait_active(svc, vm.id)

        rebooted = svc.reboot_vm(vm.id)
        assert rebooted.status.value == "REBOOT"

    def test_cannot_start_active_vm(self, svc: VMService) -> None:
        vm = svc.create_vm(VMCreateRequest(name="act", flavor_id="fl-1", image_id="img-1"))
        _wait_active(svc, vm.id)
        with pytest.raises(InvalidStateTransitionError):
            svc.start_vm(vm.id)

    def test_delete(self, svc: VMService) -> None:
        vm = svc.create_vm(VMCreateRequest(name="del", flavor_id="fl-1", image_id="img-1"))
        _wait_active(svc, vm.id)
        svc.delete_vm(vm.id)
        with pytest.raises(VMNotFoundError):
            svc.get_vm(vm.id)

    def test_resize_bad_flavor(self, svc: VMService) -> None:
        vm = svc.create_vm(VMCreateRequest(name="rs", flavor_id="fl-1", image_id="img-1"))
        _wait_active(svc, vm.id)
        with pytest.raises(FlavorNotFoundError):
            svc.resize_vm(vm.id, "bad-flavor")

    def test_snapshot(self, svc: VMService) -> None:
        vm = svc.create_vm(VMCreateRequest(name="sn", flavor_id="fl-1", image_id="img-1"))
        _wait_active(svc, vm.id)
        snap = svc.snapshot_vm(vm.id, "my-snapshot")
        assert snap.name == "my-snapshot"
        assert snap.vm_id == vm.id

        snaps = svc.list_snapshots(vm.id)
        assert snaps.total == 1


class TestVMServiceReferenceData:
    def test_list_flavors(self, svc: VMService) -> None:
        result = svc.list_flavors()
        assert len(result.flavors) == 4
        names = {f.name for f in result.flavors}
        assert "m1.tiny" in names

    def test_list_images(self, svc: VMService) -> None:
        result = svc.list_images()
        assert len(result.images) == 4
