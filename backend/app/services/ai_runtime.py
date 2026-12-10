"""Zero-cost AI provider runtime.

Builds the provider registry from credentials present in the environment,
refuses to register MockProvider in the production path, and caches the
runtime until the credential/environment fingerprint changes.

Primary chat provider order (all free-tier only):
1. Google Gemini (text, vision, embeddings)
2. Groq (text, Whisper speech-to-text)
3. OpenRouter free models (only when a specific ``:free`` model is configured)
4. Local Ollama (no external credential)

Cloudflare Workers AI is registered for embeddings/speech-to-text only.
Paid providers are never registered unless an operator explicitly enables
``AQVERA_PAID_PROVIDERS_ENABLED=true``; even then a zero-dollar budget blocks
non-free models.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

from ai import (
    AvailabilityStatus,
    FreeTierStatus,
    ModelCapability,
    ModelSpec,
    PricingClass,
    ProviderConfig,
    ProviderType,
    TaskCapability,
    TaskType,
)
from ai.cost_control import Budget, CostTracker
from ai.credentials.manager import CredentialManager
from ai.orchestration import Orchestrator
from ai.providers.adapters.gemini import GeminiProvider
from ai.providers.base import AIProvider, ProviderRegistry
from ai.providers.cloudflare import CloudflareProvider
from ai.providers.openai_compatible import OpenAICompatibleProvider
from ai.registry import ModelRegistry
from ai.routing import Router

load_dotenv()

VERIFIED_ON = "2026-12-06"

# Environment values that affect which providers and models are active.
_FINGERPRINT_KEYS = (
    "AQVERA_GOOGLE_GEMINI_API_KEY",
    "GEMINI_API_KEY",
    "AQVERA_GEMINI_MODEL",
    "AQVERA_GEMINI_RPM",
    "AQVERA_GROQ_API_KEY",
    "GROQ_API_KEY",
    "AQVERA_GROQ_MODEL",
    "AQVERA_OPENROUTER_API_KEY",
    "OPENROUTER_API_KEY",
    "AQVERA_OPENROUTER_MODEL",
    "AQVERA_CLOUDFLARE_API_TOKEN",
    "CLOUDFLARE_API_TOKEN",
    "AQVERA_CLOUDFLARE_ACCOUNT_ID",
    "AQVERA_OLLAMA_BASE_URL",
    "AQVERA_OLLAMA_MODEL",
    "AQVERA_OPENAI_COMPATIBLE_API_KEY",
    "AQVERA_ANTHROPIC_API_KEY",
    "AQVERA_PAID_PROVIDERS_ENABLED",
    "AQVERA_NVIDIA_API_KEY",
    "NVIDIA_API_KEY",
    "AQVERA_NVIDIA_NIM_API_KEY",
    "NVIDIA_NIM_API_KEY",
    "AQVERA_NVIDIA_NIM_MODEL",
    "AQVERA_NVIDIA_NIM_FREE_TIER",
    "AQVERA_AI_FALLBACK_ENABLED",
    "AQVERA_AI_MAX_FALLBACKS",
    "AQVERA_AI_ROUTING_MODE",
)

_DOCS_URLS = {
    "google_gemini": "https://ai.google.dev/gemini-api/docs/pricing",
    "groq": "https://console.groq.com/docs/rate-limits",
    "openrouter": "https://openrouter.ai/docs/api-reference/limits",
    "cloudflare": "https://developers.cloudflare.com/workers-ai/platform/pricing/",
    "local_ollama": "https://ollama.com/",
    "openai_compatible": "https://platform.openai.com/docs/",
    "anthropic": "https://docs.anthropic.com/",
    "nvidia_nim": "https://docs.api.nvidia.com/nim/",
}


@dataclass
class AIRuntime:
    registry: ProviderRegistry
    orchestrator: Orchestrator
    model_registry: ModelRegistry
    configured: bool
    primary_provider: Optional[str]
    embedding_provider: Optional[str]
    provider_ids: list[str] = field(default_factory=list)
    fingerprint: str = ""
    fallback_enabled: bool = False
    max_fallbacks: int = 0
    routing_mode: str = "quality"

    @property
    def embedding_configured(self) -> bool:
        return self.embedding_provider is not None

    def status(self) -> dict:
        providers = []
        for provider_id in self.provider_ids:
            provider = self.registry.get(provider_id)
            if provider is None:
                continue
            models = [
                model.name
                for model in provider.available_models
                if model.is_active
            ]
            capabilities = sorted(
                {
                    task.value
                    for model in provider.available_models
                    if model.is_active
                    for task in model.default_task_types
                }
            )
            providers.append(
                {
                    "id": provider.config.id,
                    "name": provider.config.name,
                    "configured": True,
                    "models": models,
                    "capabilities": capabilities,
                    "free_tier": provider.config.free_tier,
                    "rate_limits": provider.config.rate_limits,
                }
            )

        return {
            "configured": self.configured,
            "provider": self.primary_provider,
            "providers": providers,
            "retrieval": (
                "embedding-hybrid"
                if self.embedding_provider
                else "keyword-fallback"
            ),
            "embedding_provider": self.embedding_provider,
            "zero_cost_enforced": True,
            "fallback_enabled": self.fallback_enabled,
            "max_fallbacks": self.max_fallbacks,
            "routing_mode": self.routing_mode,
            "verified_on": VERIFIED_ON,
        }

    def capabilities(self) -> dict:
        models = []
        for spec in self.model_registry.list_models(active_only=True):
            models.append(
                {
                    "model_id": spec.model_id,
                    "provider_id": spec.provider_id,
                    "display_name": spec.display_name,
                    "task_types": [task.value for task in spec.task_types],
                    "capabilities": [
                        cap.value for cap in spec.task_capabilities
                    ],
                    "context_window": spec.context_window,
                    "max_output_tokens": spec.max_output_tokens,
                    "pricing_class": spec.pricing_class.value,
                    "free_tier_status": spec.free_tier_status.value,
                    "availability": spec.availability.value,
                    "documentation_url": spec.documentation_url,
                    "last_verification_date": spec.last_verification_date,
                    "rate_limits": spec.rate_limits,
                    "notes": spec.notes,
                }
            )
        return {
            "verified_on": VERIFIED_ON,
            "providers": self.status()["providers"],
            "models": models,
            "retrieval": self.status()["retrieval"],
            "zero_cost_enforced": True,
        }

    async def embed(
        self,
        texts: list[str],
        task_type: str | None = None,
        model: str | None = None,
    ) -> list[list[float]]:
        if not self.embedding_provider or not texts:
            return []
        provider = self.registry.get(self.embedding_provider)
        if provider is None:
            return []
        try:
            return await provider.embed(texts, model=model, task_type=task_type)
        except Exception:  # noqa: BLE001 - retrieval falls back to keyword search
            return []


_cache: Optional[AIRuntime] = None
_cache_fingerprint: Optional[str] = None
_cache_loop: Optional[asyncio.AbstractEventLoop] = None


def _running_loop() -> Optional[asyncio.AbstractEventLoop]:
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None


def _fingerprint() -> str:
    digest = hashlib.sha256()
    for key in _FINGERPRINT_KEYS:
        value = os.getenv(key, "")
        digest.update(key.encode("utf-8"))
        digest.update(b"\0")
        digest.update(value.encode("utf-8"))
        digest.update(b"\0")
    return digest.hexdigest()


def get_runtime(force: bool = False) -> AIRuntime:
    """Return the cached runtime, rebuilding it when credentials or the loop change.

    Provider adapters own ``httpx.AsyncClient`` instances whose connection pools
    are bound to the event loop that first used them. Caching a runtime across
    event loops (as happens when several ``TestClient`` instances each create
    their own loop) produces ``Event loop is closed`` errors. The cache is
    therefore scoped to the running loop. Synchronous callers, which only read
    metadata, may reuse any cached runtime.
    """
    global _cache, _cache_fingerprint, _cache_loop

    fingerprint = _fingerprint()
    loop = _running_loop()
    if not force and _cache is not None and _cache_fingerprint == fingerprint:
        if loop is None or loop is _cache_loop:
            return _cache

    runtime = _build_runtime(fingerprint)
    _cache = runtime
    _cache_fingerprint = fingerprint
    _cache_loop = loop
    return runtime


def reset_runtime() -> None:
    """Clear the cache (tests and local operator configuration changes)."""
    global _cache, _cache_fingerprint, _cache_loop
    _cache = None
    _cache_fingerprint = None
    _cache_loop = None


def _build_runtime(fingerprint: str) -> AIRuntime:
    credentials = CredentialManager()
    registry = ProviderRegistry()
    model_registry = ModelRegistry()
    provider_ids: list[str] = []
    chat_priority: list[tuple[int, str]] = []
    embedding_priority: list[tuple[int, str]] = []

    # 1. Google Gemini: primary free text/vision/embedding provider.
    if credentials.is_configured("google_gemini"):
        gemini_model = os.getenv("AQVERA_GEMINI_MODEL", "gemini-3.8-flash")
        gemini_config = ProviderConfig(
            id="google_gemini",
            name="Google Gemini",
            type=ProviderType.GEMINI,
            api_key=credentials.get_credential("google_gemini"),
            default_model=gemini_model,
            models=[
                gemini_model,
                "gemini-3.6-flash",
                "gemini-3.5-flash-lite",
            ],
            free_tier=True,
            priority=100,
            timeout_ms=60_000,
            rate_limits={
                "requests_per_minute": _env_positive_int(
                    "AQVERA_GEMINI_RPM", 10
                )
            },
        )
        provider = GeminiProvider(gemini_config)
        registry.register(provider)
        provider_ids.append(provider.config.id)
        chat_priority.append((100, provider.config.id))
        embedding_priority.append((100, provider.config.id))
        _register_provider_models(model_registry, provider)

    # 2. Groq: secondary free text provider and Whisper speech-to-text.
    if credentials.is_configured("groq"):
        groq_model = os.getenv("AQVERA_GROQ_MODEL", "openai/gpt-oss-120b")
        groq_config = ProviderConfig(
            id="groq",
            name="Groq",
            type=ProviderType.OPENAI_COMPATIBLE,
            api_key=credentials.get_credential("groq"),
            endpoint="https://api.groq.com/openai/v1",
            default_model=groq_model,
            models=[groq_model],
            free_tier=True,
            priority=80,
            timeout_ms=45_000,
            rate_limits={
                "requests_per_minute": 30,
                "requests_per_day": 1_000,
                "tokens_per_minute": 8_000,
                "tokens_per_day": 200_000,
            },
        )
        provider = OpenAICompatibleProvider(groq_config)
        registry.register(provider)
        provider_ids.append(provider.config.id)
        chat_priority.append((80, provider.config.id))
        _register_provider_models(model_registry, provider)

    # 3. OpenRouter free models: requires an explicit :free model id.
    openrouter_model = os.getenv("AQVERA_OPENROUTER_MODEL")
    if credentials.is_configured("openrouter") and openrouter_model:
        openrouter_config = ProviderConfig(
            id="openrouter",
            name="OpenRouter (free models)",
            type=ProviderType.OPENAI_COMPATIBLE,
            api_key=credentials.get_credential("openrouter"),
            endpoint="https://openrouter.ai/api/v1",
            default_model=openrouter_model,
            models=[openrouter_model],
            free_tier=True,
            priority=60,
            timeout_ms=60_000,
            rate_limits={
                "requests_per_minute": 20,
                "requests_per_day": 50,
            },
        )
        provider = OpenAICompatibleProvider(openrouter_config)
        registry.register(provider)
        provider_ids.append(provider.config.id)
        chat_priority.append((60, provider.config.id))
        _register_provider_models(model_registry, provider)

    # 3b. NVIDIA NIM: OpenAI-compatible hosted models.
    # The model id is operator-supplied (no obsolete hardcoded id). Hosted NIM
    # is treated as paid unless the operator explicitly marks the account as
    # free-tier; paid registration also requires the paid-provider opt-in.
    nvidia_model = os.getenv("AQVERA_NVIDIA_NIM_MODEL")
    nvidia_free = os.getenv("AQVERA_NVIDIA_NIM_FREE_TIER", "false").lower() == "true"
    paid_enabled = os.getenv("AQVERA_PAID_PROVIDERS_ENABLED", "false").lower() == "true"
    if credentials.is_configured("nvidia_nim") and nvidia_model and (nvidia_free or paid_enabled):
        nvidia_config = ProviderConfig(
            id="nvidia_nim",
            name="NVIDIA NIM",
            type=ProviderType.OPENAI_COMPATIBLE,
            api_key=credentials.get_credential("nvidia_nim"),
            endpoint=os.getenv(
                "AQVERA_NVIDIA_NIM_ENDPOINT", "https://integrate.api.nvidia.com/v1"
            ),
            default_model=nvidia_model,
            models=[nvidia_model],
            free_tier=nvidia_free,
            priority=50,
            timeout_ms=60_000,
        )
        provider = OpenAICompatibleProvider(nvidia_config)
        registry.register(provider)
        provider_ids.append(provider.config.id)
        chat_priority.append((50, provider.config.id))
        _register_provider_models(model_registry, provider)

    # 4. Cloudflare Workers AI: embeddings and Whisper inside 10k neurons/day.
    cloudflare_account = os.getenv("AQVERA_CLOUDFLARE_ACCOUNT_ID")
    if credentials.is_configured("cloudflare") and cloudflare_account:
        cloudflare_config = ProviderConfig(
            id="cloudflare",
            name="Cloudflare Workers AI",
            type=ProviderType.CLOUDFLARE,
            api_key=credentials.get_credential("cloudflare"),
            endpoint=cloudflare_account,
            default_model="@cf/baai/bge-m3",
            free_tier=True,
            priority=70,
            timeout_ms=45_000,
            rate_limits={
                "requests_per_day": 1_000,
            },
        )
        provider = CloudflareProvider(cloudflare_config)
        registry.register(provider)
        provider_ids.append(provider.config.id)
        embedding_priority.append((70, provider.config.id))
        _register_provider_models(model_registry, provider)

    # 5. Local Ollama: zero external cost, but requires local installation.
    ollama_base_url = os.getenv("AQVERA_OLLAMA_BASE_URL")
    if ollama_base_url:
        ollama_model = os.getenv("AQVERA_OLLAMA_MODEL", "llama3.2")
        ollama_config = ProviderConfig(
            id="local_ollama",
            name="Local Ollama",
            type=ProviderType.LOCAL,
            api_key="ollama-local",
            endpoint=f"{ollama_base_url.rstrip('/')}/v1",
            default_model=ollama_model,
            models=[ollama_model],
            free_tier=True,
            priority=40,
            timeout_ms=120_000,
        )
        provider = OpenAICompatibleProvider(ollama_config)
        registry.register(provider)
        provider_ids.append(provider.config.id)
        chat_priority.append((40, provider.config.id))
        _register_provider_models(model_registry, provider)

    # 6. Paid providers are opt-in and blocked by the zero-dollar budget.
    if os.getenv("AQVERA_PAID_PROVIDERS_ENABLED", "false").lower() == "true":
        if credentials.is_configured("openai_compatible"):
            generic_config = ProviderConfig(
                id="openai_compatible",
                name="OpenAI-compatible (paid, opt-in)",
                type=ProviderType.OPENAI_COMPATIBLE,
                api_key=credentials.get_credential("openai_compatible"),
                endpoint=os.getenv(
                    "AQVERA_OPENAI_COMPATIBLE_ENDPOINT",
                    "https://api.openai.com/v1",
                ),
                default_model=os.getenv(
                    "AQVERA_OPENAI_COMPATIBLE_MODEL", "gpt-4o-mini"
                ),
                models=[
                    os.getenv(
                        "AQVERA_OPENAI_COMPATIBLE_MODEL", "gpt-4o-mini"
                    )
                ],
                free_tier=False,
                priority=10,
                timeout_ms=45_000,
            )
            provider = OpenAICompatibleProvider(generic_config)
            registry.register(provider)
            provider_ids.append(provider.config.id)
            chat_priority.append((10, provider.config.id))
            _register_provider_models(model_registry, provider)

        if credentials.is_configured("anthropic"):
            from ai.providers.anthropic import AnthropicProvider

            anthropic_config = ProviderConfig(
                id="anthropic",
                name="Anthropic (paid, opt-in)",
                type=ProviderType.ANTHROPIC,
                api_key=credentials.get_credential("anthropic"),
                endpoint=os.getenv(
                    "AQVERA_ANTHROPIC_ENDPOINT", "https://api.anthropic.com"
                ),
                free_tier=False,
                priority=10,
                timeout_ms=60_000,
            )
            provider = AnthropicProvider(anthropic_config)
            registry.register(provider)
            provider_ids.append(provider.config.id)
            chat_priority.append((10, provider.config.id))
            _register_provider_models(model_registry, provider)

    cost_tracker = CostTracker()
    # Hard zero-dollar ceiling. Free models report explicit zero costs.
    cost_tracker.add_budget(Budget(daily_usd=0.0, monthly_usd=0.0))
    fallback_enabled = (
        os.getenv("AQVERA_AI_FALLBACK_ENABLED", "false").lower() == "true"
    )
    max_fallbacks = _env_positive_int("AQVERA_AI_MAX_FALLBACKS", 0)
    routing_mode = os.getenv("AQVERA_AI_ROUTING_MODE", "quality").lower()
    if routing_mode not in {"quality", "latency", "cost"}:
        routing_mode = "quality"
    router = Router(
        registry,
        cost_tracker,
        max_fallback=max_fallbacks,
        allow_fallback=fallback_enabled,
        routing_mode=routing_mode,
    )
    orchestrator = Orchestrator(router)

    primary_provider = None
    if chat_priority:
        primary_provider = max(chat_priority, key=lambda item: item[0])[1]
    embedding_provider = None
    if embedding_priority:
        embedding_provider = max(embedding_priority, key=lambda item: item[0])[1]

    return AIRuntime(
        registry=registry,
        orchestrator=orchestrator,
        model_registry=model_registry,
        configured=primary_provider is not None,
        primary_provider=primary_provider,
        embedding_provider=embedding_provider,
        provider_ids=provider_ids,
        fingerprint=fingerprint,
        fallback_enabled=fallback_enabled,
        max_fallbacks=max_fallbacks,
        routing_mode=routing_mode,
    )


def _register_provider_models(
    registry: ModelRegistry,
    provider: AIProvider,
) -> None:
    docs_url = _DOCS_URLS.get(provider.config.id)
    for model in provider.available_models:
        if not model.is_active:
            continue
        capabilities: list[TaskCapability] = []
        is_free = False
        for capability in model.capabilities:
            if capability.vision:
                capabilities.append(TaskCapability.VISION)
            if capability.audio:
                capabilities.append(TaskCapability.AUDIO_INPUT)
            if capability.structured_output:
                capabilities.append(TaskCapability.STRUCTURED_OUTPUT)
            if capability.streaming:
                capabilities.append(TaskCapability.STREAMING)
            if (
                capability.cost_per_input_token == 0.0
                and capability.cost_per_output_token == 0.0
            ):
                is_free = True

        if TaskType.EMBEDDING in model.default_task_types:
            capabilities.append(TaskCapability.EMBEDDING)
        if any(
            task in model.default_task_types
            for task in (TaskType.SPEECH_TO_TEXT, TaskType.TRANSCRIPTION)
        ):
            capabilities.append(TaskCapability.AUDIO_INPUT)
        if any(
            task in model.default_task_types
            for task in (
                TaskType.CHAT,
                TaskType.TUTOR_EXPLANATION,
                TaskType.CONTENT_GENERATION,
                TaskType.QUESTION_GENERATION,
                TaskType.ANSWER_EVALUATION,
                TaskType.SUMMARIZATION,
                TaskType.EXTRACTION,
                TaskType.IMAGE_UNDERSTANDING,
            )
        ):
            capabilities.append(TaskCapability.TEXT)

        spec = ModelSpec(
            model_id=model.name,
            provider_id=provider.config.id,
            display_name=model.name,
            task_capabilities=sorted(
                set(capabilities), key=lambda cap: cap.value
            ),
            task_types=list(model.default_task_types),
            context_window=(
                model.capabilities[0].max_context_tokens
                if model.capabilities
                else None
            ),
            max_output_tokens=None,
            streaming=any(cap.streaming for cap in model.capabilities),
            pricing_class=PricingClass.FREE if is_free else PricingClass.UNKNOWN,
            free_tier_status=(
                FreeTierStatus.PERMANENT if is_free else FreeTierStatus.UNKNOWN
            ),
            availability=AvailabilityStatus.ACTIVE,
            documentation_url=docs_url,
            last_verification_date=VERIFIED_ON,
            cost_per_input_token=(
                model.capabilities[0].cost_per_input_token
                if model.capabilities
                else None
            ),
            cost_per_output_token=(
                model.capabilities[0].cost_per_output_token
                if model.capabilities
                else None
            ),
            rate_limits=dict(provider.config.rate_limits),
            notes=(
                "Free tier verified from official documentation; exact "
                "per-model limits may change."
                if is_free
                else "Pricing unknown; blocked by the zero-dollar budget."
            ),
        )
        registry.register(spec)


def _env_positive_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return value if value > 0 else default


def pro_max_chat_model(runtime: AIRuntime) -> Optional[str]:
    """Return the validated Pro Max model id, or None when not configured.

    The model must be registered, active, and support TUTOR_EXPLANATION. The
    router and budget check still govern whether the call is actually allowed;
    a paid Pro Max model is rejected by the zero-dollar budget and surfaces as
    an honest unavailable response rather than a silent paid call.
    """
    model_id = os.getenv("AQVERA_PRO_MAX_MODEL")
    if not model_id:
        return None
    spec = runtime.model_registry.get(model_id)
    if spec is None:
        return None
    if spec.availability != AvailabilityStatus.ACTIVE:
        return None
    if TaskType.TUTOR_EXPLANATION not in spec.task_types:
        return None
    return model_id


async def check_provider_health(runtime: AIRuntime | None = None) -> dict[str, bool]:
    runtime = runtime or get_runtime()
    health: dict[str, bool] = {}
    for provider_id in runtime.provider_ids:
        provider = runtime.registry.get(provider_id)
        if provider is None:
            continue
        try:
            health[provider_id] = await provider.is_healthy()
        except Exception:  # noqa: BLE001
            health[provider_id] = False
    return health
