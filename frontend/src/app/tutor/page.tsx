"use client";

import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { AiTutorPane } from "@/components/AiTutorPane";
import { useAuth } from "@/components/AuthContext";
import { CompassIcon } from "@/components/Icons";

export default function TutorPage() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="rounded-xl border border-border bg-white p-5 animate-pulse">
            <div className="h-5 w-1/3 rounded-md bg-surface-secondary" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="AI Tutor" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to use the AI tutor</h2>
            <p className="mt-2 text-sm text-muted">
              Ask questions, get explanations, and work through problems with
              AQVERA's source-grounded AI tutor.
            </p>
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
          eyebrow="AI Tutor"
          title="Ask the tutor"
          description="Context-aware teaching across any academic domain. The tutor knows your level, current topic, and learning path, and cites sources where evidence exists."
        />
        <AiTutorPane domainKey="" domainLabel="General" open />
        <div className="mt-8">
          <LinkButton href="/discover">Browse academic fields</LinkButton>
        </div>
      </PageContainer>
    </Shell>
  );
}
