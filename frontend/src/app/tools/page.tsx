"use client";

import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { Alert } from "@/components/Alert";
import { CardSkeletonGrid } from "@/components/Skeleton";
import { ToolBrowser } from "@/components/ToolLauncher";
import { useAuth } from "@/components/AuthContext";
import { AtomIcon, CalculatorIcon, CodeIcon, DnaIcon, FlaskIcon, ChartIcon } from "@/components/Icons";

const DOMAINS = [
  { label: "Programming", icon: CodeIcon },
  { label: "Statistics", icon: ChartIcon },
  { label: "Mathematics", icon: CalculatorIcon },
  { label: "Physics", icon: AtomIcon },
  { label: "Chemistry", icon: FlaskIcon },
  { label: "Biology", icon: DnaIcon },
];

export default function ToolsPage() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Shell>
        <PageContainer>
          <div className="mb-8 h-28 animate-pulse rounded bg-surface motion-reduce:animate-none" />
          <CardSkeletonGrid count={6} />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="Sign in to run deterministic academic tools and save results to your conversations." />
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer>
        <PageHeader
          eyebrow="Study tools"
          title="Academic Tools"
          description="Deterministic calculators for six academic domains. Every result reports its formula, values, units, and assumptions so you can check the working instead of trusting a black box."
          meta={
            <div className="flex flex-wrap gap-x-5 gap-y-2 text-xs text-muted">
              {DOMAINS.map((domain) => {
                const Icon = domain.icon;
                return (
                  <span key={domain.label} className="inline-flex items-center gap-1.5">
                    <Icon size={14} className="text-blue-deep" />
                    {domain.label}
                  </span>
                );
              })}
            </div>
          }
        />

        <Alert tone="info" title="How these tools run" className="mb-6">
          <p>
            Calculations run on AQVERA&apos;s server with validated inputs; they are not generated
            by a language model. Programming tools that compile or execute code require an approved
            Docker sandbox and are marked unavailable when it is not running.
          </p>
        </Alert>

        <ToolBrowser />
      </PageContainer>
    </Shell>
  );
}
