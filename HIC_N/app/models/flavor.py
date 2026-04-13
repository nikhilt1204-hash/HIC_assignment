from pydantic import BaseModel


class Flavor(BaseModel):
    id: str
    name: str
    vcpus: int
    ram_mb: int
    disk_gb: int


class FlavorListResponse(BaseModel):
    flavors: list[Flavor]


PREDEFINED_FLAVORS: list[Flavor] = [
    Flavor(id="fl-1", name="m1.tiny", vcpus=1, ram_mb=512, disk_gb=1),
    Flavor(id="fl-2", name="m1.small", vcpus=1, ram_mb=2048, disk_gb=20),
    Flavor(id="fl-3", name="m1.medium", vcpus=2, ram_mb=4096, disk_gb=40),
    Flavor(id="fl-4", name="m1.large", vcpus=4, ram_mb=8192, disk_gb=80),
]
