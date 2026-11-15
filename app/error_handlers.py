import logging
from datetime import datetime, timezone

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.exceptions import AppError

logger = logging.getLogger("app.errors")


def register_error_handlers(app: FastAPI) -> None:
    """Регистрирует глобальные обработчики ошибок."""

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        """Обрабатывает кастомные бизнес-исключения."""
        logger.warning(
            f"AppError: {exc.code} | {exc.message} | "
            f"path={request.url.path} | method={request.method}"
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Обрабатывает ошибки валидации Pydantic."""
        errors = []
        for error in exc.errors():
            field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
            errors.append(
                {
                    "field": field or "body",
                    "message": error["msg"],
                }
            )

        logger.warning(
            f"ValidationError: {len(errors)} errors | " f"path={request.url.path}"
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed",
                    "details": errors,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """Обрабатывает все необработанные исключения (баги)."""
        logger.error(
            f"UnhandledError: {type(exc).__name__}: {exc} | "
            f"path={request.url.path} | method={request.method}",
            exc_info=True,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Internal server error",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            },
        )
