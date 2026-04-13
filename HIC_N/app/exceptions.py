from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class APIError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class VMNotFoundError(APIError):
    def __init__(self, vm_id: str):
        super().__init__(f"VM '{vm_id}' not found", status_code=404)


class InvalidStateTransitionError(APIError):
    def __init__(self, vm_id: str, current_status: str, action: str):
        super().__init__(
            f"Cannot perform '{action}' on VM '{vm_id}' in state '{current_status}'",
            status_code=409,
        )


class InvalidRequestError(APIError):
    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class FlavorNotFoundError(APIError):
    def __init__(self, flavor_id: str):
        super().__init__(f"Flavor '{flavor_id}' not found", status_code=404)


class ImageNotFoundError(APIError):
    def __init__(self, image_id: str):
        super().__init__(f"Image '{image_id}' not found", status_code=404)


class SnapshotNotFoundError(APIError):
    def __init__(self, vm_id: str):
        super().__init__(f"No snapshots found for VM '{vm_id}'", status_code=404)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(APIError)
    async def api_error_handler(_request: Request, exc: APIError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"message": exc.message, "type": type(exc).__name__}},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, _exc: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"error": {"message": "Internal server error", "type": "InternalError"}},
        )
