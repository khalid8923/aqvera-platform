"use client";

import { useCallback, useState } from "react";
import {
  UploadIcon,
  ImageIcon as ImageIconComp,
  MicIcon,
  VideoIcon as VideoIconComp,
  PlayIcon,
  AlertIcon,
} from "@/components/Icons";
import { Button } from "@/components/Button";
import { Field } from "@/components/Field";
import { Alert } from "@/components/Alert";
import { cn } from "@/lib/cn";
import { VoiceInteraction } from "@/components/VoiceInteraction";
import { useAuth } from "@/components/AuthContext";

type ChatAction =
  | "file-upload"
  | "image-upload"
  | "voice"
  | "live-session"
  | "image-gen"
  | "video-gen"
  | "podcast-gen";

interface ChatActionMeta {
  id: ChatAction;
  label: string;
  icon: React.ElementType;
  available: boolean;
  reason?: string;
  color: string;
}

const ACTIONS: ChatActionMeta[] = [
  {
    id: "file-upload",
    label: "Upload File / PDF",
    icon: UploadIcon,
    available: true,
    color: "green",
  },
  {
    id: "image-upload",
    label: "Upload Image",
    icon: ImageIconComp,
    available: true,
    color: "green",
  },
  {
    id: "voice",
    label: "Voice",
    icon: MicIcon,
    available: true,
    color: "green",
  },
  {
    id: "live-session",
    label: "Live Voice / Video",
    icon: VideoIconComp,
    available: false,
    reason: "Coming soon",
    color: "muted",
  },
  {
    id: "image-gen",
    label: "Generate Image",
    icon: PlayIcon,
    available: false,
    reason: "Coming soon",
    color: "muted",
  },
  {
    id: "video-gen",
    label: "Generate Video",
    icon: VideoIconComp,
    available: false,
    reason: "Coming soon",
    color: "muted",
  },
  {
    id: "podcast-gen",
    label: "Generate Podcast",
    icon: PlayIcon,
    available: false,
    reason: "Coming soon",
    color: "muted",
  },
];

interface ChatActionBarProps {
  onTranscriptionComplete?: (text: string) => void;
  className?: string;
}

export function ChatActionBar({
  onTranscriptionComplete,
  className,
}: ChatActionBarProps) {
  const { apiFetch, isAuthenticated } = useAuth();
  const [uploadOpen, setUploadOpen] = useState(false);
  const [voiceOpen, setVoiceOpen] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [uploadSuccess, setUploadSuccess] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [fileKind, setFileKind] = useState<"file" | "image">("file");

  const handleUpload = useCallback(
    async (event: React.FormEvent) => {
      event.preventDefault();
      if (!file || uploading) return;
      setUploading(true);
      setUploadError("");
      setUploadSuccess("");
      try {
        const formData = new FormData();
        formData.append("file", file);
        const res = await apiFetch("/api/materials/upload", {
          method: "POST",
          body: formData,
        });
        if (!res.ok) {
          throw new Error("Upload failed.");
        }
        setUploadSuccess(
          `“${file.name}” uploaded. Processing may take a moment before the status changes.`,
        );
        setFile(null);
        setUploadOpen(false);
      } catch (err) {
        setUploadError(
          err instanceof Error ? err.message : "We could not upload this file.",
        );
      } finally {
        setUploading(false);
      }
    },
    [apiFetch, file, uploading],
  );

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const f = event.target.files?.[0] ?? null;
    setFile(f);
    setUploadError("");
    setUploadSuccess("");
  };

  return (
    <div className={cn("flex flex-col gap-3", className)}>
      {/* Action buttons row */}
      <div className="flex flex-wrap gap-2">
        {ACTIONS.map((action) => {
          const disabled = !action.available;
          return (
            <button
              key={action.id}
              type="button"
              onClick={() => {
                if (!isAuthenticated) return;
                switch (action.id) {
                  case "file-upload":
                    setFileKind("file");
                    setUploadOpen(true);
                    break;
                  case "image-upload":
                    setFileKind("image");
                    setUploadOpen(true);
                    break;
                  case "voice":
                    setVoiceOpen(true);
                    break;
                  default:
                    break;
                }
              }}
              disabled={disabled}
              aria-label={
                disabled && action.reason
                  ? `${action.label} (${action.reason})`
                  : action.label
              }
              className={cn(
                "flex items-center gap-2 rounded-md border px-3 py-2 text-sm font-medium transition-colors",
                disabled
                  ? "border-border bg-surface text-muted opacity-70 hover:bg-surface-secondary cursor-not-allowed"
                  : "border-green bg-green-light text-green-deep hover:bg-success-fill hover:text-success-text",
              )}
            >
              <action.icon size={16} className="shrink-0" />
              <span>{action.label}</span>
              {disabled && action.reason ? (
                <span className="ml-auto text-[10px] text-muted uppercase tracking-tighter">
                  {action.reason}
                </span>
              ) : null}
            </button>
          );
        })}
      </div>

      {/* Voice interaction panel */}
      {voiceOpen && (
        <div
          className="rounded-xl border border-border bg-surface p-4 shadow-sm"
          role="dialog"
          aria-modal="true"
          aria-label="Voice interaction"
        >
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-medium text-ink">Voice interaction</h3>
            <button
              type="button"
              onClick={() => setVoiceOpen(false)}
              className="p-1 rounded-md text-muted hover:bg-surface hover:text-ink"
              aria-label="Close voice panel"
            >
              <AlertIcon size={18} />
            </button>
          </div>
          <VoiceInteraction
            onTranscriptionComplete={onTranscriptionComplete}
            onError={(msg) => setUploadError(msg)}
          />
        </div>
      )}

      {/* File upload dialog */}
      {uploadOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6"
          aria-hidden="true"
        >
          <div
            className="absolute inset-0 bg-overlay backdrop-blur-sm"
            onClick={() => setUploadOpen(false)}
          />
          <div
            className="relative w-full max-w-md rounded-xl border border-border bg-surface shadow-xl p-6 sm:p-8"
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-editorial text-lg font-semibold text-ink">
                {fileKind === "image" ? "Upload Image" : "Upload File / PDF"}
              </h3>
              <button
                type="button"
                onClick={() => setUploadOpen(false)}
                className="p-1 rounded-md text-muted hover:bg-surface hover:text-ink"
                aria-label="Close upload dialog"
              >
                <AlertIcon size={18} />
              </button>
            </div>

            <form onSubmit={handleUpload} className="space-y-4">
              <Field
                id={fileKind === "image" ? "bio-image-upload" : "bio-file-upload"}
                label={fileKind === "image" ? "Image file" : "File / PDF"}
                hint={
                  fileKind === "image"
                    ? "Choose an image file (PNG, JPG, WebP)."
                    : "Choose a PDF, document, or spreadsheet."
                }
              >
                {({ id, "aria-describedby": describedBy }) => (
                  <input
                    id={id}
                    aria-describedby={describedBy}
                    type="file"
                    accept={
                      fileKind === "image"
                        ? "image/png,image/jpeg,image/webp"
                        : ".pdf,.doc,.docx,.txt,.csv,.xlsx"
                    }
                    onChange={handleFileChange}
                    disabled={uploading}
                    className="block w-full text-sm text-ink file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-sm file:font-semibold file:bg-green-light file:text-green-deep hover:file:bg-green/80"
                  />
                )}
              </Field>

              {file && (
                <div className="rounded-lg border border-border bg-surface-secondary p-3 flex items-center gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-green-light text-green-deep">
                    {fileKind === "image" ? (
                      <ImageIconComp size={16} />
                    ) : (
                      <UploadIcon size={16} />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-ink truncate">
                      {file.name}
                    </p>
                    <p className="text-[10px] text-muted">
                      {(
                        file.size / 1024
                      ).toFixed(1)} KB · {file.type || "application/octet-stream"}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setFile(null);
                      setUploadError("");
                      setUploadSuccess("");
                    }}
                    className="p-1 text-muted hover:text-ink"
                    aria-label="Remove file"
                  >
                    <AlertIcon size={14} />
                  </button>
                </div>
              )}

              {uploadError && (
                <Alert tone="error" title="Upload failed">
                  {uploadError}
                  <button
                    type="button"
                    onClick={() => setUploadError("")}
                    className="ml-2 text-xs underline underline-offset-2 hover:text-ink"
                  >
                    Dismiss
                  </button>
                </Alert>
              )}

              {uploadSuccess && (
                <Alert
                  tone="success"
                  title="Upload complete"
                  className="border border-green-deep/40 bg-green-light/50"
                >
                  {uploadSuccess}
                </Alert>
              )}

              <div className="flex items-center justify-between pt-2">
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setUploadOpen(false)}
                  disabled={uploading}
                >
                  Cancel
                </Button>
                <Button
                  type="submit"
                  variant={fileKind === "image" ? "secondary" : "primary"}
                  size="sm"
                  disabled={!file || uploading}
                  loading={uploading}
                >
                  <UploadIcon size={14} className="mr-2" />
                  {fileKind === "image" ? "Upload Image" : "Upload File"}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
