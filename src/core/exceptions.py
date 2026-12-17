import logging
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse, Response
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

exception_logger = logging.getLogger("app.exc")


class AppException(Exception):
    """Base exception for all custom application errors."""
    __slots__ = ["status_code", "message", "error_code"]

    def __init__(self, status_code: int, message: str, details: dict | None = None, error_code: str = "APP_ERROR"):
        self.status_code = status_code
        self.message = message
        self.details = details
        self.error_code = error_code
        super().__init__(self.message)


class BadRequestException(AppException):
    __slots__ = ()

    def __init__(self, message: str = "Bad Request", details: dict | None = None, error_code: str = "BAD_REQUEST"):
        super().__init__(status.HTTP_400_BAD_REQUEST, message, details or {"reason": "Bad Request"}, error_code)

class UnauthorizedException(AppException):
    __slots__ = ()

    def __init__(self, message: str = "Not authenticated", details: dict | None = None, error_code: str = "UNAUTHORIZED"):
        super().__init__(status.HTTP_401_UNAUTHORIZED, message, details or {"reason": "The user is not authenticated"}, error_code)

class ForbiddenException(AppException):
    __slots__ = ()

    def __init__(self, message: str = "Permission denied", details: dict | None = None, error_code: str = "FORBIDDEN"):
        super().__init__(status.HTTP_403_FORBIDDEN, message, details or {"reason": "Permission to access denied"}, error_code)


class NotFoundException(AppException):
    __slots__ = ()

    def __init__(self, message: str = "Resource not found", details: dict | None = None, error_code: str = "NOT_FOUND"):
        super().__init__(status.HTTP_404_NOT_FOUND, message, details or {"reason": "The resource requested was not found"}, error_code)


class ConflictException(AppException):
    __slots__ = ()

    def __init__(self, message: str = "Resource conflict", details: dict | None = None, error_code: str = "CONFLICT"):
        super().__init__(status.HTTP_409_CONFLICT, message, details or {"reason": "A conflict with the resource occurred"}, error_code)


# --- 2. Async exception handlers ---
# Type: (Request, AppException) -> Response | Awaitable[Response]
async def app_exception_handler(request: Request, exc: AppException) -> Response:
    """Handles all custom AppException subclasses (400, 401, 403, 404, 409)."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
                "path": request.url.path
            }
        },
    )

async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> Response:
    """Catches standard FastAPI/Starlette HTTPExceptions and formats them identically."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": f"HTTP_{exc.status_code}",
                "message": exc.detail,
                "path": request.url.path,
            }
        },
    )

async def validation_exception_handler(request: Request, exc: RequestValidationError) -> Response:
    """Formats Pydantic 422 validation errors into the same consistent structure."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Invalid request payload or parameters",
                "details": exc.errors(),
                "path": request.url.path,
            }
        },
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> Response:
    """Catches all unexpected 500 Internal Server Errors without leaking stack traces."""
    exception_logger.exception(f"Unhandled error on {request.method} {request.url.path}: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal server error occurred.",
                "path": request.url.path,
            }
        },
    )


# --- 3. Registration Helper ---
def register_exception_handlers(app: FastAPI) -> None:
    """Registers all global exception handlers to the FastAPI application instance."""
    app.add_exception_handler(AppException, app_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)  # type: ignore[arg-type]
