"""Cloudflare Workers AI provider adapter (embeddings, speech-to-text).

Cloudflare Workers AI exposes an account-scoped REST endpoint. The free
allocation is 10,000 Neurons per day; operations fail once the allocation is
exhausted, so AQVERA only uses the small embedding/Whisper models and never
assumes an automatic paid upgrade.

NOT CONFIGURED unless an API token and account id are present.
"""

from __future__ import annotations

import os
from typing import Any

import httpx

from ai import (
    AIError,
    AIErrorCategory,
    AIRequest,
    AIResponse,
    AIUsage,
    ModelCapability,
    ModelConfig,
    ProviderConfig,
    ProviderType,
    TaskType,
)
from ai.providers.base import AIProvider

CLOUDFLARE_API_BASE = "https://api.cloudflare.com/client/v4"

CLOUDFLARE_MODELS = {
    "@cf/baai/bge-m3": {
        "display": "BGE-M3 embeddings",
        "task_types": [TaskType.EMBEDDING],
        "max_context_tokens": 8192,
        "neurons_per_million_input_tokens": 1075,
    },
    "@cf/qwen/qwen3-embedding-0.6b": {
        "display": "Qwen3 Embedding 0.6B",
        "task_types": [TaskType.EMBEDDING],
        "max_context_tokens": 8192,
        "neurons_per_million_input_tokens": 1075,
    },
    "@cf/openai/whisper-large-v3-turbo": {
        "display": "Whisper Large v3 Turbo",
        "task_types": [TaskType.SPEECH_TO_TEXT, TaskType.TRANSCRIPTION],
        "max_context_tokens": None,
        "neurons_per_audio_minute": 46.63,
    },
}


class CloudflareProvider(AIProvider):
    """Cloudflare Workers AI adapter for low-cost non-chat capabilities."""

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        api_token = config.api_key or os.getenv("AQVERA_CLOUDFLARE_API_TOKEN")
        account_id = config.endpoint or os.getenv("AQVERA_CLOUDFLARE_ACCOUNT_ID")
        if not api_token or not account_id:
            self._client = None
            self._configured = False
        else:
            self._client = httpx.AsyncClient(
                base_url=CLOUDFLARE_API_BASE,
                timeout=config.timeout_ms / 1000.0 if config.timeout_ms else 30.0,
                headers={"Authorization": f"Bearer {api_token}"},
            )
            self._account_id = account_id
            self._configured = True

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.CLOUDFLARE

    @property
    def available_models(self) -> list[ModelConfig]:
        models: list[ModelConfig] = []
        for model_id, info in CLOUDFLARE_MODELS.items():
            models.append(
                ModelConfig(
                    name=model_id,
                    provider=self.config.id,
                    capabilities=[
                        ModelCapability(
                            name=model_id,
                            structured_output=False,
                            streaming=False,
                            vision=False,
                            audio=TaskType.SPEECH_TO_TEXT in info["task_types"],
                            max_context_tokens=info["max_context_tokens"],
                            cost_per_input_token=0.0,
                            cost_per_output_token=0.0,
                        )
                    ],
                    default_task_types=list(info["task_types"]),
                    is_active=self._configured,
                )
            )
        return models

    async def is_healthy(self) -> bool:
        if not self._configured or self._client is None:
            return False
        try:
            resp = await self._client.get(
                f"/accounts/{self._account_id}/ai/models/search",
                params={"per_page": 1},
                timeout=10.0,
            )
            return resp.status_code == 200
        except Exception:
            return False

    def supports_task(self, task_type: TaskType) -> bool:
        return any(
            task_type in m.default_task_types
            for m in self.available_models
            if m.is_active
        )

    def capabilities_for(self, model: str) -> list[ModelCapability]:
        for m in self.available_models:
            if m.name == model:
                return m.capabilities
        return []

    async def complete(self, request: AIRequest) -> AIResponse:
        return AIResponse(
            content=None,
            structured_output=None,
            usage=AIUsage(),
            cost_estimate=0.0,
            latency_ms=0,
            provider=self.config.id,
            model=request.model,
            finish_reason=None,
            error=AIError(
                category=AIErrorCategory.UNSUPPORTED_CAPABILITY,
                message=(
                    "Cloudflare provider is registered for embeddings and "
                    "speech-to-text only; no chat model is enabled."
                ),
                retryable=False,
            ),
        )

    async def embed(
        self,
        texts: list[str],
        model: str | None = None,
        task_type: str | None = None,
    ) -> list[list[float]]:
        if not self._configured or self._client is None or not texts:
            return []

        embedding_models = [
            model_id
            for model_id, info in CLOUDFLARE_MODELS.items()
            if TaskType.EMBEDDING in info["task_types"]
        ]
        chosen = model if model in embedding_models else None
        if chosen is None:
            chosen = (
                self.config.default_model
                if self.config.default_model in embedding_models
                else embedding_models[0]
            )

        try:
            safe_texts = [text[:24_000] for text in texts]
            resp = await self._client.post(
                f"/accounts/{self._account_id}/ai/run/{chosen}",
                json={"text": safe_texts},
                timeout=30.0,
            )
            if resp.status_code != 200:
                return []
            payload: dict[str, Any] = resp.json()
            result = payload.get("result") or {}
            data = result.get("data") or result.get("embeddings") or []
            vectors: list[list[float]] = []
            for item in data:
                if isinstance(item, list):
                    vectors.append([float(value) for value in item])
                elif isinstance(item, dict) and "embedding" in item:
                    vectors.append([float(value) for value in item["embedding"]])
            return vectors
        except Exception:  # noqa: BLE001 - retrieval falls back to keyword search
            return []
