"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { LinkButton } from "@/components/Button";
import { EmptyState } from "@/components/EmptyState";
import { Alert } from "@/components/Alert";
import { CompassIcon, SparkIcon, GraduationIcon } from "@/components/Icons";
import { useAuth } from "@/components/AuthContext";
import { useAdaptiveLearningApi } from "@/lib/api";
import { EduDomainHeader } from "@/components/EduDomainHeader";
import { EduDomainNavigation } from "@/components/EduDomainNavigation";
import { EduLearningPathCard } from "@/components/EduLearningPathCard";
import { EduEmptyState } from "@/components/EduEmptyState";
import type { DomainDetail } from "@/lib/api";

interface SavedPath {
  path_id: number;
  domain_key: string;
  domain_label: string;
  starting_level: string;
  status: string;
  created_at?: string;
}

export default function LearningPathsPage() {
  const { key } = useParams() as { key: string };
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();
  const api = useAdaptiveLearningApi();
  const [domain, setDomain] = useState<DomainDetail | null>(null);
  const [paths, setPaths] = useState<SavedPath[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDomain = useCallback(async () => {
    if (!isAuthenticated || !key) return;
    try {
      const domRes = await api.getDomain(key);
      setDomain(domRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load domain.");
    }
  }, [api, key, isAuthenticated]);

  const loadSavedPaths = useCallback(() => {
    if (!key) return;
    try {
      const saved = sessionStorage.getItem(`aqvera_paths_${key}`);
      if (saved) {
        const parsed = JSON.parse(saved) as SavedPath[];
        setPaths(parsed);
      }
    } catch {
      setPaths([]);
    }
  }, [key]);

  const savePath = useCallback((path: SavedPath) => {
    if (!key) return;
    try {
      const existing = paths.filter((p) => p.domain_key === key);
      const updated = [...existing.filter((p) => p.path_id !== path.path_id), path];
      sessionStorage.setItem(`aqvera_paths_${key}`, JSON.stringify(updated));
      setPaths(updated);
    } catch {
      // Ignore storage errors
    }
  }, [key, paths]);

  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    void (async () => {
      await loadDomain();
      loadSavedPaths();
      if (!cancelled) setLoading(false);
    })();
    return () => {
      cancelled = true;
    };
  }, [isAuthenticated, key, loadDomain, loadSavedPaths]);

  const generatePath = async () => {
    try {
      const next = await api.startDiagnostic({
        domain_key: key,
        educational_background: "",
        self_assessment: "",
      });
      if (next.completed && next.result) {
        const path = await api.generateLearningPath({
          domain_key: key,
          diagnostic_result_id: next.result.session_id,
        });
        const saved: SavedPath = {
          path_id: path.path_id,
          domain_key: key,
          domain_label: path.domain_label,
          starting_level: path.starting_level,
          status: path.status,
        };
        savePath(saved);
        router.push(`/learn/${key}/paths/${path.path_id}`);
      } else if (next.session_id) {
        router.push(`/learn/${key}/diagnostic/${next.session_id}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate learning path.");
    }
  };

  if (isLoading) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <div className="space-y-5">
            <div className="h-5 w-1/3 rounded-md bg-surface-secondary animate-pulse" />
            <div className="h-4 w-1/2 rounded-md bg-surface-secondary animate-pulse" />
          </div>
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Learning paths" title="Sign in to continue" />
          <div className="rounded-xl border border-dashed border-border bg-white px-6 py-14 text-center">
            <CompassIcon size={36} className="mb-4 text-baby-blue-deep" />
            <h2 className="font-editorial text-xl font-semibold text-ink">Sign in to view learning paths</h2>
            <p className="mt-2 text-sm text-muted">
              Sign in to see your learning paths and track your progress.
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

  if (error || !domain) {
    return (
      <Shell>
        <PageContainer width="7xl">
          <PageHeader eyebrow="Learning paths" title="Domain not found" />
          <Alert tone="error" title="Unable to load domain" className="mb-6">
            {error || "This field of study is not available."}
          </Alert>
          <div className="mt-6">
            <LinkButton href="/discover">Browse academic fields</LinkButton>
          </div>
        </PageContainer>
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer width="7xl">
        <EduDomainHeader domain={domain} status="ready" />

        <EduDomainNavigation
          domainKey={key}
          domainLabel={domain.label}
          active="paths"
        />

        <section className="mb-10">
          <div className="flex items-center justify-between gap-4 mb-5">
            <div>
              <h2 className="font-editorial text-2xl font-semibold text-ink">
                Learning paths
              </h2>
              <p className="text-sm text-muted">
                Personalized learning journeys based on your diagnostic results.
                Each path guides you through concepts at your assessed level.
              </p>
            </div>
            <Button variant="primary" onClick={generatePath} className="whitespace-nowrap">
              <SparkIcon size={16} className="mr-2" />
              Generate learning path
            </Button>
          </div>

          {paths.length === 0 ? (
            <EduEmptyState
              icon={<GraduationIcon size={22} />}
              title="No learning paths yet"
              description="Complete the diagnostic assessment to generate a personalized learning path for this field of study."
              action={
                <div className="flex flex-wrap justify-center gap-3">
                  <Button variant="primary" onClick={generatePath} className="whitespace-nowrap">
                    <SparkIcon size={16} className="mr-2" />
                    Start diagnostic
                  </Button>
                  <LinkButton href={`/learn/${key}`} variant="secondary">
                    Back to overview
                  </LinkButton>
                </div>
              }
            />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {paths.map((path) => (
                <EduLearningPathCard
                  key={path.path_id}
                  path={{
                    id: String(path.path_id),
                    label: path.domain_label,
                    description: `Starting level: ${path.starting_level}`,
                    subject: domain.label,
                    level: path.starting_level,
                    status: path.status,
                    courseCount: 0,
                    progress: 0,
                  }}
                />
              ))}
            </div>
          )}
        </section>
      </PageContainer>
    </Shell>
  );
}
