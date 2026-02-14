import logging
import sys
from typing import Any, Dict
from app.config import settings


def setup_logging():
    """Setup application logging configuration."""
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] [%(name)s] [%(request_id)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance with the given name."""
    return logging.getLogger(name)


def mask_sensitive_data(data: str, max_length: int = None) -> str:
    """
    Mask sensitive data for logging purposes.

    Args:
        data: The data to mask
        max_length: Maximum length to show (defaults to settings.max_query_log_length)

    Returns:
        Masked data string
    """
    if max_length is None:
        max_length = settings.max_query_log_length

    if len(data) <= max_length:
        return data

    return f"{data[:max_length]}... [truncated, total length: {len(data)}]"


class RequestIDFilter(logging.Filter):
    """Add request_id to log records."""

    def filter(self, record):
        if not hasattr(record, 'request_id'):
            record.request_id = 'N/A'
        return True


# Add the filter to the root logger
setup_logging()
for handler in logging.root.handlers:
    handler.addFilter(RequestIDFilter())
