# AQVERA Live Voice Capability Report

Status: DECIDED

## Provider Capability Audit (from backend/.env)

| Provider | API Keys | Capabilities | Real-time Audio Support |
|----------|----------|--------------|------------------------|
| **ElevenLabs** | 2 keys | TTS, STT, Voice generation | WebSocket streaming TTS, batch STT |
| **Cartesia** | 2 keys | TTS, STT | WebSocket streaming TTS |
| **Deepgram** | 2 keys | STT, Transcription | WebSocket streaming STT |
| **Groq** | 2 keys | Fast LLM, STT (Whisper) | Batch STT only |
| **Google Gemini** | 4 keys | Text, Vision, Audio (native multimodal) | Live API (experimental) |
| **OpenRouter** | 4 keys | Free LLM models | No native audio |

## Real-time Voice Architecture Requirements

For true conversational voice AI, we need:
1. **WebRTC** or **WebSocket** transport for low-latency audio streaming
2. **Voice Activity Detection (VAD)** for turn-taking
3. **Streaming Speech-to-Text** (STT) with partial results
4. **Streaming Text-to-Speech** (TTS) with audio chunks
5. **Interruption handling** (user can speak while AI is talking)
6. **Conversation state management** across text and voice modes

## Current Implementation Status

### ✅ Available (Batch Mode)
- STT via Deepgram, Groq (Whisper), ElevenLabs
- TTS via ElevenLabs, Cartesia
- Text chat via all LLM providers

### ❌ Not Yet Implemented (Real-time)
- WebRTC signaling endpoint
- Streaming STT with partial results
- Streaming TTS with audio chunks
- Voice activity detection
- Interruption handling
- Unified text+voice conversation state

## Recommended Implementation Approach

### Phase 1: Basic Voice API (Achievable Now)
- REST endpoints for:
  - `POST /api/voice/transcribe` - Upload audio file → text
  - `POST /api/voice/synthesize` - Text → audio file (MP3/WAV)
  - `GET /api/voice/status` - Provider availability

### Phase 2: Streaming Voice (Future)
- WebSocket endpoint for real-time audio
- Server-side VAD
- Streaming STT/TTS
- Requires significant infrastructure

### Phase 3: True Conversational (Future)
- WebRTC transport
- Interruption handling
- Shared text/voice context

## Implementation Decision

**For Experience 2.0**: Implement Phase 1 (Basic Voice API) with honest capability reporting.
- Do NOT claim real-time conversational voice without WebRTC infrastructure
- Provide clear UI indication of batch vs streaming mode
- Use existing providers (Deepgram STT, ElevenLabs TTS) for best quality

## Voice API Endpoints to Implement

```
POST /api/voice/transcribe
  - Input: multipart/form-data (audio file, optional language)
  - Output: { text, language, confidence, provider }

POST /api/voice/synthesize
  - Input: { text, voice_id?, language? }
  - Output: audio file (streamed)

GET /api/voice/status
  - Output: { stt_providers, tts_providers, realtime_available: false }
```

## Frontend Voice UI Requirements

1. **Voice button** in AI companion panel
2. **Recording indicator** with VAD visualization
3. **Transcript display** (real-time for streaming, final for batch)
4. **Audio playback** for TTS responses
5. **Mode toggle**: Text / Voice / Hybrid
6. **Clear permission request** for microphone
7. **Fallback to text** when voice unavailable

---

*This report documents actual provider capabilities. Do not advertise unavailable real-time features.*