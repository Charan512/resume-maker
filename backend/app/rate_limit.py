import math
import threading
import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException, Request, status

from app.auth import get_current_user
from app.models import User

_lock = threading.Lock()
_buckets: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    """Clear all in-memory rate limit buckets (intended for tests)."""
    with _lock:
        _buckets.clear()


def _enforce_limit(key: str, max_requests: int, window_seconds: int) -> None:
    now = time.monotonic()
    cutoff = now - window_seconds
    with _lock:
        bucket = _buckets[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            retry_after = max(1, math.ceil(window_seconds - (now - bucket[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )
        bucket.append(now)


def rate_limit_by_ip(scope: str, max_requests: int, window_seconds: int):
    """In-memory sliding-window rate limiter keyed by client IP.

    Note: In multi-worker or multi-instance deployments, replace with a
    shared store (e.g., Redis) so limits apply globally.
    """

    def dependency(request: Request) -> None:
        client_ip = request.client.host if request.client else "unknown"
        _enforce_limit(f"{scope}:ip:{client_ip}", max_requests, window_seconds)

    return dependency


def rate_limit_by_user(scope: str, max_requests: int, window_seconds: int):
    """In-memory sliding-window rate limiter keyed by authenticated user ID."""

    def dependency(current_user: User = Depends(get_current_user)) -> None:
        _enforce_limit(f"{scope}:user:{current_user.id}", max_requests, window_seconds)

    return dependency
