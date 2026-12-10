"""Routing, preferred-provider, fallback-gating, and routing-mode tests."""

from __future__ import annotations

import asyncio

from ai import (
    AIRequest,
    Message,
    ModelCapability,
    ProviderConfig,
    ProviderType,
    TaskType,
)
from ai.cost_control import CostTracker
from ai.providers import ProviderRegistry
from ai.providers.mock import MockProvider
from ai.routing import Router


def _run(coro):
    return asyncio.run(coro)


def _config(provider_id: str, priority: int, free: bool = True) -> ProviderConfig:
    return ProviderConfig(
        id=provider_id,
        name=provider_id,
        type=ProviderType.MOCK,
        priority=priority,
        free_tier=free,
    )


def _request(provider: str = "", model: str = "mock-model") -> AIRequest:
    return AIRequest(
        provider=provider,
        model=model,
        messages=[Message(role="user", content="Explain acceleration.")],
        task_type=TaskType.TUTOR_EXPLANATION,
    )


class _LatencyProvider(MockProvider):
    def __init__(self, config: ProviderConfig, latency_ms: float) -> None:
        super().__init__(config)
        self._latency_ms = latency_ms

    @property
    def average_latency_ms(self) -> float:
        return self._latency_ms

    @property
    def latency_samples(self) -> int:
        return 5


class _CostProvider(MockProvider):
    def __init__(self, config: ProviderConfig, input_cost: float) -> None:
        super().__init__(config)
        self._input_cost = input_cost

    def capabilities_for(self, model: str) -> list[ModelCapability]:
        return [
            ModelCapability(
                name=model,
                cost_per_input_token=self._input_cost,
                cost_per_output_token=self._input_cost,
            )
        ]


def test_preferred_provider_is_tried_first():
    registry = ProviderRegistry()
    registry.register(MockProvider(_config("primary", 100)))
    registry.register(MockProvider(_config("preferred", 10)))
    router = Router(registry, CostTracker(), allow_fallback=False, max_fallback=0)

    response = _run(router.route(_request(provider="preferred"), TaskType.CHAT))
    assert response.error is None
    assert response.provider == "preferred"
    assert response.metadata["attempted_providers"] == ["preferred"]
    assert response.metadata["fallback_used"] is False


def test_fallback_disabled_never_calls_secondary_provider():
    registry = ProviderRegistry()
    first = MockProvider(_config("primary", 100))
    first.fail_next = True
    registry.register(first)
    registry.register(MockProvider(_config("secondary", 80)))
    router = Router(registry, CostTracker(), allow_fallback=False, max_fallback=5)

    response = _run(router.route(_request(), TaskType.CHAT))
    assert response.error is not None
    assert response.content is None
    assert response.metadata["attempted_providers"] == ["primary"]
    assert response.metadata["fallback_used"] is False


def test_fallback_enabled_uses_secondary_and_records_provenance():
    registry = ProviderRegistry()
    first = MockProvider(_config("primary", 100))
    first.fail_next = True
    registry.register(first)
    registry.register(MockProvider(_config("secondary", 80)))
    router = Router(registry, CostTracker(), allow_fallback=True, max_fallback=1)

    response = _run(router.route(_request(), TaskType.CHAT))
    assert response.error is None
    assert response.provider == "secondary"
    assert response.metadata["attempted_providers"] == ["primary", "secondary"]
    assert response.metadata["fallback_used"] is True
    assert response.metadata["fallback_from"] == "primary"


def test_max_fallback_bounds_total_attempts():
    registry = ProviderRegistry()
    for provider_id, priority in (("first", 100), ("second", 80), ("third", 60)):
        provider = MockProvider(_config(provider_id, priority))
        provider.fail_next = True
        registry.register(provider)
    router = Router(registry, CostTracker(), allow_fallback=True, max_fallback=1)

    response = _run(router.route(_request(), TaskType.CHAT))
    assert response.error is not None
    assert response.metadata["attempted_providers"] == ["first", "second"]
    assert response.metadata["fallback_used"] is True


def test_successful_primary_does_not_report_fallback():
    registry = ProviderRegistry()
    registry.register(MockProvider(_config("primary", 100)))
    registry.register(MockProvider(_config("secondary", 80)))
    router = Router(registry, CostTracker(), allow_fallback=True, max_fallback=2)

    response = _run(router.route(_request(), TaskType.CHAT))
    assert response.error is None
    assert response.provider == "primary"
    assert response.metadata["fallback_used"] is False
    assert response.metadata.get("fallback_from") is None


def test_cost_routing_prefers_explicitly_free_provider():
    registry = ProviderRegistry()
    registry.register(_CostProvider(_config("paid", 100, free=False), 0.001))
    registry.register(_CostProvider(_config("free", 10, free=True), 0.0))
    router = Router(registry, CostTracker(), routing_mode="cost")

    response = _run(router.route(_request(), TaskType.CHAT))
    assert response.error is None
    assert response.provider == "free"


def test_latency_routing_prefers_measured_fast_provider():
    registry = ProviderRegistry()
    registry.register(_LatencyProvider(_config("slow", 100), 900.0))
    registry.register(_LatencyProvider(_config("fast", 10), 80.0))
    router = Router(registry, CostTracker(), routing_mode="latency")

    response = _run(router.route(_request(), TaskType.CHAT))
    assert response.error is None
    assert response.provider == "fast"


def test_quality_routing_uses_priority_order():
    registry = ProviderRegistry()
    registry.register(MockProvider(_config("low-priority", 10)))
    registry.register(MockProvider(_config("high-priority", 100)))
    router = Router(registry, CostTracker(), routing_mode="quality")

    response = _run(router.route(_request(), TaskType.CHAT))
    assert response.error is None
    assert response.provider == "high-priority"
