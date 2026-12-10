"""Per-request AI accounting, student budgets, and latency summaries.

Usage is persisted per request so daily/monthly limits survive process
restarts. Free-tier calls are recorded with zero estimated cost; paid calls
are blocked by the runtime's zero-dollar ceiling and by these student budgets.

Secrets are never written to usage rows.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.academic import AIUsageEvent


@dataclass
class BudgetConfig:
    daily_usd: float
    monthly_usd: float
    max_input_tokens: int
    max_output_tokens: int
    max_fallbacks: int
    requests_per_minute: int

    @property
    def paid_spend_allowed(self) -> bool:
        return self.daily_usd > 0 or self.monthly_usd > 0


@dataclass
class BudgetDecision:
    allowed: bool
    reason: Optional[str] = None
    code: Optional[str] = None
    spent_today_usd: float = 0.0
    spent_month_usd: float = 0.0


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def budget_config() -> BudgetConfig:
    return BudgetConfig(
        daily_usd=_env_float("AQVERA_AI_STUDENT_DAILY_BUDGET_USD", 0.0),
        monthly_usd=_env_float("AQVERA_AI_STUDENT_MONTHLY_BUDGET_USD", 0.0),
        max_input_tokens=max(256, _env_int("AQVERA_AI_MAX_INPUT_TOKENS", 12_000)),
        max_output_tokens=max(64, _env_int("AQVERA_AI_MAX_OUTPUT_TOKENS", 1_200)),
        max_fallbacks=max(0, _env_int("AQVERA_AI_MAX_FALLBACKS", 0)),
        requests_per_minute=max(1, _env_int("AQVERA_AI_REQUESTS_PER_MINUTE", 30)),
    )


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // 4)


def estimate_messages_tokens(messages: list) -> int:
    total = 0
    for message in messages:
        content = getattr(message, "content", "") or ""
        total += estimate_tokens(content) + 4
    return total


def _now() -> datetime:
    # Store naive UTC to keep SQLite and PostgreSQL comparisons consistent.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _sum_spend(db: Session, user_id: int, since: datetime) -> float:
    total = (
        db.query(func.coalesce(func.sum(AIUsageEvent.estimated_cost_usd), 0.0))
        .filter(
            AIUsageEvent.user_id == user_id,
            AIUsageEvent.created_at >= since,
        )
        .scalar()
    )
    return float(total or 0.0)


def check_budget(
    db: Session,
    *,
    user_id: int,
    input_tokens: int,
    output_tokens: int,
    estimated_cost_usd: float = 0.0,
) -> BudgetDecision:
    config = budget_config()

    # NOTE on concurrency: this SQLite deployment does not support row-level
    # locks (FOR UPDATE is not available in the bundled SQLite build), and AQVERA
    # deliberately avoids introducing shared infrastructure such as Redis.
    # Per-user quota decisions are therefore serialized by the application
    # ingress (single worker / API gateway rate limit) in production. The
    # request_id UNIQUE constraint on ai_usage_events makes record_usage
    # idempotent, so retries of the same request are never double-counted.
    # For multi-worker deployments, a shared advisory lock is required before
    # enabling paid traffic.
    if input_tokens > config.max_input_tokens:
        return BudgetDecision(
            allowed=False,
            code="input_token_limit",
            reason=(
                f"This request would send approximately {input_tokens} input tokens; "
                f"the per-request limit is {config.max_input_tokens}."
            ),
        )
    if output_tokens > config.max_output_tokens:
        return BudgetDecision(
            allowed=False,
            code="output_token_limit",
            reason=(
                f"The requested output limit ({output_tokens} tokens) exceeds the "
                f"per-request limit of {config.max_output_tokens}."
            ),
        )

    now = _now()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = day_start.replace(day=1)
    spent_today = _sum_spend(db, user_id, day_start)
    spent_month = _sum_spend(db, user_id, month_start)

    if config.daily_usd > 0 and spent_today + estimated_cost_usd > config.daily_usd:
        return BudgetDecision(
            allowed=False,
            code="daily_budget_exceeded",
            reason="The student's daily AI budget has been reached.",
            spent_today_usd=spent_today,
            spent_month_usd=spent_month,
        )
    if config.monthly_usd > 0 and spent_month + estimated_cost_usd > config.monthly_usd:
        return BudgetDecision(
            allowed=False,
            code="monthly_budget_exceeded",
            reason="The student's monthly AI budget has been reached.",
            spent_today_usd=spent_today,
            spent_month_usd=spent_month,
        )
    if not config.paid_spend_allowed and estimated_cost_usd > 0:
        return BudgetDecision(
            allowed=False,
            code="paid_provider_blocked",
            reason=(
                "No paid AI budget is approved. AQVERA will not silently move a "
                "student to a paid provider."
            ),
            spent_today_usd=spent_today,
            spent_month_usd=spent_month,
        )

    minute_ago = now - timedelta(minutes=1)
    recent = (
        db.query(func.count(AIUsageEvent.id))
        .filter(
            AIUsageEvent.user_id == user_id,
            AIUsageEvent.created_at >= minute_ago,
        )
        .scalar()
    )
    if int(recent or 0) >= config.requests_per_minute:
        return BudgetDecision(
            allowed=False,
            code="rate_limited",
            reason="Too many AI requests in the last minute. Please wait briefly.",
            spent_today_usd=spent_today,
            spent_month_usd=spent_month,
        )

    return BudgetDecision(
        allowed=True,
        spent_today_usd=spent_today,
        spent_month_usd=spent_month,
    )


def record_usage(
    db: Session,
    *,
    request_id: str,
    user_id: int,
    provider: str,
    model: str,
    task_type: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cached_input_tokens: int = 0,
    total_tokens: Optional[int] = None,
    retrieval_tokens: int = 0,
    estimated_cost_usd: float = 0.0,
    first_token_latency_ms: Optional[int] = None,
    total_latency_ms: int = 0,
    success: bool = True,
    fallback_used: bool = False,
    fallback_from: Optional[str] = None,
    error_category: Optional[str] = None,
    metadata: Optional[dict] = None,
) -> AIUsageEvent:
    existing = (
        db.query(AIUsageEvent)
        .filter(AIUsageEvent.request_id == request_id)
        .first()
    )
    if existing is not None:
        return existing
    event = AIUsageEvent(
        request_id=request_id,
        user_id=user_id,
        provider=provider[:64],
        model=model[:191],
        task_type=task_type[:64],
        input_tokens=max(0, input_tokens),
        output_tokens=max(0, output_tokens),
        cached_input_tokens=max(0, cached_input_tokens),
        total_tokens=max(0, total_tokens if total_tokens is not None else input_tokens + output_tokens),
        retrieval_tokens=max(0, retrieval_tokens),
        estimated_cost_usd=max(0.0, estimated_cost_usd),
        first_token_latency_ms=first_token_latency_ms,
        total_latency_ms=max(0, total_latency_ms),
        success=success,
        fallback_used=fallback_used,
        fallback_from=fallback_from,
        error_category=error_category,
        metadata_json=metadata,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def _percentile(values: list[int], fraction: float) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    index = int(fraction * (len(ordered) - 1))
    return float(ordered[index])


def usage_summary(db: Session, user_id: int, days: int = 30) -> dict:
    since = _now() - timedelta(days=max(1, days))
    events = (
        db.query(AIUsageEvent)
        .filter(
            AIUsageEvent.user_id == user_id,
            AIUsageEvent.created_at >= since,
        )
        .order_by(AIUsageEvent.id.desc())
        .all()
    )
    total_latencies = [event.total_latency_ms for event in events if event.total_latency_ms]
    first_token_latencies = [
        event.first_token_latency_ms
        for event in events
        if event.first_token_latency_ms is not None
    ]
    return {
        "window_days": days,
        "requests": len(events),
        "successful_requests": sum(1 for event in events if event.success),
        "failed_requests": sum(1 for event in events if not event.success),
        "fallback_requests": sum(1 for event in events if event.fallback_used),
        "input_tokens": sum(event.input_tokens for event in events),
        "output_tokens": sum(event.output_tokens for event in events),
        "cached_input_tokens": sum(event.cached_input_tokens for event in events),
        "retrieval_tokens": sum(event.retrieval_tokens for event in events),
        "estimated_cost_usd": round(
            sum(event.estimated_cost_usd for event in events), 6
        ),
        "latency_ms": {
            "p50_total": _percentile(total_latencies, 0.50),
            "p95_total": _percentile(total_latencies, 0.95),
            "p50_first_token": _percentile(first_token_latencies, 0.50),
            "p95_first_token": _percentile(first_token_latencies, 0.95),
            "first_token_samples": len(first_token_latencies),
            "sample_size": len(total_latencies),
        },
        "budgets": {
            "daily_usd": budget_config().daily_usd,
            "monthly_usd": budget_config().monthly_usd,
            "max_input_tokens": budget_config().max_input_tokens,
            "max_output_tokens": budget_config().max_output_tokens,
            "max_fallbacks": budget_config().max_fallbacks,
            "requests_per_minute": budget_config().requests_per_minute,
        },
        "recent": [
            {
                "request_id": event.request_id,
                "provider": event.provider,
                "model": event.model,
                "task_type": event.task_type,
                "success": event.success,
                "input_tokens": event.input_tokens,
                "output_tokens": event.output_tokens,
                "cached_input_tokens": event.cached_input_tokens,
                "retrieval_tokens": event.retrieval_tokens,
                "estimated_cost_usd": event.estimated_cost_usd,
                "total_latency_ms": event.total_latency_ms,
                "first_token_latency_ms": event.first_token_latency_ms,
                "fallback_used": event.fallback_used,
                "created_at": event.created_at.isoformat() if event.created_at else None,
            }
            for event in events[:20]
        ],
    }
