"""Simple in-memory rate limiter for sensitive endpoints.

Tracks requests per client key (IP address) in a sliding time window.
Intended for auth endpoints (login, register, password change) to mitigate
brute-force and credential-stuffing attacks. Not a substitute for a
distributed rate limiter (Redis) in multi-instance production deployments.
"""

from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock
from typing import Optional

from fastapi import HTTPException, status, Request


class RateLimiter:
    """Token-bucket / sliding-window rate limiter."""

    def __init__(self, max_requests: int = 10, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def check(self, key: str) -> Optional[float]:
        """Return ``None`` if allowed, or ``retry_after`` seconds if blocked."""
        now = time.time()
        with self._lock:
            window_start = now - self.window_seconds
            hits = [t for t in self._hits[key] if t > window_start]
            if len(hits) >= self.max_requests:
                # Retry after the oldest hit leaves the window.
                retry_after = max(0.0, self.window_seconds - (now - hits[0]))
                self._hits[key] = hits
                return retry_after
            hits.append(now)
            self._hits[key] = hits
        return None


# Auth endpoints: 10 attempts per minute per IP.
auth_rate_limiter = RateLimiter(max_requests=10, window_seconds=60)
# Anonymous demo-workspace creation: 10 new workspaces per minute per IP.
demo_rate_limiter = RateLimiter(max_requests=10, window_seconds=60)
# Expensive endpoints (upload, processing): 30 per minute.
expensive_rate_limiter = RateLimiter(max_requests=30, window_seconds=60)


def rate_limit(key: str, limiter: RateLimiter = auth_rate_limiter) -> None:
    """Dependency-style rate check. Raises 429 if over the limit.

    Disabled outside production (APP_ENV != "production") so local
    development and tests are not affected.
    """
    from app.core.config import settings

    if settings.APP_ENV != "production":
        return
    retry_after = limiter.check(key)
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(int(retry_after) + 1)},
        )


def client_ip(request: Request) -> str:
    """Best-effort client IP from request headers."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip
    return request.client.host if request.client else "unknown"
