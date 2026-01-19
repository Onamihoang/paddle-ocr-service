"""Logging configuration."""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional

from config.settings import get_settings


def setup_logging(
    log_level: Optional[str] = None,
    log_file: Optional[Path] = None,
    log_format: Optional[str] = None
) -> None:
    """
    Configure application logging.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional log file path
        log_format: Optional log format string
    """
    settings = get_settings()

    # Use provided values or fall back to settings
    level = log_level or settings.log_level
    file = log_file or settings.log_file
    format_str = log_format or settings.log_format

    # Convert string level to logging constant
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # Create formatter
    formatter = logging.Formatter(format_str)

    # Get root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Remove existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler (if log file specified)
    if file:
        # Ensure log directory exists
        file.parent.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            filename=file,
            maxBytes=settings.log_max_bytes,
            backupCount=settings.log_backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Set specific loggers to appropriate levels
    _configure_third_party_loggers(numeric_level)

    root_logger.info(f"Logging configured: level={level}, file={file}")


def _configure_third_party_loggers(level: int) -> None:
    """
    Configure logging levels for third-party libraries.

    Args:
        level: Base logging level
    """
    # Reduce noise from third-party libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)
    logging.getLogger("paddleocr").setLevel(logging.INFO)
    logging.getLogger("ppocr").setLevel(logging.INFO)

    # In debug mode, show more details
    if level == logging.DEBUG:
        logging.getLogger("paddleocr").setLevel(logging.DEBUG)
        logging.getLogger("ppocr").setLevel(logging.DEBUG)


def get_logger(name: str) -> logging.Logger:
    """
    Get logger instance for a module.

    Args:
        name: Logger name (typically __name__)

    Returns:
        logging.Logger: Logger instance
    """
    return logging.getLogger(name)


class LoggerMixin:
    """Mixin class to add logging capability to any class."""

    @property
    def logger(self) -> logging.Logger:
        """Get logger for this class."""
        return logging.getLogger(self.__class__.__name__)


# Structured logging helpers
def log_operation(
    logger: logging.Logger,
    operation: str,
    **kwargs
) -> None:
    """
    Log an operation with structured data.

    Args:
        logger: Logger instance
        operation: Operation name
        **kwargs: Additional context data
    """
    context = " ".join(f"{k}={v}" for k, v in kwargs.items())
    logger.info(f"[{operation}] {context}")


def log_error(
    logger: logging.Logger,
    error: Exception,
    operation: str,
    **kwargs
) -> None:
    """
    Log an error with structured data.

    Args:
        logger: Logger instance
        error: Exception that occurred
        operation: Operation that failed
        **kwargs: Additional context data
    """
    context = " ".join(f"{k}={v}" for k, v in kwargs.items())
    logger.error(
        f"[{operation}] Error: {type(error).__name__}: {str(error)} {context}",
        exc_info=True
    )


def log_performance(
    logger: logging.Logger,
    operation: str,
    duration_ms: float,
    **kwargs
) -> None:
    """
    Log performance metrics.

    Args:
        logger: Logger instance
        operation: Operation name
        duration_ms: Duration in milliseconds
        **kwargs: Additional metrics
    """
    metrics = " ".join(f"{k}={v}" for k, v in kwargs.items())
    logger.info(f"[PERF] {operation} duration={duration_ms:.2f}ms {metrics}")


# Example usage:
if __name__ == "__main__":
    # Set up logging
    setup_logging(log_level="DEBUG")

    # Get logger
    logger = get_logger(__name__)

    # Test logging
    logger.debug("Debug message")
    logger.info("Info message")
    logger.warning("Warning message")
    logger.error("Error message")

    # Structured logging
    log_operation(logger, "test_operation", user_id=123, document_id="doc_456")

    try:
        raise ValueError("Test error")
    except ValueError as e:
        log_error(logger, e, "test_operation", user_id=123)

    log_performance(logger, "ocr_process", duration_ms=1234.56, pages=5, confidence=0.95)
