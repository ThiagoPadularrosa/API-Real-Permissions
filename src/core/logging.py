import json
import logging
import sys
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID
from typing import Any


security_logger = logging.getLogger("app.security")


# Keys to automatically redact if passed in log extra context
SENSITIVE_KEYS = {
    "password",
    "hashed_password",
    "secret",
    "secret_key",
    "session_secret_key",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "cookie",
    "api_key",
}


def _sanitize_data(data: Any) -> Any:
    """Recursively mask values for sensitive dictionary keys."""
    if isinstance(data, dict):
        return {
            k: "[REDACTED]" if str(k).lower() in SENSITIVE_KEYS else _sanitize_data(v)
            for k, v in data.items()
        }
    if isinstance(data, (list, tuple)):
        return [_sanitize_data(item) for item in data]
    return data


def strict_json_serializer(obj: Any) -> str | float:
    # 1. Explicitly handle known, safe types
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, UUID):
        return str(obj)
    if isinstance(obj, Decimal):
        return float(obj)  # or str(obj) if exact precision is required
    
    # 2. Fail loudly on anything unexpected so bugs aren't masked
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


def safe_log_serializer(obj: Any) -> str | float:
    try:
        return strict_json_serializer(obj)
    except TypeError:
        # Surfaces the bug in logs without crashing the app or leaking __repr__ data
        return f"<UNSERIALIZABLE:{type(obj).__name__}>"



class StructuredJSONFormatter(logging.Formatter):
    """Formats log records as single-line JSON strings without leaking secrets."""

    # Standard LogRecord attributes to exclude from the custom 'extra' payload
    RESERVED_ATTRS = {
        "args", "asctime", "created", "exc_info", "exc_text", "filename",
        "funcName", "levelname", "levelno", "lineno", "module", "msecs",
        "message", "msg", "name", "pathname", "process", "processName",
        "relativeCreated", "stack_info", "thread", "threadName", "taskName",
    }

    def format(self, record: logging.LogRecord) -> str:
        log_payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "line": record.lineno,
        }

        # Extract any custom fields passed via `extra={...}`
        extra_fields = {
            key: value
            for key, value in record.__dict__.items()
            if key not in self.RESERVED_ATTRS and not key.startswith("_")
        }

        if extra_fields:
            log_payload["context"] = _sanitize_data(extra_fields)

        if record.exc_info:
            log_payload["exception"] = self.formatException(record.exc_info)

        return json.dumps(log_payload, default=safe_log_serializer)


def setup_logging(log_level: str = "INFO", log_format: str = "json") -> None:
    """Configure root and application loggers to use structured JSON output."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    # Choose formatter first
    if log_format == "json":
        formatter = StructuredJSONFormatter()
    else:
        formatter = logging.Formatter(
            fmt="%(asctime)s %(levelname)s %(name)s %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S%z"
        )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Security logger --- same level, propagate to root
    security_logger.setLevel(numeric_level)
    security_logger.handlers.clear()
    security_logger.propagate = True


    # Align Uvicorn loggers so server logs match your JSON format
    for uvicorn_logger_name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        uv_logger = logging.getLogger(uvicorn_logger_name)
        uv_logger.handlers.clear()
        uv_logger.propagate = True