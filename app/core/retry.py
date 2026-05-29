"""
RetryPolicy — Configurable retry logic for robust execution.

Provides structured retry behavior with exponential backoff,
max attempts, and customizable retry conditions.
"""

from __future__ import annotations

import time
import logging
from typing import Callable, Any, Optional

from pydantic import BaseModel

logger = logging.getLogger("agent.retry")


class RetryPolicy(BaseModel):
    """Configuration for retry behavior."""
    max_retries: int = 2
    base_delay_seconds: float = 0.5
    exponential_backoff: bool = True
    retry_on_exceptions: list[str] = ["Exception"]  # Exception class names


class RetryResult(BaseModel):
    """Result of a retried operation."""
    success: bool
    result: Any = None
    attempts: int = 0
    total_time_ms: float = 0.0
    last_error: Optional[str] = None


def with_retry(
    func: Callable,
    policy: RetryPolicy | None = None,
    *args,
    **kwargs,
) -> RetryResult:
    """
    Execute a function with retry logic.

    Args:
        func: The function to execute
        policy: Retry policy configuration
        *args, **kwargs: Arguments to pass to the function

    Returns:
        RetryResult with success status, result, and attempt count
    """
    policy = policy or RetryPolicy()
    start = time.perf_counter()
    last_error = None

    for attempt in range(1, policy.max_retries + 2):  # +2 because first attempt isn't a "retry"
        try:
            result = func(*args, **kwargs)
            elapsed = (time.perf_counter() - start) * 1000
            if attempt > 1:
                logger.info(f"Retry succeeded on attempt {attempt}")
            return RetryResult(
                success=True,
                result=result,
                attempts=attempt,
                total_time_ms=round(elapsed, 1),
            )
        except Exception as e:
            last_error = str(e)
            logger.warning(f"Attempt {attempt} failed: {e}")

            if attempt <= policy.max_retries:
                delay = policy.base_delay_seconds
                if policy.exponential_backoff:
                    delay *= (2 ** (attempt - 1))
                logger.debug(f"Waiting {delay:.1f}s before retry...")
                time.sleep(delay)

    elapsed = (time.perf_counter() - start) * 1000
    logger.error(f"All {policy.max_retries + 1} attempts failed")
    return RetryResult(
        success=False,
        attempts=policy.max_retries + 1,
        total_time_ms=round(elapsed, 1),
        last_error=last_error,
    )
