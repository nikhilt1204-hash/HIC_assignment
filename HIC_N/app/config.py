import os


class Settings:
    app_name: str = "OpenStack VM Lifecycle API"
    app_version: str = "0.1.0"
    debug: bool = os.getenv("VM_API_DEBUG", "false").lower() == "true"
    host: str = os.getenv("VM_API_HOST", "0.0.0.0")
    port: int = int(os.getenv("VM_API_PORT", "8000"))
    build_to_active_delay: float = float(os.getenv("VM_API_BUILD_DELAY", "2.0"))


settings = Settings()
