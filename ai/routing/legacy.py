"""Task-to-model routing with fallback, circuit breaker, and cost control.

Routes AI requests to providers based on task compatibility, cost, latency,
availability, and budget. Implements fallback chains and circuit breakers.
"""

from __future__ import annotations

import os
from dataclasses import replace
from typing import Optional

from ai import (
    AIError,
    AIErrorCategory,
    AIRequest,
    AIResponse,
    AIUsage,
    TaskType,
)
from ai.cost_control import CostTracker, estimate_cost
from ai.providers.base import AIProvider, ProviderRegistry


class Router:
    """Selects providers for AI tasks and manages fallback."""

    def __init__(
        self,
        registry: ProviderRegistry,
        cost_tracker: CostTracker,
        max_fallback: int = 3,
        allow_fallback: bool = True,
        routing_mode: Optional[str] = None,
    ) -> None:
        self.registry = registry
        self.cost_tracker = cost_tracker
        self.allow_fallback = allow_fallback
        # In the product runtime this is wired from AQVERA_AI_FALLBACK_ENABLED.
        # Hand-built routers keep the historical behaviour for unit tests.
        self.max_fallback = max(0, max_fallback) if allow_fallback else 0
        self.routing_mode = (
            routing_mode or os.getenv("AQVERA_AI_ROUTING_MODE", "quality")
        ).lower()

    async def route(
        self,
        request: AIRequest,
        task_type: TaskType,
        user_id: Optional[str] = None,
        preferred_provider: Optional[str] = None,
    ) -> AIResponse:
        """Route a request to the best available provider, with fallback.

        Returns the first successful response. If all providers fail or are
        unavailable, returns an AIResponse with an error and no content.
        """
        candidates = self._candidates(
            task_type,
            preferred_provider
            or (
                request.provider
                if request.provider and request.provider not in {"", "auto"}
                else None
            ),
        )

        last_error: Optional[AIError] = None
        attempts = 0
        attempted: list[str] = []
        max_attempts = 1 + self.max_fallback

        for provider in candidates:
            if attempts >= max_attempts:
                break
            attempts += 1
            attempted.append(provider.config.id)

            # Resolve the provider-specific model before any call. A request
            # may arrive with another provider's model id (or "auto").
            resolved_model = provider.resolve_model(request.model)
            if not resolved_model:
                last_error = AIError(
                    category=AIErrorCategory.UNSUPPORTED_CAPABILITY,
                    message=f"Provider {provider.config.id} has no active model for this task",
                    retryable=False,
                )
                continue
            provider_request = replace(request, model=resolved_model)

            # Budget check before any paid request.
            estimated = self._estimate(provider, task_type, resolved_model)
            allowed, reason = self.cost_tracker.check_budget(
                provider.config.id,
                resolved_model,
                task_type,
                estimated,
                user_id,
            )
            if not allowed:
                last_error = AIError(
                    category=AIErrorCategory.PROVIDER_UNAVAILABLE,
                    message=reason or "Budget exhausted",
                    retryable=False,
                )
                continue

            response = await provider.complete(provider_request)
            # Record usage via provider's own tracker (keeps per-provider metrics).
            # The caller may also record via CostRecord; avoid double counting.

            if response.error is None:
                response.metadata.setdefault("attempted_providers", list(attempted))
                response.metadata.setdefault("fallback_used", len(attempted) > 1)
                if len(attempted) > 1:
                    response.metadata.setdefault("fallback_from", attempted[0])
                return response

            last_error = response.error
            # Circuit-break non-retryable errors immediately; retryable errors fall through.
            if response.error.category in (
                AIErrorCategory.INVALID_REQUEST,
                AIErrorCategory.UNSUPPORTED_CAPABILITY,
            ):
                continue
            # For retryable errors, try the next provider as fallback.

        # All attempts failed or no providers available.
        return AIResponse(
            content=None,
            structured_output=None,
            usage=AIUsage(),
            cost_estimate=None,
            latency_ms=0,
            provider=request.provider or "none",
            model=request.model,
            finish_reason=None,
            error=last_error
            or AIError(
                category=AIErrorCategory.PROVIDER_UNAVAILABLE,
                message="No provider available for task",
                retryable=False,
            ),
            metadata={
                "attempted_providers": attempted,
                "fallback_used": len(attempted) > 1,
                "fallback_from": attempted[0] if attempted else None,
            },
        )

    def _candidates(
        self,
        task_type: TaskType,
        preferred_provider: Optional[str],
    ) -> list[AIProvider]:
        eligible = self.registry.find_for_task(task_type)
        eligible = sorted(
            eligible,
            key=lambda provider: self._ranking_key(provider, task_type),
        )
        if preferred_provider:
            pref = self.registry.get(preferred_provider)
            if pref is not None and pref.supports_task(task_type):
                eligible.remove(pref)
                eligible.insert(0, pref)
        return eligible

    def _ranking_key(self, provider: AIProvider, task_type: TaskType) -> tuple:
        priority = provider.config.priority
        if self.routing_mode == "cost":
            model = provider.resolve_model("auto") or ""
            free = self._estimate(provider, task_type, model) == 0.0
            return (0 if free else 1, -priority)
        if self.routing_mode == "latency":
            samples = provider.latency_samples
            return (0 if samples else 1, provider.average_latency_ms, -priority)
        return (-priority,)

    def _estimate(
        self,
        provider: AIProvider,
        task_type: TaskType,
        model: str,
    ) -> float:
        """Estimate cost before a request.

        Free-tier models must explicitly report zero input and output costs.
        Anything else is treated as potentially paid so a zero-dollar budget
        prevents an accidental paid call.
        """
        for capability in provider.capabilities_for(model):
            input_cost = capability.cost_per_input_token
            output_cost = capability.cost_per_output_token
            if input_cost == 0.0 and output_cost == 0.0:
                return 0.0
        return 0.01
