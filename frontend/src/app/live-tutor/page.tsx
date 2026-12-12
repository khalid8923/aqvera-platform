"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { Alert } from "@/components/Alert";
import {
  MicIcon,
  MicOffIcon,
  Volume2Icon,
  VolumeXIcon,
  SparkIcon,
  LoaderIcon,
  AlertIcon,
  CompassIcon,
} from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import type { ChatMessage } from "@/lib/api";
import { cn } from "@/lib/cn";

interface VoiceSessionProps {
  domainLabel: string;
  courseId?: number | null;
}

export function VoiceSession({ domainLabel, courseId }: VoiceSessionProps) {
  const { apiFetch } = useAuth();
  const api = useAdaptiveLearningApi();

  const [conversationId, setConversationId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [providerStatus, setProviderStatus] = useState<{
    stt: boolean;
    tts: boolean;
  } | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [synthesizing, setSynthesizing] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [audioUrl, setAudioUrl] = useState<string | null>(null);
  const [transcript, setTranscript] = useState("");
  const [error, setError] = useState("");
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  const loadStatus = useCallback(async () => {
    try {
      const res = await api.getVoiceStatus();
      setProviderStatus(res);
    } catch {
      setProviderStatus({ stt: false, tts: false });
    }
  }, [api]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadStatus();
    }, 0);
    return () => {
      clearTimeout(timer);
      if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.src = "";
      }
      if (audioUrl) URL.revokeObjectURL(audioUrl);
    };
  }, [loadStatus, audioUrl]);

  const startConversation = useCallback(async () => {
    try {
      const conv = await api.createConversation(
        `Live Tutor · ${domainLabel}`,
        courseId ?? null,
      );
      setConversationId(conv.id);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not start a live session.",
      );
    }
  }, [api, domainLabel, courseId]);

  useEffect(() => {
    if (!conversationId) void startConversation();
  }, [conversationId, startConversation]);

  const handleStartRecording = useCallback(async () => {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setError("Your browser does not support microphone access.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        setIsRecording(false);
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        await handleTranscribe(blob);
      };
      recorder.start();
      mediaRecorderRef.current = recorder;
      setIsRecording(true);
      setTranscript("");
      setAudioUrl(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Microphone access was denied or unavailable.",
      );
    }
  }, []);

  const handleStopRecording = useCallback(async () => {
    if (mediaRecorderRef.current && isRecording) {
      mediaRecorderRef.current.stop();
    }
  }, [isRecording]);

  const handleTranscribe = useCallback(
    async (blob: Blob) => {
      setTranscribing(true);
      setError("");
      try {
        const formData = new FormData();
        formData.append("file", blob, "recording.webm");
        const res = await apiFetch("/api/voice/transcribe", {
          method: "POST",
          body: formData,
        });
        if (!res.ok) throw new Error("Transcription failed.");
        const data = await res.json();
        const text = data.text || "";
        setTranscript(text);
        if (text && conversationId) {
          await handleAskTutor(text);
        }
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "Transcription failed.",
        );
      } finally {
        setTranscribing(false);
      }
    },
    [apiFetch, conversationId],
  );

  const handleAskTutor = useCallback(
    async (question: string) => {
      if (!conversationId) return;
      try {
        const reply = await api.tutorAsk(
          conversationId,
          question,
          courseId ?? null,
          null,
          "standard",
        );
        setMessages((prev) => [
          ...prev,
          { role: "user", content: question, conversation_id: conversationId } as ChatMessage,
          reply,
        ]);
        if (reply.content && providerStatus?.tts) {
          await handleSynthesize(reply.content);
        }
      } catch (err) {
        setError(
          err instanceof Error ? err.message : "The tutor could not respond.",
        );
      }
    },
    [api, conversationId, courseId, providerStatus?.tts],
  );

  const handleSynthesize = useCallback(async (text: string) => {
    setSynthesizing(true);
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
      setAudioUrl(null);
    }
    try {
      const formData = new FormData();
      formData.append("text", text);
      formData.append("language", "en");
      const res = await apiFetch("/api/voice/synthesize", {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error("Synthesis failed.");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setAudioUrl(url);
      if (audioRef.current) {
        audioRef.current.src = url;
        await audioRef.current.play().catch(() => {});
        setPlaying(true);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Speech synthesis failed.");
    } finally {
      setSynthesizing(false);
    }
  }, [apiFetch, audioUrl]);

  const handlePlayPause = useCallback(() => {
    if (!audioRef.current || !audioUrl) return;
    if (playing) {
      audioRef.current.pause();
      setPlaying(false);
    } else {
      audioRef.current.play().catch(() => setPlaying(false));
      setPlaying(true);
    }
  }, [audioUrl, playing]);

  const fullyAvailable = providerStatus?.stt && providerStatus?.tts;
  const statusDot = fullyAvailable
    ? "border-success text-success"
    : "border-muted text-muted";
  const statusLabel = fullyAvailable
    ? "Voice ready (press-to-speak)"
    : "Real-time voice unavailable — batch STT/TTS only";
  const statusLabelClass = fullyAvailable ? "text-muted" : "text-orange-deep";

  return (
    <div className="space-y-4">
      <div className="rounded-lg border border-border bg-white p-4">
        <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted">
          Live voice session · {domainLabel}
        </p>
        <div className="flex items-center gap-2 text-xs mt-1">
          <span
            className={cn(
              "flex h-2 w-2 items-center justify-center rounded-full border border-current text-[7px]",
              statusDot,
            )}
          >
            {fullyAvailable ? "●" : "○"}
          </span>
          <span className={statusLabelClass}>{statusLabel}</span>
        </div>
      </div>

      {!providerStatus && (
        <div className="rounded-lg border border-border bg-white p-4 text-center">
          <LoaderIcon size={20} className="animate-spin mx-auto motion-reduce:animate-none" />
          <p className="mt-2 text-xs text-muted">Loading voice status…</p>
        </div>
      )}

      {!fullyAvailable && (
        <Alert tone="info" className="mb-4">
          Real-time, interruptible voice is not available with the current
          provider configuration. This session uses batch record → transcribe →
          tutor → speak. No audio credentials are exposed to the browser.
        </Alert>
      )}

      <div className="flex items-center justify-center gap-3">
        <Button
          variant={isRecording ? "danger" : "primary"}
          size="lg"
          onClick={isRecording ? handleStopRecording : handleStartRecording}
          disabled={!providerStatus?.stt || transcribing || synthesizing}
          className="flex-1 gap-2"
          aria-label={isRecording ? "Stop recording" : "Start recording"}
        >
          {isRecording ? (
            <>
              <MicOffIcon size={20} className="animate-pulse motion-reduce:animate-none" />
              <span>Stop recording</span>
            </>
          ) : (
            <>
              <MicIcon size={20} />
              <span>Start recording</span>
            </>
          )}
        </Button>
        {audioUrl && (
          <Button
            variant="ghost"
            size="lg"
            onClick={handlePlayPause}
            disabled={synthesizing}
            aria-label={playing ? "Pause playback" : "Play response"}
          >
            {playing ? (
              <>
                <VolumeXIcon size={20} />
                <span>Pause</span>
              </>
            ) : (
              <>
                <Volume2Icon size={20} />
                <span>Play response</span>
              </>
            )}
          </Button>
        )}
      </div>

      {transcript && (
        <div className="rounded-lg border border-border bg-white p-3">
          <p className="text-xs font-semibold uppercase tracking-[0.12em] text-muted mb-1">You said</p>
          <p className="text-sm text-ink whitespace-pre-wrap">{transcript}</p>
        </div>
      )}

      {messages.length > 0 && (
        <div className="space-y-3 max-h-64 overflow-y-auto pr-2">
          {messages.map((m) => (
            <div key={m.id} className={cn("flex gap-3", m.role === "user" ? "flex-row-reverse" : "")}>
              <div
                className={cn(
                  "rounded-lg p-3 max-w-[80%] text-sm leading-relaxed",
                  m.role === "user"
                    ? "bg-orange text-ink"
                    : "border border-border bg-white text-ink",
                )}
              >
                {m.content}
              </div>
            </div>
          ))}
        </div>
      )}

      {(error || transcribing || synthesizing) && (
        <div className="flex flex-col items-center gap-2">
          {error && <Alert tone="error">{error}</Alert>}
          {(transcribing || synthesizing) && (
            <div className="flex items-center gap-2 text-xs text-muted">
              <LoaderIcon size={14} className="animate-spin motion-reduce:animate-none" />
              <span>{transcribing ? "Transcribing…" : synthesizing ? "Speaking…" : ""}</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function LiveTutorPage() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="rounded-xl border border-border bg-white p-5 animate-pulse" />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Live AI Tutor" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to start a live session</h2>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <LinkButton href="/register">Create account</LinkButton>
              <LinkButton variant="secondary" href="/login">Sign in</LinkButton>
            </div>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="Live AI Tutor"
          title="Live voice session"
          description="Speak with the tutor about your current topic. Real-time interruptible voice depends on your provider configuration; this session uses batch speech-to-text and text-to-speech where available."
        />
        <VoiceSession domainLabel="General" courseId={null} />
        <div className="mt-8">
          <LinkButton href="/tutor">Text tutor</LinkButton>
          <LinkButton href="/discover">Browse fields</LinkButton>
        </div>
      </PageContainer>
    </Shell>
  );
}
