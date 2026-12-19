"use client";

import Link from "next/link";
import { cn } from "@/lib/cn";
import {
  ChartIcon,
  CompassIcon,
  GraduationIcon,
  ExperimentIcon,
  PlayIcon,
} from "@/components/Icons";

interface EduDomainNavigationProps {
  domainKey: string;
  domainLabel: string;
  active?: "overview" | "paths" | "courses" | "workspace" | "discover";
  className?: string;
}

const NAV_ITEMS: Array<{
  key: EduDomainNavigationProps["active"];
  label: string;
  icon: (props: { size?: number; className?: string }) => React.ReactElement;
  href: (domainKey: string) => string;
}> = [
  {
    key: "overview",
    label: "Overview",
    icon: CompassIcon,
    href: (k) => `/learn/${k}`,
  },
  {
    key: "paths",
    label: "Learning paths",
    icon: GraduationIcon,
    href: (k) => `/learn/${k}/paths`,
  },
  {
    key: "courses",
    label: "Courses",
    icon: ChartIcon,
    href: (k) => `/courses?domain=${k}`,
  },
  {
    key: "workspace",
    label: "Workspace",
    icon: ExperimentIcon,
    href: (k) => `/learn/${k}/workspace`,
  },
];

export function EduDomainNavigation({
  domainKey,
  domainLabel,
  active = "overview",
  className,
}: EduDomainNavigationProps) {
  return (
    <nav
      aria-label={`${domainLabel} navigation`}
      className={cn(
        "flex flex-col lg:flex-row gap-1 rounded-xl border border-border bg-surface",
        className,
      )}
    >
      {NAV_ITEMS.map((item) => {
        const isActive = active === item.key;
        return (
          <Link
            key={item.key}
            href={item.href(domainKey)}
            aria-current={isActive ? "page" : undefined}
            className={cn(
              "flex items-center gap-2 px-4 py-3 text-sm font-medium transition-colors border-r border-r-transparent lg:border-r-0 last:lg:border-r-0",
              isActive
                ? "bg-blue-light text-blue-deep border-b-2 border-b-blue-deep lg:border-b-0 lg:border-r-2 lg:border-r-blue-deep"
                : "text-muted hover:bg-surface hover:text-ink hover:border-blue/40",
            )}
          >
            <item.icon size={16} className={cn("shrink-0", isActive ? "text-blue-deep" : "text-muted/60")} />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
