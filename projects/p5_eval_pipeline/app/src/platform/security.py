"""
Security: API key authentication, rate limiting, secrets handling.

Production security patterns:
  - API key authentication via X-API-Key header
  - Per-IP rate limiting with sliding window
  - Secrets management (never log, never expose in responses)
  - Input sanitisation

Design: security as middleware + FastAPI dependencies.
"""

from __future__ import annotations

import logging
import time
from collections import defaultdict
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security.api_key import APIKeyHeader

from platform.config import Settings, get_settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# API Key authentication
# ---------------------------------------------------------------------------

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(
    request: Request,
    api_key: str | None = Security(API_KEY_HEADER),
    settings: Settings = Depends(get_settings),
) -> str:
    """FastAPI dependency: verify X-API-Key header.

    Returns the api_key if valid.
    Raises 401 if auth is enabled and key is invalid.
    """
    if not settings.auth_enabled:
        return "anonymous"

    if not api_key:
        raise HTTPException(
            status_code=401,
            detail="Missing API key. Add X-API-Key header.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if api_key not in settings.api_key_set:
        logger.warning(
            "Invalid API key attempt from %s",
            request.client.host if request.client else "unknown",
        )
        raise HTTPException(
            status_code=401,
            detail="Invalid API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    return api_key


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------


class RateLimiter:
    """Sliding window rate limiter.

    Implementation: in-memory per-IP token bucket.
    Production: use Redis with INCR + EXPIRE for distributed rate limiting.
    """

    def __init__(self, requests_per_minute: int = 60) -> None:
        self._rpm = requests_per_minute
        self._window_s = 60.0
        self._requests: dict[str, list[float]] = defaultdict(list)

    def check(self, client_ip: str) -> bool:
        """Return True if request is allowed, False if rate limited."""
        now = time.monotonic()
        window_start = now - self._window_s
        requests = self._requests[client_ip]

        # Remove expired timestamps
        while requests and requests[0] < window_start:
            requests.pop(0)

        if len(requests) >= self._rpm:
            return False

        requests.append(now)
        return True

    def remaining(self, client_ip: str) -> int:
        """Return remaining requests in current window."""
        now = time.monotonic()
        window_start = now - self._window_s
        requests = [t for t in self._requests[client_ip] if t >= window_start]
        return max(0, self._rpm - len(requests))


# Global rate limiter instance
_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    global _rate_limiter
    if _rate_limiter is None:
        settings = get_settings()
        _rate_limiter = RateLimiter(requests_per_minute=settings.rate_limit_per_minute)
    return _rate_limiter


async def check_rate_limit(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> None:
    """FastAPI dependency: enforce rate limiting per client IP."""
    if not settings.rate_limit_enabled:
        return

    client_ip = request.client.host if request.client else "unknown"
    limiter = get_rate_limiter()

    if not limiter.check(client_ip):
        remaining = limiter.remaining(client_ip)
        logger.warning("Rate limit exceeded for %s", client_ip)
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. {remaining} requests remaining in current window.",
            headers={
                "X-RateLimit-Limit": str(settings.rate_limit_per_minute),
                "X-RateLimit-Remaining": str(remaining),
                "Retry-After": "60",
            },
        )
