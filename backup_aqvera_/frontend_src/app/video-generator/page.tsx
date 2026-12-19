"use client";

import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { PlayIcon, CompassIcon, SparkIcon, AlertIcon } from "@/components/Icons";

export default function VideoGeneratorPage() {
  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="AI Video Explanations"
          title="Video generation"
          description="Generate a source-grounded educational video about a concept or lesson."
        />

        <Alert tone="info" className="mb-6" title="Not available with current infrastructure">
          AQVERA does not currently have a configured video-generation provider or
          rendering pipeline, so it cannot produce a playable educational video.
          No placeholder or simulated output is shown, per product policy.
        </Alert>

        <section className="rounded-xl border border-border bg-surface p-6">
          <h2 className="font-editorial text-lg font-semibold text-ink mb-3">Required integration</h2>
          <p className="mb-4 text-sm text-muted leading-relaxed">
            To enable video explanations, TASK 2 (or a later task) would need to wire:
          </p>
          <ul className="list-disc pl-5 space-y-2 text-sm text-muted mb-4">
            <li>A script-generation step (source-grounded, from academic references)</li>
            <li>A scene/visual generation step (diagrams, illustrations)</li>
            <li>A narration (TTS) step</li>
            <li>A video composition step (combine scenes + narration into a playable file)</li>
            <li>Storage and a playback URL for the generated video</li>
          </ul>
          <p className="text-sm text-muted">
            None of these capabilities are present in the current backend or
            provider configuration. Until they are added, the honest integration
            boundary is to report unavailability and guide the student to the
            text tutor, live tutor, or lesson instead.
          </p>
        </section>

        <div className="mt-8 flex flex-wrap gap-3">
          <LinkButton href="/tutor">Use the text tutor</LinkButton>
          <LinkButton href="/live-tutor">Try live voice</LinkButton>
          <LinkButton variant="secondary" href="/discover">Browse fields</LinkButton>
        </div>
      </PageContainer>
    </Shell>
  );
}
