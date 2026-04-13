"""Integration tests for the VM API endpoints using FastAPI TestClient."""

import time


class TestHealthEndpoint:
    def test_health(self, client) -> None:
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"


class TestFlavorsEndpoint:
    def test_list_flavors(self, client) -> None:
        resp = client.get("/api/v1/flavors")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["flavors"]) == 4


class TestImagesEndpoint:
    def test_list_images(self, client) -> None:
        resp = client.get("/api/v1/images")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["images"]) == 4


class TestVMCreateEndpoint:
    def test_create_vm(self, client) -> None:
        resp = client.post("/api/v1/vms", json={
            "name": "my-vm",
            "flavor_id": "fl-1",
            "image_id": "img-1",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "my-vm"
        assert data["status"] == "BUILD"
        assert data["id"].startswith("vm-")

    def test_create_vm_bad_flavor(self, client) -> None:
        resp = client.post("/api/v1/vms", json={
            "name": "bad",
            "flavor_id": "bad-fl",
            "image_id": "img-1",
        })
        assert resp.status_code == 404
        assert "bad-fl" in resp.json()["error"]["message"]

    def test_create_vm_bad_image(self, client) -> None:
        resp = client.post("/api/v1/vms", json={
            "name": "bad",
            "flavor_id": "fl-1",
            "image_id": "bad-img",
        })
        assert resp.status_code == 404

    def test_create_vm_empty_name(self, client) -> None:
        resp = client.post("/api/v1/vms", json={
            "name": "",
            "flavor_id": "fl-1",
            "image_id": "img-1",
        })
        assert resp.status_code == 422


class TestVMGetEndpoint:
    def test_get_vm(self, client) -> None:
        create = client.post("/api/v1/vms", json={
            "name": "get-me", "flavor_id": "fl-1", "image_id": "img-1",
        })
        vm_id = create.json()["id"]
        resp = client.get(f"/api/v1/vms/{vm_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == vm_id

    def test_get_vm_not_found(self, client) -> None:
        resp = client.get("/api/v1/vms/vm-doesnotexist")
        assert resp.status_code == 404


class TestVMListEndpoint:
    def test_list_empty(self, client) -> None:
        resp = client.get("/api/v1/vms")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["vms"] == []

    def test_list_with_vms(self, client) -> None:
        for i in range(3):
            client.post("/api/v1/vms", json={
                "name": f"vm-{i}", "flavor_id": "fl-1", "image_id": "img-1",
            })
        resp = client.get("/api/v1/vms")
        assert resp.json()["total"] == 3

    def test_list_pagination(self, client) -> None:
        for i in range(5):
            client.post("/api/v1/vms", json={
                "name": f"vm-{i}", "flavor_id": "fl-1", "image_id": "img-1",
            })
        resp = client.get("/api/v1/vms?limit=2&offset=1")
        data = resp.json()
        assert len(data["vms"]) == 2
        assert data["total"] == 5


class TestVMDeleteEndpoint:
    def test_delete_vm(self, created_vm, client) -> None:
        vm_id = created_vm["id"]
        resp = client.delete(f"/api/v1/vms/{vm_id}")
        assert resp.status_code == 204

        resp = client.get(f"/api/v1/vms/{vm_id}")
        assert resp.status_code == 404

    def test_delete_not_found(self, client) -> None:
        resp = client.delete("/api/v1/vms/vm-nope")
        assert resp.status_code == 404


class TestVMLifecycleEndpoints:
    def test_stop_and_start(self, created_vm, client) -> None:
        vm_id = created_vm["id"]

        resp = client.post(f"/api/v1/vms/{vm_id}/actions/stop")
        assert resp.status_code == 200
        assert resp.json()["status"] == "SHUTOFF"

        resp = client.post(f"/api/v1/vms/{vm_id}/actions/start")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACTIVE"

    def test_reboot(self, created_vm, client) -> None:
        vm_id = created_vm["id"]
        resp = client.post(f"/api/v1/vms/{vm_id}/actions/reboot", json={"type": "SOFT"})
        assert resp.status_code == 200
        assert resp.json()["status"] == "REBOOT"

    def test_invalid_action_on_shutoff(self, created_vm, client) -> None:
        vm_id = created_vm["id"]
        client.post(f"/api/v1/vms/{vm_id}/actions/stop")
        resp = client.post(f"/api/v1/vms/{vm_id}/actions/reboot")
        assert resp.status_code == 409

    def test_snapshot(self, created_vm, client) -> None:
        vm_id = created_vm["id"]
        resp = client.post(
            f"/api/v1/vms/{vm_id}/actions/snapshot",
            json={"name": "before-upgrade"},
        )
        assert resp.status_code == 201
        assert resp.json()["name"] == "before-upgrade"

        resp = client.get(f"/api/v1/vms/{vm_id}/snapshots")
        assert resp.status_code == 200
        assert resp.json()["total"] == 1

    def test_resize_flow(self, created_vm, client) -> None:
        vm_id = created_vm["id"]

        resp = client.post(
            f"/api/v1/vms/{vm_id}/actions/resize",
            json={"flavor_id": "fl-3"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "RESIZE"

        for _ in range(20):
            check = client.get(f"/api/v1/vms/{vm_id}")
            if check.json()["status"] == "VERIFY_RESIZE":
                break
            time.sleep(0.3)

        resp = client.post(f"/api/v1/vms/{vm_id}/actions/confirm_resize")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ACTIVE"
        assert resp.json()["flavor_id"] == "fl-3"
