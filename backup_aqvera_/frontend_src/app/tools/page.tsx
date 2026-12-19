"use client";

import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { AuthRequired } from "@/components/AuthRequired";
import { useAuth } from "@/components/AuthContext";
import { AcademicToolsLibrary } from "@/components/AcademicToolsLibrary";

export default function ToolsPage() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Shell>
        <PageContainer>
          <div className="mb-8 h-28 animate-pulse rounded bg-surface motion-reduce:animate-none" />
        </PageContainer>
      </Shell>
    );
  }

  if (!isAuthenticated) {
    return (
      <Shell>
        <AuthRequired description="This workspace could not finish loading. Retry to reconnect." />
      </Shell>
    );
  }

  return (
    <Shell>
      <PageContainer>
        <PageHeader
          eyebrow="Study tools"
          title="Academic Tools Library"
          description="Browse deterministic calculators across ten academic domains. Inventory counts shown are sample metadata; tool cards are illustrative previews and do not execute."
        />
        <AcademicToolsLibrary />
      </PageContainer>
    </Shell>
  );
}
