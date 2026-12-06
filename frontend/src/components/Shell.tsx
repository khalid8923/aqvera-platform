"use client";

import { useState } from "react";
import { DesktopSidebar, MobileDrawer, TopBar } from "@/components/Navigation";
import { AiLauncher } from "@/components/AiLauncher";
import { AiPanel } from "@/components/AiPanel";
import { ToastViewport } from "@/components/Toast";

export function Shell({
  children,
  padded = true,
  courseId,
}: {
  children: React.ReactNode;
  padded?: boolean;
  courseId?: number | null;
}) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [aiPanelOpen, setAiPanelOpen] = useState(false);

  return (
    <div className="min-h-screen bg-background text-ink md:flex">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-md focus:bg-ink focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-white"
      >
        Skip to content
      </a>

      <DesktopSidebar />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar onOpenDrawer={() => setDrawerOpen(true)} drawerOpen={drawerOpen} />
        <main id="main-content" tabIndex={-1} className="flex-1 focus:outline-none">
          {padded ? (
            <div className="px-4 py-6 sm:px-6 lg:px-8 lg:py-8">{children}</div>
          ) : (
            children
          )}
        </main>
      </div>

      <MobileDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />

      <AiLauncher onOpen={() => setAiPanelOpen(true)} />
      {aiPanelOpen ? (
        <AiPanel open={aiPanelOpen} onClose={() => setAiPanelOpen(false)} courseId={courseId ?? undefined} />
      ) : null}
      <ToastViewport />
    </div>
  );
}
