"use client";

import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { Alert } from "@/components/Alert";
import { EmptyState } from "@/components/EmptyState";
import { Volume2Icon, CompassIcon, AlertIcon } from "@/components/Icons";

export default function PodcastGeneratorPage() {
  return (
    <Shell>
      <PageContainer width="7xl">
        <PageHeader
          eyebrow="AI Podcast Generation"
          title="Podcast generation"
          description="Generate an educational audio episode about a concept or lesson."
        />

        <Alert tone="info" className="mb-6" title="Not available with current infrastructure">
          AQVERA does not currently have a configured audio-generation provider
          or rendering pipeline, so it cannot produce a playable podcast episode.
          No fake audio player or simulated output is shown, per product policy.
        </Alert>

        <section className="rounded-xl border border-border bg-surface p-6">
          <h2 className="font-editorial text-lg font-semibold text-ink mb-3">Required integration</h2>
          <p className="mb-4 text-sm text-muted leading-relaxed">
            To enable podcast generation, a later task would need to wire:
          </p>
          <ul className="list-disc pl-5 space-y-2 text-sm text-muted mb-4">
            <li>A structured educational script (single-host or two-host format)</li>
            <li>A narration/TTS step using configured voices</li>
            <li>Audio assembly into a complete episode file</li>
            <li>Storage and a real playable audio URL</li>
          </ul>
          <p className="text-sm text-muted">
            The existing voice subsystem only supports batch speech-to-text and
            text-to-speech (see Live AI Tutor). It does not assemble full audio
            episodes. Until a real audio pipeline exists, the honest boundary is
            to report unavailability and direct the student to available modes.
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
