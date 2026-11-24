"""
llm_utils.py — Retry wrapper for Groq chat-completion calls.
"""
import logging
import time
from typing import Any, Callable

import groq

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
BASE_DELAY_SECONDS = 2.0


class FatalLLMError(RuntimeError):
    """Non-recoverable API problem (bad key, no model access): stop the run."""


def _is_fatal(exc: Exception) -> bool:
    return isinstance(
        exc, (groq.AuthenticationError, groq.PermissionDeniedError, groq.NotFoundError)
    )


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, (groq.RateLimitError, groq.APIConnectionError)):
        return True
    if isinstance(exc, groq.APIStatusError):
        return exc.status_code >= 500
    return False


def call_with_retry(fn: Callable[[], Any], what: str = "Groq call") -> Any:
    """Run fn(); retry on 429 / 5xx / connection errors with exponential backoff."""
    for attempt in range(MAX_RETRIES + 1):
        try:
            return fn()
        except Exception as e:
            if _is_fatal(e):
                raise FatalLLMError(
                    f"{what}: {type(e).__name__} — check GROQ_API_KEY and GROQ_MODEL ({e})"
                ) from e
            if attempt == MAX_RETRIES or not _is_retryable(e):
                raise
            delay = BASE_DELAY_SECONDS * (2 ** attempt)
            logger.warning(
                f"{what} failed ({type(e).__name__}); retry {attempt + 1}/{MAX_RETRIES} in {delay:.0f}s"
            )
            time.sleep(delay)
