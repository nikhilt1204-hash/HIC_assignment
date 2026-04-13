from pydantic import BaseModel


class Image(BaseModel):
    id: str
    name: str
    os: str
    version: str
    min_disk_gb: int
    min_ram_mb: int


class ImageListResponse(BaseModel):
    images: list[Image]


PREDEFINED_IMAGES: list[Image] = [
    Image(id="img-1", name="Ubuntu 22.04 LTS", os="ubuntu", version="22.04", min_disk_gb=8, min_ram_mb=512),
    Image(id="img-2", name="Ubuntu 24.04 LTS", os="ubuntu", version="24.04", min_disk_gb=10, min_ram_mb=512),
    Image(id="img-3", name="CentOS Stream 9", os="centos", version="9", min_disk_gb=10, min_ram_mb=1024),
    Image(id="img-4", name="Debian 12", os="debian", version="12", min_disk_gb=8, min_ram_mb=512),
]
