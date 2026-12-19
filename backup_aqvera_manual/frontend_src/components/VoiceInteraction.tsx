// Voice Interaction Component
// Provides voice recording, transcription, and playback in the AI companion

"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  MicIcon,
  MicOffIcon,
  Volume2Icon,
  VolumeXIcon,
  SparkIcon,
  LoaderIcon,
  AlertIcon,
  CheckIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { useVoiceRecording } from "@/hooks/useVoiceRecording";
import { useAuth } from "@/components/AuthContext";

interface VoiceInteractionProps {
  onTranscriptionComplete?: (text: string) => void;
  onError?: (error: string) => void;
  disabled?: boolean;
}

export function VoiceInteraction({
  onTranscriptionComplete,
  onError,
  disabled = false,
}: VoiceInteractionProps) {
  const { apiFetch } = useAuth();
  const { isRecording, isSupported, startRecording, stopRecording, audioBlob, error: recordingError, clearError } = useVoiceRecording();
  
  const [transcribing, setTranscribing] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [playing, setPlaying] = useState(false);
  const [synthesizing, setSynthesizing] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [providerStatus, setProviderStatus] = useState<{ stt: boolean; tts: boolean } | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);
  
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Load provider status
  useEffect(() => {
    const loadStatus = async () => {
      try {
        const res = await apiFetch("/api/voice/status");
        if (res.ok) {
          const data = await res.json();
          setProviderStatus({
            stt: data.stt_providers.length > 0,
            tts: data.tts_providers.length > 0,
          });
        }
      } catch {
        setProviderStatus({ stt: false, tts: false });
      }
    };
    loadStatus();
  }, [apiFetch]);

  // Cleanup audio on unmount
  useEffect(() => {
    const audioElement = audioRef.current;
    const objectUrl = audioUrl;
    return () => {
      if (audioElement) {
        audioElement.pause();
        audioElement.src = "";
      }
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
      }
    };
  }, [audioUrl]);

  const handleRecord = useCallback(async () => {
    if (isRecording) {
      await stopRecording();
    } else {
      setTranscript("");
      setAudioUrl(null);
      await startRecording();
    }
  }, [isRecording, startRecording, stopRecording]);

  const handleTranscribe = useCallback(async () => {
    if (!audioBlob) return;

    setTranscribing(true);
    setLocalError(null);

    try {
      const formData = new FormData();
      formData.append("file", audioBlob, "recording.webm");
      
      const res = await apiFetch("/api/voice/transcribe", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || "Transcription failed");
      }

      const data = await res.json();
      setTranscript(data.text || "");
      
      if (onTranscriptionComplete && data.text) {
        onTranscriptionComplete(data.text);
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Transcription failed";
      setLocalError(errorMsg);
      onError?.(errorMsg);
    } finally {
      setTranscribing(false);
    }
  }, [audioBlob, apiFetch, onTranscriptionComplete, onError]);

  const handleSynthesize = useCallback(async (text: string) => {
    if (!text.trim()) return;

    setSynthesizing(true);
    setLocalError(null);

    // Clean up previous audio
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
      setAudioUrl(null);
    }
    if (audioRef.current) {
      audioRef.current.pause();
    }

    try {
      const formData = new FormData();
      formData.append("text", text);
      formData.append("language", "en");

      const res = await apiFetch("/api/voice/synthesize", {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || "Synthesis failed");
      }

      const audioBlob = await res.blob();
      const url = URL.createObjectURL(audioBlob);
      setAudioUrl(url);
      
      // Auto-play
      if (audioRef.current) {
        audioRef.current.src = url;
        audioRef.current.play().catch(() => {
          // Autoplay blocked, user will need to click play
        });
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : "Speech synthesis failed";
      setLocalError(errorMsg);
      onError?.(errorMsg);
    } finally {
      setSynthesizing(false);
    }
  }, [audioUrl, apiFetch, onError]);

  const handlePlayPause = useCallback(() => {
    if (!audioRef.current || !audioUrl) return;

    if (playing) {
      audioRef.current.pause();
      setPlaying(false);
    } else {
      audioRef.current.play().catch(() => {
        setPlaying(false);
      });
      setPlaying(true);
    }
  }, [audioUrl, playing]);

  // Audio event handlers
  const handleAudioEnd = useCallback(() => {
    setPlaying(false);
  }, []);

  const handleAudioError = useCallback(() => {
    setPlaying(false);
    setLocalError("Audio playback failed");
  }, []);

  // Determine if voice features are available
  const fullyAvailable = providerStatus?.stt && providerStatus?.tts;

  if (!isSupported) {
    return (
      <Alert tone="info" className="mb-4">
        <div className="flex items-center gap-2">
          <AlertIcon size={16} />
          <span className="text-sm">Voice recording is not supported in this browser.</span>
        </div>
      </Alert>
    );
  }

  return (
    <div className="space-y-3">
      {/* Provider Status */}
      {providerStatus && (
        <div className="flex items-center gap-2 text-xs text-muted">
          <span className="flex items-center gap-1">
            {providerStatus.stt ? (
              <CheckIcon size={12} className="text-success" />
            ) : (
              <AlertIcon size={12} className="text-muted" />
            )}
            <span>STT: {providerStatus.stt ? "Available" : "Unavailable"}</span>
          </span>
          <span className="flex items-center gap-1">
            {providerStatus.tts ? (
              <CheckIcon size={12} className="text-success" />
            ) : (
              <AlertIcon size={12} className="text-muted" />
            )}
            <span>TTS: {providerStatus.tts ? "Available" : "Unavailable"}</span>
          </span>
          {!fullyAvailable && (
            <span className="text-orange-deep">Batch mode only</span>
          )}
        </div>
      )}

      {/* Recording Controls */}
      <div className="flex items-center gap-2">
        <Button
          variant={isRecording ? "danger" : "primary"}
          size="lg"
          onClick={handleRecord}
          disabled={disabled || transcribing || synthesizing}
          className="flex-1 gap-2"
        >
          {isRecording ? (
            <>
              <MicOffIcon size={18} className="animate-pulse motion-reduce:animate-none" />
              <span>Stop Recording</span>
            </>
          ) : (
            <>
              <MicIcon size={18} />
              <span>Start Recording</span>
            </>
          )}
        </Button>

        {audioBlob && !isRecording && (
          <Button
            variant="secondary"
            size="lg"
            onClick={handleTranscribe}
            disabled={transcribing || disabled}
            className="gap-2"
          >
            {transcribing ? (
              <>
                <LoaderIcon size={16} className="animate-spin motion-reduce:animate-none" />
                <span>Transcribing…</span>
              </>
            ) : (
              <>
                <SparkIcon size={16} />
                <span>Transcribe</span>
              </>
            )}
          </Button>
        )}

        {audioUrl && (
          <Button
            variant="ghost"
            size="lg"
            onClick={handlePlayPause}
            disabled={synthesizing || disabled}
            className="gap-2"
            aria-label={playing ? "Pause playback" : "Play audio"}
          >
            {playing ? (
              <>
                <VolumeXIcon size={18} />
                <span>Pause</span>
              </>
            ) : (
              <>
                <Volume2Icon size={18} />
                <span>Play</span>
              </>
            )}
          </Button>
        )}
      </div>

      {/* Transcript Display */}
      {transcript && (
        <div className="rounded-lg border border-border bg-surface p-3">
          <div className="flex items-center justify-between gap-2 mb-2">
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">Transcript</p>
            {audioUrl && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => handleSynthesize(transcript)}
                disabled={synthesizing || disabled}
                className="gap-1"
              >
                <SparkIcon size={12} />
                <span className="hidden sm:inline">Speak</span>
              </Button>
            )}
          </div>
          <p className="text-sm text-ink whitespace-pre-wrap">{transcript}</p>
        </div>
      )}

      {/* Error Display */}
      {(recordingError || localError) && (
        <Alert tone="error" className="mb-2">
          {recordingError || localError}
          <button
            type="button"
            onClick={() => {
              clearError();
              setLocalError(null);
            }}
            className="ml-2 text-xs underline underline-offset-2 hover:text-ink"
          >
            Dismiss
          </button>
        </Alert>
      )}

      {/* Hidden audio element for playback */}
      <audio
        ref={audioRef}
        src={audioUrl || ""}
        onEnded={handleAudioEnd}
        onError={handleAudioError}
        preload="auto"
      />
    </div>
  );
}