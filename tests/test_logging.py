import json
import logging

from app.core.logging import JSONFormatter, StandardFormatter, setup_logging


def test_json_formatter():
    """Verify JSONFormatter creates valid structured JSON."""
    formatter = JSONFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname="test.py",
        lineno=10,
        msg="Test incident message",
        args=(),
        exc_info=None,
    )
    record.incident_id = "inc-123"
    record.service_name = "auth-service"
    record.duration_ms = 45.2

    output = formatter.format(record)
    data = json.loads(output)
    assert data["level"] == "INFO"
    assert data["message"] == "Test incident message"
    assert data["incident_id"] == "inc-123"
    assert data["service_name"] == "auth-service"
    assert data["duration_ms"] == 45.2


def test_standard_formatter():
    """Verify StandardFormatter formats console logs cleanly."""
    formatter = StandardFormatter()
    record = logging.LogRecord(
        name="test_logger",
        level=logging.WARNING,
        pathname="test.py",
        lineno=10,
        msg="Warning event",
        args=(),
        exc_info=None,
    )
    record.incident_id = "inc-456"
    output = formatter.format(record)
    assert "WARNING" in output
    assert "inc-456" in output
    assert "Warning event" in output


def test_setup_logging():
    """Verify setup_logging configures logger handlers."""
    logger_json = setup_logging(json_format=True, log_level="DEBUG")
    assert logger_json.level == logging.DEBUG
    assert len(logger_json.handlers) == 1

    logger_std = setup_logging(json_format=False, log_level="INFO")
    assert logger_std.level == logging.INFO
