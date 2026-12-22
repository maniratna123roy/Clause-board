"""JSON logging with a redaction filter: ids and hashes only, never text."""

import logging

import structlog

REDACTED_FIELDS = {
    "text", "body", "content", "password", "token", "key", "selection",
    "payload", "snapshot", "quote", "instruction", "proposal",
}


def redact(_logger, _method, event: dict) -> dict:
    for name in list(event):
        if name.lower() in REDACTED_FIELDS:
            event[name] = "[redacted]"
    return event


def configure_logging() -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            redact,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    logging.basicConfig(level=logging.INFO, handlers=[logging.NullHandler()])


def get_logger(name: str):
    return structlog.get_logger(name)
