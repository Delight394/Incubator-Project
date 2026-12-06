import time

from sqlalchemy.exc import InterfaceError, OperationalError

from src.config import RETRY_ATTEMPTS, RETRY_WAIT_SECONDS

# Errors that retrying cannot fix
PERMANENT_MARKERS = (
    "password authentication failed",
    "permission denied",
    "does not exist",
)


def is_retryable(exc: Exception) -> bool:
    """Only connection-type errors are worth retrying, and only if temporary."""
    if not isinstance(exc, (OperationalError, InterfaceError)):
        return False
    message = str(exc).lower()
    return not any(marker in message for marker in PERMANENT_MARKERS)


def with_retries(func, logger, label: str,
                 attempts: int = RETRY_ATTEMPTS,
                 wait_seconds: int = RETRY_WAIT_SECONDS):
    """Run func(). On a temporary connection error, wait and try again."""
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:
            if not is_retryable(exc):
                logger.error(f"[{label}] permanent error, not retrying: {str(exc)[:200]}")
                raise
            if attempt == attempts:
                logger.error(f"[{label}] giving up after {attempts} attempts: {str(exc)[:200]}")
                raise
            delay = wait_seconds * attempt
            logger.warning(
                f"[{label}] attempt {attempt}/{attempts} failed "
                f"({str(exc)[:120]}). Retrying in {delay}s"
            )
            time.sleep(delay)