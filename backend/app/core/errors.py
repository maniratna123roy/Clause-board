"""Domain exceptions mapped to uniform HTTP error bodies."""

from fastapi import Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.code.replace("_", " ")
        super().__init__(self.message)


class Unauthorized(AppError):
    status_code = 401
    code = "unauthorized"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or "Sign in to continue.")


class Forbidden(AppError):
    status_code = 403
    code = "forbidden"

    def __init__(self, action: str | None = None) -> None:
        self.action = action
        super().__init__("You don't have permission to do that.")


class NotFound(AppError):
    status_code = 404
    code = "not_found"

    def __init__(self) -> None:
        super().__init__("This page doesn't exist, or you don't have access to it.")


class Validation(AppError):
    status_code = 422
    code = "validation"


class Conflict(AppError):
    status_code = 409
    code = "conflict"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or "This changed while you were working. Refresh and try again.")


async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )
