import pytest
from fastapi.testclient import TestClient

from app.api.v1.vms import set_service
from app.main import app
from app.services.vm_service import VMService


@pytest.fixture()
def service() -> VMService:
    return VMService()


@pytest.fixture()
def client(service: VMService) -> TestClient:
    set_service(service)
    return TestClient(app)


@pytest.fixture()
def created_vm(client: TestClient) -> dict:
    """Create a VM and wait for it to become ACTIVE."""
    resp = client.post("/api/v1/vms", json={
        "name": "test-vm",
        "flavor_id": "fl-1",
        "image_id": "img-1",
    })
    assert resp.status_code == 201
    vm = resp.json()

    import time
    for _ in range(20):
        check = client.get(f"/api/v1/vms/{vm['id']}")
        if check.json()["status"] == "ACTIVE":
            return check.json()
        time.sleep(0.3)

    return client.get(f"/api/v1/vms/{vm['id']}").json()
