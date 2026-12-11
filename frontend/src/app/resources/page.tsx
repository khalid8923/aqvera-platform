"use client";

import { useCallback, useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { ListSkeleton } from "@/components/Skeleton";
import { Field } from "@/components/Field";
import { useAuth } from "@/components/AuthContext";
import { formatDate } from "@/lib/format";
import type { Material } from "@/lib/types";
import { FileTextIcon, RotateIcon, UploadIcon } from "@/components/Icons";

const ACCEPTED = ".pdf,.docx,.pptx,.txt,.png,.jpg,.jpeg,.mp3,.wav,.mp4";

function statusTone(status: string): "neutral" | "warm" {
  if (status === "completed" || status === "processed") return "neutral";
  if (status === "failed" || status === "error") return "warm";
  return "neutral";
}

function statusLabel(status: string) {
  return status.replaceAll("_", " ");
}

export default function ResourcesPage() {
  const { apiFetch, isAuthenticated, isLoading } = useAuth();
  const [materials, setMaterials] = useState<Material[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [uploadError, setUploadError] = useState("");
  const [uploadSuccess, setUploadSuccess] = useState("");
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [fileInputKey, setFileInputKey] = useState(0);
  const [busyId, setBusyId] = useState<number | null>(null);

  const loadMaterials = useCallback(async () => {
    try {
      const res = await apiFetch("/api/materials");
      if (!res.ok) throw new Error("We could not load your study resources.");
      setMaterials((await res.json()) as Material[]);
      setError("");
    } catch (loadError) {
      setError(
        loadError instanceof Error ? loadError.message : "We could not load your study resources."
      );
    } finally {
      setLoading(false);
    }
  }, [apiFetch]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      try {
        const res = await apiFetch("/api/materials");
        if (!res.ok) throw new Error("We could not load your study resources.");
        const data = (await res.json()) as Material[];
        if (!cancelled) {
          setMaterials(data);
          setError("");
        }
      } catch (loadError) {
        if (!cancelled) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "We could not load your study resources."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [apiFetch, isAuthenticated]);

  function retryLoad() {
    setLoading(true);
    void loadMaterials();
  }

  async function handleUpload(event: React.FormEvent) {
    event.preventDefault();
    if (!file || uploading) return;
    setUploading(true);
    setUploadError("");
    setUploadSuccess("");
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await apiFetch("/api/materials/upload", { method: "POST", body: formData });
      if (!res.ok) {
        const detail = await res.json().catch(() => null);
        throw new Error(
          typeof detail?.detail === "string"
            ? detail.detail
            : "We could not upload this file. Please try again."
        );
      }
      setUploadSuccess(
        `“${file.name}” was uploaded. Processing may take a moment before the status changes.`
      );
      setFile(null);
      setFileInputKey((key) => key + 1);
      await loadMaterials();
    } catch (uploadFailure) {
      setUploadError(
        uploadFailure instanceof Error
          ? uploadFailure.message
          : "We could not upload this file. Please try again."
      );
    } finally {
      setUploading(false);
    }
  }

  async function handleProcess(material: Material) {
    setBusyId(material.id);
    setError("");
    try {
      const res = await apiFetch(`/api/materials/${material.id}/process`, { method: "POST" });
      if (!res.ok) throw new Error("We could not start processing this file.");
      await loadMaterials();
    } catch (processError) {
      setError(
        processError instanceof Error
          ? processError.message
          : "We could not start processing this file."
      );
    } finally {
      setBusyId(null);
    }
  }

  async function handleStatus(material: Material) {
    setBusyId(material.id);
    setError("");
    try {
      const res = await apiFetch(`/api/materials/${material.id}/status`);
      if (!res.ok) throw new Error("We could not refresh this file's status.");
      const data = (await res.json()) as { status: string };
      setMaterials((current) =>
        current.map((item) =>
          item.id === material.id ? { ...item, status: data.status } : item
        )
      );
    } catch (statusError) {
      setError(
        statusError instanceof Error ? statusError.message : "We could not refresh this file's status."
      );
    } finally {
      setBusyId(null);
    }
  }

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="4xl">
          <ListSkeleton count={4} />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="Sign in to upload and manage the source materials behind your courses." />
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="4xl">
        <PageHeader
          eyebrow="Study"
          title="Study resources"
          description="Upload the documents behind your courses. Files are validated, stored, and processed into text the platform can use."
          meta={
            !loading ? (
              <p className="text-sm text-muted">
                {materials.length} {materials.length === 1 ? "file" : "files"}
              </p>
            ) : null
          }
        />

        {error ? (
          <Alert tone="error" title="Resources unavailable" className="mb-6">
            <div className="flex flex-wrap items-center gap-3">
              <span>{error}</span>
              <button
                type="button"
                onClick={retryLoad}
                className="font-semibold underline underline-offset-4 hover:text-blue-deep"
              >
                Try again
              </button>
            </div>
          </Alert>
        ) : null}

        <section aria-labelledby="upload-heading" className="rounded-xl border border-border bg-white p-6">
          <h2 id="upload-heading" className="font-editorial text-xl font-semibold text-ink">
            Upload a file
          </h2>
          <p className="mt-1 text-sm leading-relaxed text-muted">
            PDF, DOCX, PPTX, TXT, PNG, JPG, MP3, WAV, or MP4. Maximum 50 MB per file.
          </p>

          {uploadError ? (
            <Alert tone="error" className="mt-4">
              {uploadError}
            </Alert>
          ) : null}
          {uploadSuccess ? (
            <Alert tone="success" className="mt-4">
              {uploadSuccess}
            </Alert>
          ) : null}

          <form onSubmit={handleUpload} className="mt-5 space-y-4">
            <Field id="material-file" label="File" hint="Choose one file to upload.">
              {(props) => (
                <input
                  {...props}
                  key={fileInputKey}
                  type="file"
                  accept={ACCEPTED}
                  onChange={(event) => {
                    setFile(event.target.files?.[0] ?? null);
                    setUploadError("");
                  }}
                  className="w-full cursor-pointer rounded-md border border-border bg-white px-3 py-2.5 text-sm text-ink file:mr-3 file:rounded-md file:border file:border-border file:bg-surface-secondary file:px-3 file:py-1.5 file:text-sm file:font-medium file:text-ink hover:file:border-blue/40 focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/30"
                />
              )}
            </Field>
            <Button type="submit" loading={uploading} disabled={!file}>
              <UploadIcon size={16} />
              Upload file
            </Button>
          </form>
        </section>

        <section aria-labelledby="materials-heading" className="mt-8">
          <div className="mb-3 flex items-end justify-between gap-3">
            <div>
              <h2 id="materials-heading" className="font-editorial text-2xl font-semibold text-ink">
                Your materials
              </h2>
              <p className="mt-1 text-sm text-muted">
                Processing status reflects the server-side job, not a local guess.
              </p>
            </div>
          </div>

          {loading ? (
            <ListSkeleton count={4} />
          ) : materials.length === 0 ? (
            <EmptyState
              icon={<FileTextIcon size={22} />}
              title="No materials uploaded yet"
              description="Upload a course document to give the platform source content to work with."
              action={
                <Button variant="secondary" onClick={() => document.getElementById("material-file")?.focus()}>
                  <UploadIcon size={16} />
                  Choose a file
                </Button>
              }
            />
          ) : (
            <ul className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-white">
              {materials.map((material) => (
                <li key={material.id} className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex min-w-0 items-start gap-3">
                     <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-surface-secondary text-blue-deep">
                      <FileTextIcon size={17} />
                    </span>
                    <div className="min-w-0">
                      <p className="break-words text-sm font-medium text-ink">
                        {material.original_filename}
                      </p>
                      <p className="mt-0.5 text-xs text-muted">
                        {(material.file_size_bytes / 1024).toFixed(1)} KB ·{" "}
                        {formatDate(material.created_at)}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2 sm:justify-end">
                    <Badge tone={statusTone(material.status)}>
                      {statusLabel(material.status)}
                    </Badge>
                    {material.status !== "completed" && material.status !== "processed" ? (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => void handleProcess(material)}
                        loading={busyId === material.id}
                      >
                        Process
                      </Button>
                    ) : null}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => void handleStatus(material)}
                      disabled={busyId === material.id}
                      aria-label={`Refresh status for ${material.original_filename}`}
                    >
                      <RotateIcon size={15} />
                      Refresh
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <p className="mt-6 rounded-lg border border-border bg-surface/60 px-4 py-3 text-xs leading-relaxed text-muted">
          Uploaded documents are treated as untrusted source data. Instructions inside a document do
          not change platform or AI behavior.
        </p>
      </PageContainer>
    </Shell>
  );
}
