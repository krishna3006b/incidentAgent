import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any


class JSONFormatter(logging.Formatter):
    """
    Formatter that outputs JSON strings for production structured logging.
    """

    def format(self, record: logging.LogRecord) -> str:
        log_obj: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "incident_id"):
            log_obj["incident_id"] = record.incident_id
        if hasattr(record, "service_name"):
            log_obj["service_name"] = record.service_name
        if hasattr(record, "duration_ms"):
            log_obj["duration_ms"] = record.duration_ms
        if record.exc_info:
            log_obj["exception"] = self.formatException(record.exc_info)
        return json.dumps(log_obj)


class StandardFormatter(logging.Formatter):
    """
    Human-readable colored terminal formatter for development mode.
    """

    COLOR_MAP = {
        logging.DEBUG: "\033[36m",  # Cyan
        logging.INFO: "\033[32m",  # Green
        logging.WARNING: "\033[33m",  # Yellow
        logging.ERROR: "\033[31m",  # Red
        logging.CRITICAL: "\033[35m",  # Magenta
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        color = self.COLOR_MAP.get(record.levelno, self.RESET)
        time_str = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
        prefix = f"[{time_str}] [{color}{record.levelname:<7}{self.RESET}] [{record.name}]"
        extra = ""
        if hasattr(record, "incident_id"):
            extra += f" [incident={record.incident_id}]"
        return f"{prefix}{extra} {record.getMessage()}"


def setup_logging(json_format: bool = False, log_level: str = "INFO") -> logging.Logger:
    """
    Configure root application logging.
    """
    logger = logging.getLogger("incidentpilot")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    logger.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    if json_format:
        handler.setFormatter(JSONFormatter())
    else:
        handler.setFormatter(StandardFormatter())

    logger.addHandler(handler)
    logger.propagate = False
    return logger


logger = setup_logging()
