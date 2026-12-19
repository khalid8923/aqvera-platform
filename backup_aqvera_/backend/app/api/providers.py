"""AI provider capability registry status.

Reports which providers have credentials configured and what capabilities each
supports (text, streaming, STT, TTS, realtime voice, video, image, audio).
No provider credentials or secrets are ever returned. A provider supporting
text generation does not imply support for live voice or video generation.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from ai.credentials.manager import CredentialManager

router = APIRouter(prefix="/api/providers", tags=["providers"])

# Capability profile per provider. These are declared capabilities, not
# guarantees of quality or availability. "configured" is determined at runtime
# from the credential manager (whether an API key is present in the env).
PROVIDER_PROFILES: dict[str, dict[str, bool]] = {
    "openai_compatible": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "anthropic": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "google_gemini": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": True,
        "streaming_speech_to_text": True,
        "text_to_speech": True,
        "streaming_text_to_speech": True,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "groq": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": True,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "openrouter": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "cloudflare": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "elevenlabs": {
        "text_generation": False,
        "streaming_text": False,
        "speech_to_text": True,
        "streaming_speech_to_text": False,
        "text_to_speech": True,
        "streaming_text_to_speech": True,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": True,
    },
    "cartesia": {
        "text_generation": False,
        "streaming_text": False,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": True,
        "streaming_text_to_speech": True,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": True,
    },
    "deepgram": {
        "text_generation": False,
        "streaming_text": False,
        "speech_to_text": True,
        "streaming_speech_to_text": True,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "nvidia_nim": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "deepseek": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "mistral": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "together": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "huggingface": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "cohere": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "local": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
    },
    "mock": {
        "text_generation": True,
        "streaming_text": True,
        "speech_to_text": False,
        "streaming_speech_to_text": False,
        "text_to_speech": False,
        "streaming_text_to_speech": False,
        "realtime_voice": False,
        "video_generation": False,
        "image_generation": False,
        "audio_generation": False,
        "configured_for_tests": True,
    },
}

CAPABILITY_KEYS = (
    "text_generation",
    "streaming_text",
    "speech_to_text",
    "streaming_speech_to_text",
    "text_to_speech",
    "streaming_text_to_speech",
    "realtime_voice",
    "video_generation",
    "image_generation",
    "audio_generation",
)

# Human-readable names for providers.
PROVIDER_NAMES = {
    "openai_compatible": "OpenAI-compatible",
    "anthropic": "Anthropic",
    "google_gemini": "Google Gemini",
    "groq": "Groq",
    "openrouter": "OpenRouter",
    "cloudflare": "Cloudflare Workers AI",
    "elevenlabs": "ElevenLabs",
    "cartesia": "Cartesia",
    "deepgram": "Deepgram",
    "nvidia_nim": "NVIDIA NIM",
    "deepseek": "Deepseek",
    "mistral": "Mistral",
    "together": "Together AI",
    "huggingface": "Hugging Face",
    "cohere": "Cohere",
    "local": "Local model",
    "mock": "Mock (tests only)",
}


@router.get("/capabilities", summary="AI provider capability status (no secrets exposed).")
def provider_capabilities():
    """Return each known provider and whether it is configured and what it can do.

    ``configured`` reflects whether a credential is present in the backend
    environment. It is never a secret value.
    """
    credential_manager = CredentialManager()
    providers = []
    for provider_id, profile in PROVIDER_PROFILES.items():
        configured = credential_manager.is_configured(provider_id)
        entry = {
            "id": provider_id,
            "name": PROVIDER_NAMES.get(provider_id, provider_id),
            "configured": configured,
        }
        entry.update(profile)
        providers.append(entry)

    # Sort: configured providers first, then by id.
    providers.sort(key=lambda p: (not p["configured"], p["id"]))

    realtime_available = any(
        p["configured"] and p["realtime_voice"] for p in providers
    )
    video_available = any(p["configured"] and p["video_generation"] for p in providers)
    podcast_available = any(
        p["configured"] and p["audio_generation"] for p in providers
    )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "realtime_voice_available": realtime_available,
        "video_generation_available": video_available,
        "podcast_generation_available": podcast_available,
        "providers": providers,
    }
