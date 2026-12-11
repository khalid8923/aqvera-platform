"use client";

import { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/components/AuthContext";
import { Badge } from "@/components/Badge";
import { Button } from "@/components/Button";
import { Dialog } from "@/components/Dialog";

interface EvidencePanelProps {
  evidenceId: number | null;
  open: boolean;
  onClose: () => void;
}

interface EvidencePayload {
  evidence_id: number;
  kind: string;
  verified: boolean;
  verification_method: string;
  quote_sha256: string;
  quote_text: string | null;
  excerpt_suppressed_reason: string | null;
  source: {
    source_key: string;
    title: string;
    authors: string[];
    publisher: string | null;
    year: number | null;
    edition: string | null;
    url: string | null;
    domain: string;
    license_name: string | null;
    license_url: string | null;
    commercial_use_allowed: boolean | null;
    verification_status: string;
    ingestion_status: string;
  };
  version: {
    version_id: number;
    version_label: string;
    content_sha256: string;
    is_current: boolean;
  };
  locator: {
    page: number | null;
    section: string | null;
    heading: string | null;
    char_start: number;
    char_end: number;
  };
  url: string | null;
  stale_version: boolean;
  warning: string | null;
}

function MetadataRow({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <div className="grid grid-cols-[110px_1fr] gap-2 py-1.5 text-sm">
      <dt className="text-muted">{label}</dt>
      <dd className="min-w-0 break-words text-ink">{children}</dd>
    </div>
  );
}

export function EvidencePanel({ evidenceId, open, onClose }: EvidencePanelProps) {
  const { apiFetch } = useAuth();
  const [payload, setPayload] = useState<EvidencePayload | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (evidenceId === null) return;
    try {
      const res = await apiFetch(`/api/academic/evidence/${evidenceId}`);
      if (!res.ok) {
        const body = await res.json().catch(() => null);
        throw new Error(
          typeof body?.detail === "string"
            ? body.detail
            : "This evidence record could not be opened."
        );
      }
      setPayload((await res.json()) as EvidencePayload);
      setStatus("ready");
    } catch (err) {
      setPayload(null);
      setError(
        err instanceof Error
          ? err.message
          : "This evidence record could not be opened."
      );
      setStatus("error");
    }
  }, [apiFetch, evidenceId]);

  const retry = () => {
    setPayload(null);
    setError(null);
    setStatus("loading");
    void load();
  };

  useEffect(() => {
    if (!open || evidenceId === null) return;
    let active = true;
    apiFetch(`/api/academic/evidence/${evidenceId}`)
      .then(async (res) => {
        if (!res.ok) {
          const body = await res.json().catch(() => null);
          throw new Error(
            typeof body?.detail === "string"
              ? body.detail
              : "This evidence record could not be opened."
          );
        }
        return (await res.json()) as EvidencePayload;
      })
      .then((data) => {
        if (!active) return;
        setPayload(data);
        setStatus("ready");
      })
      .catch((err: unknown) => {
        if (!active) return;
        setPayload(null);
        setError(
          err instanceof Error
            ? err.message
            : "This evidence record could not be opened."
        );
        setStatus("error");
      });
    return () => {
      active = false;
    };
  }, [open, evidenceId, apiFetch]);

  const locator = payload?.locator;
  const locationParts = locator
    ? [
        locator.section,
        locator.heading && locator.heading !== locator.section ? locator.heading : null,
        locator.page !== null ? `p. ${locator.page}` : null,
      ].filter(Boolean)
    : [];

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Source evidence"
      description="Verified excerpt from an ingested academic source. The excerpt is stored wording, not a generated quotation."
      size="lg"
    >
      {status === "loading" ? (
        <div className="space-y-3" aria-busy="true" aria-live="polite">
          <div className="h-4 w-40 animate-pulse rounded bg-surface-secondary" />
          <div className="h-24 w-full animate-pulse rounded-md bg-surface-secondary" />
          <div className="h-4 w-64 animate-pulse rounded bg-surface-secondary" />
          <span className="sr-only">Loading evidence…</span>
        </div>
      ) : null}

      {status === "error" ? (
        <div
          role="alert"
          className="rounded-md border border-orange-deep/40 bg-orange-light/60 p-4 text-sm text-ink"
        >
          <p className="font-medium text-orange-deep">Evidence unavailable</p>
          <p className="mt-1">{error}</p>
          <Button variant="secondary" className="mt-3" onClick={retry}>
            Try again
          </Button>
        </div>
      ) : null}

      {status === "ready" && payload ? (
        <div className="space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={payload.verified ? "baby-blue" : "warm"} dot>
              {payload.verified ? "Verified against stored text" : "Unverified"}
            </Badge>
            <Badge tone="outline">{payload.source.verification_status}</Badge>
            <Badge tone="outline">{payload.source.ingestion_status}</Badge>
            {payload.kind === "excerpt" ? (
              <Badge tone="outline">Retrieved excerpt</Badge>
            ) : null}
          </div>

          {payload.stale_version || payload.warning ? (
            <p
              role="status"
              className="rounded-md border border-orange/40 bg-orange-light/60 p-3 text-sm text-ink"
            >
              {payload.warning ??
                "This evidence refers to a superseded source version."}
            </p>
          ) : null}

          <section aria-labelledby="evidence-excerpt-heading">
            <h3
              id="evidence-excerpt-heading"
              className="text-xs font-semibold uppercase tracking-[0.1em] text-muted"
            >
              Stored excerpt
            </h3>
            {payload.quote_text ? (
              <blockquote className="mt-2 max-h-72 overflow-y-auto rounded-md border border-border bg-surface-secondary/50 p-4 text-sm leading-relaxed text-ink">
                <p className="whitespace-pre-wrap">{payload.quote_text}</p>
              </blockquote>
            ) : (
              <p className="mt-2 rounded-md border border-border bg-surface-secondary/50 p-4 text-sm text-muted">
                {payload.excerpt_suppressed_reason ??
                  "No excerpt is available for this source."}
              </p>
            )}
            {payload.excerpt_suppressed_reason && payload.quote_text ? (
              <p className="mt-2 text-xs text-muted">
                {payload.excerpt_suppressed_reason}
              </p>
            ) : null}
          </section>

          <section aria-labelledby="evidence-source-heading">
            <h3
              id="evidence-source-heading"
              className="text-xs font-semibold uppercase tracking-[0.1em] text-muted"
            >
              Source
            </h3>
            <p className="mt-1 font-editorial text-lg font-semibold text-ink">
              {payload.source.title}
            </p>
            <dl className="mt-2 divide-y divide-border">
              <MetadataRow label="Authors">
                {payload.source.authors.length
                  ? payload.source.authors.join(", ")
                  : "Not recorded"}
              </MetadataRow>
              <MetadataRow label="Publisher">
                {payload.source.publisher ?? "Not recorded"}
              </MetadataRow>
              <MetadataRow label="Edition">
                {[payload.source.edition, payload.source.year]
                  .filter(Boolean)
                  .join(" · ") || "Not recorded"}
              </MetadataRow>
              <MetadataRow label="Location">
                {locationParts.length ? locationParts.join(" · ") : "Not recorded"}
              </MetadataRow>
              <MetadataRow label="Licence">
                {payload.source.license_name ?? "Not recorded"}
                {payload.source.license_url ? (
                  <>
                    {" · "}
                    <a
                      href={payload.source.license_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-blue underline underline-offset-2 hover:text-blue-deep"
                    >
                      Licence terms
                    </a>
                  </>
                ) : null}
              </MetadataRow>
              <MetadataRow label="Source link">
                {payload.source.url || payload.url ? (
                  <a
                    href={payload.source.url ?? payload.url ?? "#"}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue underline underline-offset-2 hover:text-blue-deep"
                  >
                    Open publisher page
                  </a>
                ) : (
                  "Not recorded"
                )}
              </MetadataRow>
            </dl>
          </section>

          <details className="rounded-md border border-border px-4 py-3 text-sm">
            <summary className="cursor-pointer font-medium text-ink">
              Verification details
            </summary>
            <dl className="mt-2 divide-y divide-border">
              <MetadataRow label="Method">
                {payload.verification_method.replaceAll("_", " ")}
              </MetadataRow>
              <MetadataRow label="Source version">
                {payload.version.version_label}
                {payload.version.is_current ? "" : " (superseded)"}
              </MetadataRow>
              <MetadataRow label="Text offsets">
                {payload.locator.char_start}–{payload.locator.char_end}
              </MetadataRow>
              <MetadataRow label="Excerpt SHA-256">
                <code className="text-xs break-all">{payload.quote_sha256}</code>
              </MetadataRow>
              <MetadataRow label="Version SHA-256">
                <code className="text-xs break-all">
                  {payload.version.content_sha256}
                </code>
              </MetadataRow>
            </dl>
          </details>

          <p className="text-xs text-muted">
            AQVERA checks every displayed excerpt against the stored text of this
            source version. The AI answer may paraphrase this evidence, but it
            cannot create source wording.
          </p>
        </div>
      ) : null}
    </Dialog>
  );
}
