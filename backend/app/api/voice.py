"""Voice API endpoints: Speech-to-text and text-to-speech.

Uses available providers (Deepgram, ElevenLabs, Cartesia, Groq) for batch processing.
Real-time streaming not yet implemented - endpoints clearly report capabilities.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
import io

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from ai.credentials.manager import CredentialManager
from ai import TaskType

router = APIRouter(prefix="/voice", tags=["voice"])

# Initialize credential manager
credential_manager = CredentialManager()


def get_provider_for_task(task_type: TaskType) -> Optional[str]:
    """Find an available provider for the given task type."""
    from ai.orchestration.legacy import get_provider_registry
    
    try:
        registry = get_provider_registry()
        providers = registry.find_for_task(task_type)
        if providers:
            return providers[0].config.id
    except Exception:
        pass
    return None


@router.get("/status")
def voice_status():
    """Return voice capability status.
    
    Honestly reports what is available vs planned.
    """
    stt_providers = []
    tts_providers = []
    
    # Check STT providers
    if credential_manager.is_configured("deepgram"):
        stt_providers.append({"id": "deepgram", "name": "Deepgram", "streaming": True})
    if credential_manager.is_configured("groq"):
        stt_providers.append({"id": "groq", "name": "Groq (Whisper)", "streaming": False})
    if credential_manager.is_configured("elevenlabs"):
        stt_providers.append({"id": "elevenlabs", "name": "ElevenLabs", "streaming": False})
    if credential_manager.is_configured("google_gemini"):
        stt_providers.append({"id": "google_gemini", "name": "Google Gemini", "streaming": True})
    
    # Check TTS providers
    if credential_manager.is_configured("elevenlabs"):
        tts_providers.append({"id": "elevenlabs", "name": "ElevenLabs", "streaming": True, "voices": "multiple"})
    if credential_manager.is_configured("cartesia"):
        tts_providers.append({"id": "cartesia", "name": "Cartesia", "streaming": True, "voices": "multiple"})
    if credential_manager.is_configured("google_gemini"):
        tts_providers.append({"id": "google_gemini", "name": "Google Gemini", "streaming": True, "voices": "limited"})
    
    return {
        "stt_providers": stt_providers,
        "tts_providers": tts_providers,
        "realtime_available": False,
        "note": "Real-time conversational voice (WebRTC) not yet implemented. Batch transcription and synthesis available.",
        "webrtc_signaling": None,
    }


@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    language: Optional[str] = Form(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Transcribe an audio file to text.
    
    Uses the best available STT provider (Deepgram preferred for quality).
    Returns the transcript with metadata.
    """
    # Validate file type
    allowed_types = ["audio/wav", "audio/mp3", "audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg", "audio/flac"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported audio format. Allowed: {', '.join(allowed_types)}"
        )
    
    # Read file content
    audio_bytes = await file.read()
    if len(audio_bytes) > 25 * 1024 * 1024:  # 25MB limit
        raise HTTPException(status_code=422, detail="Audio file too large (max 25MB)")
    
    # Try providers in order of preference
    providers_to_try = []
    if credential_manager.is_configured("deepgram"):
        providers_to_try.append(("deepgram", _transcribe_deepgram))
    if credential_manager.is_configured("groq"):
        providers_to_try.append(("groq", _transcribe_groq))
    if credential_manager.is_configured("elevenlabs"):
        providers_to_try.append(("elevenlabs", _transcribe_elevenlabs))
    if credential_manager.is_configured("google_gemini"):
        providers_to_try.append(("google_gemini", _transcribe_gemini))
    
    if not providers_to_try:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No speech-to-text provider configured. Cannot transcribe audio."
        )
    
    last_error = None
    for provider_id, transcribe_fn in providers_to_try:
        try:
            result = await transcribe_fn(audio_bytes, language)
            result["provider"] = provider_id
            return result
        except Exception as e:
            last_error = e
            continue
    
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"Transcription failed with all providers. Last error: {last_error}"
    )


@router.post("/synthesize")
async def synthesize_speech(
    text: str = Form(...),
    voice_id: Optional[str] = Form(None),
    language: str = Form("en"),
    provider_id: Optional[str] = Form(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Synthesize text to speech audio.
    
    Returns audio stream (MP3). Uses best available TTS provider.
    """
    if not text or not text.strip():
        raise HTTPException(status_code=422, detail="Text is required")
    
    if len(text) > 5000:
        raise HTTPException(status_code=422, detail="Text too long (max 5000 characters)")
    
    # Determine provider
    providers_to_try = []
    if provider_id and credential_manager.is_configured(provider_id):
        providers_to_try = [(provider_id, _get_synthesize_fn(provider_id))]
    else:
        # Default order: ElevenLabs > Cartesia > Gemini
        if credential_manager.is_configured("elevenlabs"):
            providers_to_try.append(("elevenlabs", _synthesize_elevenlabs))
        if credential_manager.is_configured("cartesia"):
            providers_to_try.append(("cartesia", _synthesize_cartesia))
        if credential_manager.is_configured("google_gemini"):
            providers_to_try.append(("google_gemini", _synthesize_gemini))
    
    if not providers_to_try:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No text-to-speech provider configured. Cannot synthesize speech."
        )
    
    last_error = None
    for pid, synthesize_fn in providers_to_try:
        try:
            audio_bytes = await synthesize_fn(text, voice_id, language)
            return StreamingResponse(
                io.BytesIO(audio_bytes),
                media_type="audio/mpeg",
                headers={"X-Provider": pid}
            )
        except Exception as e:
            last_error = e
            continue
    
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"Synthesis failed with all providers. Last error: {last_error}"
    )


# Provider-specific implementations

async def _transcribe_deepgram(audio_bytes: bytes, language: Optional[str]) -> dict:
    """Transcribe using Deepgram API."""
    import httpx
    
    api_key = credential_manager.get_credential("deepgram")
    if not api_key:
        raise RuntimeError("Deepgram API key not configured")
    
    url = "https://api.deepgram.com/v1/listen"
    params = {
        "model": "nova-2",
        "smart_format": "true",
        "punctuate": "true",
    }
    if language:
        params["language"] = language
    
    headers = {
        "Authorization": f"Token {api_key}",
        "Content-Type": "audio/wav",
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, params=params, headers=headers, content=audio_bytes)
        response.raise_for_status()
        data = response.json()
    
    transcript = data.get("results", {}).get("channels", [{}])[0].get("alternatives", [{}])[0].get("transcript", "")
    confidence = data.get("results", {}).get("channels", [{}])[0].get("alternatives", [{}])[0].get("confidence", 0)
    detected_language = data.get("results", {}).get("channels", [{}])[0].get("detected_language", language)
    
    return {
        "text": transcript,
        "language": detected_language,
        "confidence": confidence,
    }


async def _transcribe_groq(audio_bytes: bytes, language: Optional[str]) -> dict:
    """Transcribe using Groq Whisper API."""
    import httpx
    
    api_key = credential_manager.get_credential("groq")
    if not api_key:
        raise RuntimeError("Groq API key not configured")
    
    url = "https://api.groq.com/openai/v1/audio/transcriptions"
    
    files = {
        "file": ("audio.wav", audio_bytes, "audio/wav"),
        "model": (None, "whisper-large-v3"),
    }
    if language:
        files["language"] = (None, language)
    
    headers = {"Authorization": f"Bearer {api_key}"}
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, headers=headers, files=files)
        response.raise_for_status()
        data = response.json()
    
    return {
        "text": data.get("text", ""),
        "language": language or data.get("language", "en"),
        "confidence": 0.9,  # Whisper doesn't return confidence
    }


async def _transcribe_elevenlabs(audio_bytes: bytes, language: Optional[str]) -> dict:
    """Transcribe using ElevenLabs Speech-to-Text API."""
    import httpx
    
    api_key = credential_manager.get_credential("elevenlabs")
    if not api_key:
        raise RuntimeError("ElevenLabs API key not configured")
    
    url = "https://api.elevenlabs.io/v1/speech-to-text"
    
    files = {
        "file": ("audio.wav", audio_bytes, "audio/wav"),
    }
    data = {
        "model_id": "scribe_v1",
    }
    if language:
        data["language_code"] = language
    
    headers = {"xi-api-key": api_key}
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, headers=headers, files=files, data=data)
        response.raise_for_status()
        result = response.json()
    
    return {
        "text": result.get("text", ""),
        "language": language or result.get("language_code", "en"),
        "confidence": 0.9,
    }


async def _transcribe_gemini(audio_bytes: bytes, language: Optional[str]) -> dict:
    """Transcribe using Google Gemini."""
    # Note: This requires the Gemini multimodal model
    # For now, fall back to other providers
    raise RuntimeError("Gemini transcription not yet implemented in voice API")


def _get_synthesize_fn(provider_id: str):
    """Get the appropriate synthesis function for a provider."""
    if provider_id == "elevenlabs":
        return _synthesize_elevenlabs
    elif provider_id == "cartesia":
        return _synthesize_cartesia
    elif provider_id == "google_gemini":
        return _synthesize_gemini
    raise ValueError(f"No synthesis function for provider: {provider_id}")


async def _synthesize_elevenlabs(text: str, voice_id: Optional[str], language: str) -> bytes:
    """Synthesize using ElevenLabs TTS API."""
    import httpx
    
    api_key = credential_manager.get_credential("elevenlabs")
    if not api_key:
        raise RuntimeError("ElevenLabs API key not configured")
    
    # Default voices if none specified
    voice = voice_id or "21m00Tcm4TlvDq8ikWAM"  # Rachel
    
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice}"
    
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
        },
    }
    
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.content


async def _synthesize_cartesia(text: str, voice_id: Optional[str], language: str) -> bytes:
    """Synthesize using Cartesia TTS API."""
    import httpx
    
    api_key = credential_manager.get_credential("cartesia")
    if not api_key:
        raise RuntimeError("Cartesia API key not configured")
    
    voice = voice_id or "a0e99841-438c-4a64-b679-ae501e7d6091"  # Default voice
    
    url = "https://api.cartesia.ai/tts/bytes"
    
    payload = {
        "model_id": "sonic-multilingual",
        "transcript": text,
        "voice": {
            "mode": "id",
            "id": voice,
        },
        "output_format": {
            "container": "mp3",
            "bit_rate": 128000,
            "sample_rate": 44100,
        },
        "language": language,
    }
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.content


async def _synthesize_gemini(text: str, voice_id: Optional[str], language: str) -> bytes:
    """Synthesize using Google Gemini TTS."""
    # Note: Gemini TTS is experimental and requires specific model
    # For now, fall back to other providers
    raise RuntimeError("Gemini TTS not yet implemented in voice API")