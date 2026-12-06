"""In-process request and token rate limiting for free-tier providers.

Provider free tiers publish request/token limits that are usually enforced
per organisation and per minute/day. AQVERA cannot guarantee a provider's
remote limits, but it can avoid knowingly exceeding the published limits and
surface an honest, retryable error before a request is sent.

The limiter is intentionally dependency-free and process-local. Multi-worker
deployments must configure provider-side limits as well; this guard is a
courtesy control, not a distributed quota service.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class RateLimitPolicy:
    """Published or locally configured limits for one provider/model."""

    requests_per_minute: Optional[int] = None
    requests_per_day: Optional[int] = None
    tokens_per_minute: Optional[int] = None
    tokens_per_day: Optional[int] = None

    @classmethod
    def from_dict(cls, values: dict | None) -> "RateLimitPolicy":
        if not values:
            return cls()
        return cls(
            requests_per_minute=_positive_int(values.get("requests_per_minute")),
            requests_per_day=_positive_int(values.get("requests_per_day")),
            tokens_per_minute=_positive_int(values.get("tokens_per_minute")),
            tokens_per_day=_positive_int(values.get("tokens_per_day")),
        )


@dataclass
class RateLimitDecision:
    allowed: bool
    reason: Optional[str] = None
    retry_after_seconds: Optional[int] = None


class RequestRateLimiter:
    """Sliding-window limiter for requests and estimated tokens."""

    def __init__(self, policy: RateLimitPolicy) -> None:
        self.policy = policy
        self._events: deque[tuple[float, int]] = deque()

    def check(
        self,
        estimated_tokens: int = 0,
        *,
        now: Optional[float] = None,
    ) -> RateLimitDecision:
        current = time.time() if now is None else now
        self._prune(current, window_seconds=86_400)

        minute_events = [event for event in self._events if current - event[0] < 60]
        day_events = list(self._events)

        minute_requests = len(minute_events)
        day_requests = len(day_events)
        minute_tokens = sum(event[1] for event in minute_events)
        day_tokens = sum(event[1] for event in day_events)

        if (
            self.policy.requests_per_minute is not None
            and minute_requests + 1 > self.policy.requests_per_minute
        ):
            return RateLimitDecision(
                allowed=False,
                reason="Provider free-tier requests-per-minute limit reached",
                retry_after_seconds=60,
            )
        if (
            self.policy.requests_per_day is not None
            and day_requests + 1 > self.policy.requests_per_day
        ):
            return RateLimitDecision(
                allowed=False,
                reason="Provider free-tier requests-per-day limit reached",
                retry_after_seconds=_seconds_until_utc_midnight(current),
            )
        if (
            self.policy.tokens_per_minute is not None
            and minute_tokens + estimated_tokens > self.policy.tokens_per_minute
        ):
            return RateLimitDecision(
                allowed=False,
                reason="Provider free-tier tokens-per-minute limit reached",
                retry_after_seconds=60,
            )
        if (
            self.policy.tokens_per_day is not None
            and day_tokens + estimated_tokens > self.policy.tokens_per_day
        ):
            return RateLimitDecision(
                allowed=False,
                reason="Provider free-tier tokens-per-day limit reached",
                retry_after_seconds=_seconds_until_utc_midnight(current),
            )

        self._events.append((current, max(0, estimated_tokens)))
        return RateLimitDecision(allowed=True)

    def _prune(self, current: float, window_seconds: int) -> None:
        cutoff = current - window_seconds
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()


def _positive_int(value: object) -> Optional[int]:
    if value is None:
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _seconds_until_utc_midnight(current: float) -> int:
    seconds_today = int(current) % 86_400
    return max(1, 86_400 - seconds_today)


def estimate_tokens(text: str) -> int:
    """Conservative token estimate used before a request is sent."""
    if not text:
        return 0
    return max(1, len(text) // 4)
