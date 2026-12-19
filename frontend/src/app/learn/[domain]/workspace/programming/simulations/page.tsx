"use client";

import Link from "next/link";
import { Shell } from "@/components/Shell";
import { PageContainer, PageHeader } from "@/components/PageHeader";
import { SimWorkspace } from "./components/SimWorkspace";

export default function ProgrammingSimulationsPage() {
  return (
    <Shell>
      <PageContainer>
        <PageHeader
          title="Simulations &amp; Visualizations"
          description="Interactive data structure and algorithm simulations for Programming students."
          actions={
            <Link
              href=".."
              className="inline-flex items-center gap-2 text-sm font-semibold text-baby-blue-text hover:text-baby-blue-deep underline"
            >
              Back to Programming
            </Link>
          }
        />
        <SimWorkspace />
      </PageContainer>
    </Shell>
  );
}
