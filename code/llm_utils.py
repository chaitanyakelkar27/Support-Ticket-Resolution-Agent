"""
llm_utils.py — Retry wrapper for Groq chat-completion calls.

Policy:
  * 401/403/404                 -> FatalLLMError (bad key / no model access)
  * 429 asking us to wait long  -> FatalLLMError (daily quota exhausted)
  * 429 asking us to wait short -> sleep exactly that long, then retry
  * 5xx / connection errors     -> exponential backoff
"""
import logging
import re
import time
from typing import Any, Callable, Optional

import groq

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
BASE_DELAY_SECONDS = 2.0
MAX_RATE_LIMIT_WAIT_SECONDS = 90.0   # longer waits mean a quota problem, not a burst


# Running token/call totals, read by eval.py to report cost per ticket.
USAGE = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}


def _record_usage(result: Any) -> None:
    usage = getattr(result, "usage", None)
    USAGE["calls"] += 1
    USAGE["prompt_tokens"] += int(getattr(usage, "prompt_tokens", 0) or 0)
    USAGE["completion_tokens"] += int(getattr(usage, "completion_tokens", 0) or 0)


class FatalLLMError(RuntimeError):
    """Non-recoverable API problem (bad key, no quota): stop the run."""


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


def parse_retry_after(exc: Exception) -> Optional[float]:
    """Seconds the server asked us to wait, from 'try again in 3m28.6s' / '7.5s' / '250ms'."""
    m = re.search(r"try again in\s+(?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)s)?(?:([\d.]+)ms)?", str(exc))
    if not m or not any(m.groups()):
        return None
    hours, mins, secs, ms = m.groups()
    return (
        float(hours or 0) * 3600 + float(mins or 0) * 60
        + float(secs or 0) + float(ms or 0) / 1000
    )


def call_with_retry(fn: Callable[[], Any], what: str = "Groq call") -> Any:
    """Run fn() with the retry policy described in the module docstring."""
    for attempt in range(MAX_RETRIES + 1):
        try:
            result = fn()
            _record_usage(result)
            return result
        except Exception as e:
            if _is_fatal(e):
                raise FatalLLMError(
                    f"{what}: {type(e).__name__} — check GROQ_API_KEY and GROQ_MODEL ({e})"
                ) from e
            if not _is_retryable(e):
                raise

            delay = BASE_DELAY_SECONDS * (2 ** attempt)
            if isinstance(e, groq.RateLimitError):
                wait = parse_retry_after(e)
                if wait is not None:
                    if wait > MAX_RATE_LIMIT_WAIT_SECONDS:
                        raise FatalLLMError(
                            f"{what}: rate limit / daily quota exhausted; the API says to retry "
                            f"in {wait:.0f}s. Run again later (or set GROQ_MODEL to another model). ({e})"
                        ) from e
                    delay = wait + 0.5

            if attempt == MAX_RETRIES:
                raise
            logger.warning(
                f"{what} failed ({type(e).__name__}); retry {attempt + 1}/{MAX_RETRIES} in {delay:.1f}s"
            )
            time.sleep(delay)
