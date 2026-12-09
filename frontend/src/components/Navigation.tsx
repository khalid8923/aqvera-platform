"use client";

import { useEffect, useRef, useState } from "react";
import type { ReactElement } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { AQVERAHorizontalLogo } from "@/components/AQVERALogo";
import { useAuth } from "@/components/AuthContext";
import { StartConversationButton } from "@/components/StartConversationButton";
import { getSectionById } from "@/lib/sections";
import { cn } from "@/lib/cn";
import {
  BookIcon,
  CalculatorIcon,
  CardsIcon,
  ChartIcon,
  ChevronDownIcon,
  ChevronRightIcon,
  ClipboardIcon,
  CloseIcon,
  CompassIcon,
  DashboardIcon,
  FolderIcon,
  GraduationIcon,
  LibraryIcon,
  LogOutIcon,
  MenuIcon,
  NotebookIcon,
  SettingsIcon,
  UserIcon,
  type IconProps,
} from "@/components/Icons";

type IconComponent = (props: IconProps) => ReactElement;

interface NavItem {
  href: string;
  label: string;
  icon: IconComponent;
}

interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Workspace",
    items: [
      { href: "/dashboard", label: "Dashboard", icon: DashboardIcon },
      { href: "/courses", label: "Course Library", icon: BookIcon },
      { href: "/catalog", label: "Course Catalog", icon: LibraryIcon },
      { href: "/sections", label: "Academic Sections", icon: CompassIcon },
    ],
  },
  {
    label: "Study",
    items: [
      { href: "/learning", label: "Study overview", icon: GraduationIcon },
      { href: "/notes", label: "Notes", icon: NotebookIcon },
      { href: "/flashcards", label: "Flashcards", icon: CardsIcon },
      { href: "/assessments", label: "Assessments", icon: ClipboardIcon },
      { href: "/tools", label: "Academic Tools", icon: CalculatorIcon },
      { href: "/progress", label: "Progress", icon: ChartIcon },
    ],
  },
  {
    label: "Library",
    items: [{ href: "/resources", label: "Study resources", icon: FolderIcon }],
  },
];

const STATIC_LABELS: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/courses": "Course Library",
  "/catalog": "Course Catalog",
  "/sections": "Academic Sections",
  "/learning": "Study overview",
  "/notes": "Notes",
  "/flashcards": "Flashcards",
  "/assessments": "Assessments",
  "/tools": "Academic Tools",
  "/progress": "Progress",
  "/resources": "Study resources",
  "/settings": "Settings",
  "/onboarding": "Getting started",
  "/login": "Sign in",
  "/register": "Create account",
};

function isActivePath(pathname: string, href: string) {
  if (pathname === href) return true;
  return href !== "/dashboard" && pathname.startsWith(`${href}/`);
}

export function Breadcrumbs() {
  const pathname = usePathname();
  const crumbs: Array<{ label: string; href?: string }> = [];

  if (pathname.startsWith("/courses/")) {
    crumbs.push({ label: "Course Library", href: "/courses" }, { label: "Course workspace" });
  } else if (pathname.startsWith("/sections/")) {
    const section = getSectionById(pathname.split("/")[2] ?? "");
    crumbs.push(
      { label: "Academic Sections", href: "/sections" },
      { label: section?.label ?? "Section" }
    );
  } else if (pathname.startsWith("/chat/")) {
    crumbs.push({ label: "Dashboard", href: "/dashboard" }, { label: "Conversation" });
  } else if (pathname.startsWith("/assessments/")) {
    crumbs.push({ label: "Assessments", href: "/assessments" }, { label: "Attempt" });
  } else {
    crumbs.push({ label: STATIC_LABELS[pathname] ?? "AQVERA" });
  }

  return (
    <nav aria-label="Breadcrumb" className="min-w-0">
      <ol className="flex items-center gap-1.5 text-sm">
        {crumbs.map((crumb, index) => {
          const isLast = index === crumbs.length - 1;
          return (
            <li key={`${crumb.label}-${index}`} className="flex min-w-0 items-center gap-1.5">
              {index > 0 ? (
                <ChevronRightIcon size={14} className="shrink-0 text-muted/70" />
              ) : null}
              {crumb.href && !isLast ? (
                <Link
                  href={crumb.href}
                  className="truncate text-muted transition-colors hover:text-ink"
                >
                  {crumb.label}
                </Link>
              ) : (
                <span
                  aria-current={isLast ? "page" : undefined}
                  className="truncate font-medium text-ink"
                >
                  {crumb.label}
                </span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

function NavLink({
  item,
  pathname,
  onNavigate,
}: {
  item: NavItem;
  pathname: string;
  onNavigate?: () => void;
}) {
  const active = isActivePath(pathname, item.href);
  const Icon = item.icon;

  return (
    <Link
      href={item.href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={cn(
        "group flex items-center gap-3 rounded-md border-l-2 px-3 py-2.5 text-sm transition-colors",
        active
          ? "border-orange bg-orange-light font-semibold text-ink"
          : "border-transparent text-muted hover:bg-white/50 hover:text-ink"
      )}
    >
      <Icon
        size={18}
        className={cn(
          "shrink-0 transition-colors",
          active ? "text-orange-deep" : "text-muted group-hover:text-ink"
        )}
      />
      <span className="min-w-0 truncate">{item.label}</span>
    </Link>
  );
}

function NavSections({
  pathname,
  onNavigate,
}: {
  pathname: string;
  onNavigate?: () => void;
}) {
  return (
    <nav aria-label="Main navigation" className="space-y-6">
      {NAV_GROUPS.map((group) => (
        <div key={group.label}>
          <p className="px-3 pb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-muted">
            {group.label}
          </p>
          <div className="space-y-0.5">
            {group.items.map((item) => (
              <NavLink
                key={item.href}
                item={item}
                pathname={pathname}
                onNavigate={onNavigate}
              />
            ))}
          </div>
        </div>
      ))}
    </nav>
  );
}

function UserSummary({ compact = false }: { compact?: boolean }) {
  const { user } = useAuth();
  if (!user) return null;

  return (
    <div className={cn("flex min-w-0 items-center gap-3", compact && "gap-2.5")}>
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-blue-light/30 text-sm font-semibold text-blue-deep">
        {(user.full_name || user.email).charAt(0).toUpperCase()}
      </span>
      <span className="min-w-0">
        <span className="block truncate text-sm font-medium text-ink">
          {user.full_name || "Student"}
        </span>
        <span className="block truncate text-xs text-muted">{user.email}</span>
      </span>
    </div>
  );
}

function SignOutButton({ className, iconOnly = false }: { className?: string; iconOnly?: boolean }) {
  const { logout } = useAuth();
  return (
    <button
      type="button"
      onClick={() => void logout()}
      aria-label={iconOnly ? "Sign out" : undefined}
      className={cn(
        "inline-flex items-center gap-2 rounded-md px-2.5 py-2 text-sm text-muted transition-colors hover:bg-surface hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue",
        iconOnly && "h-9 w-9 justify-center px-0",
        className
      )}
    >
      <LogOutIcon size={17} />
      {iconOnly ? null : "Sign out"}
    </button>
  );
}

export function DesktopSidebar() {
  const pathname = usePathname();
  const { isAuthenticated, isLoading } = useAuth();

  return (
    <aside className="hidden shrink-0 border-r border-baby-blue bg-baby-blue md:flex md:w-64 md:flex-col lg:w-72">
      <div className="flex h-16 shrink-0 items-center border-b border-baby-blue-deep px-5 bg-baby-blue/50">
        <Link
          href={isAuthenticated ? "/dashboard" : "/"}
          className="rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
        >
          <AQVERAHorizontalLogo size={26} variant="light" />
        </Link>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-4">
        {!isLoading && isAuthenticated ? (
          <div className="mb-5">
            <StartConversationButton fullWidth size="sm" variant="primary" />
          </div>
        ) : null}

        <NavSections pathname={pathname} />

        <div className="mt-6 space-y-0.5 border-t border-baby-blue-deep pt-4">
          <NavLink
            item={{ href: "/settings", label: "Settings", icon: SettingsIcon }}
            pathname={pathname}
          />
        </div>
      </div>

      <div className="shrink-0 border-t border-baby-blue-deep p-3 bg-baby-blue/30">
        {isAuthenticated ? (
          <div className="flex items-center justify-between gap-2">
            <UserSummary compact />
            <SignOutButton iconOnly className="shrink-0" />
          </div>
        ) : (
          <Link
            href="/login"
            className="flex items-center justify-center rounded-md border border-border px-3 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface"
          >
            Sign in to continue
          </Link>
        )}
      </div>
    </aside>
  );
}

export function TopBar({
  onOpenDrawer,
  drawerOpen,
}: {
  onOpenDrawer: () => void;
  drawerOpen: boolean;
}) {
  const { isAuthenticated, isLoading } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!menuOpen) return;

    function handlePointerDown(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    }

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") setMenuOpen(false);
    }

    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [menuOpen]);

  return (
    <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center gap-3 border-b border-border bg-white/95 px-4 backdrop-blur sm:px-6">
      <button
        type="button"
        onClick={onOpenDrawer}
        className="-ml-1 flex h-10 w-10 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue md:hidden"
        aria-label="Open navigation"
        aria-expanded={drawerOpen}
        aria-controls="app-drawer"
      >
        <MenuIcon size={20} />
      </button>

      <Breadcrumbs />

      <div className="ml-auto flex items-center gap-2">
        {isLoading ? (
          <span className="text-xs text-muted">Loading account…</span>
        ) : isAuthenticated ? (
          <div className="relative" ref={menuRef}>
            <button
              type="button"
              onClick={() => setMenuOpen((open) => !open)}
              aria-expanded={menuOpen}
              aria-haspopup="true"
              aria-controls="account-menu"
              className="flex items-center gap-2 rounded-md border border-transparent px-1.5 py-1.5 text-sm text-ink transition-colors hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
            >
              <UserAvatar />
              <span className="hidden max-w-[12rem] truncate text-sm font-medium sm:block">
                <AccountName />
              </span>
              <ChevronDownIcon
                size={15}
                className={cn("hidden text-muted transition-transform sm:block", menuOpen && "rotate-180")}
              />
            </button>

            {menuOpen ? (
              <div
                id="account-menu"
                className="absolute right-0 top-full z-40 mt-2 w-64 overflow-hidden rounded-lg border border-border bg-white shadow-lg"
              >
                <div className="border-b border-border px-4 py-3">
                  <AccountName as="p" className="text-sm font-medium text-ink" />
                  <AccountEmail />
                </div>
                <div className="p-1.5">
                  <Link
                    href="/settings"
                    onClick={() => setMenuOpen(false)}
                    className="flex items-center gap-2.5 rounded-md px-3 py-2 text-sm text-muted transition-colors hover:bg-surface hover:text-ink"
                  >
                    <SettingsIcon size={17} />
                    Settings
                  </Link>
                  <Link
                    href="/onboarding"
                    onClick={() => setMenuOpen(false)}
                    className="flex items-center gap-2.5 rounded-md px-3 py-2 text-sm text-muted transition-colors hover:bg-surface hover:text-ink"
                  >
                    <UserIcon size={17} />
                    Getting started
                  </Link>
                  <SignOutButton className="w-full" />
                </div>
              </div>
            ) : null}
          </div>
        ) : (
          <>
            <Link
              href="/login"
              className="hidden rounded-md px-3 py-2 text-sm font-medium text-muted transition-colors hover:text-ink sm:block"
            >
              Sign in
            </Link>
            <Link
              href="/register"
              className="rounded-md bg-ink px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-deep focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue focus-visible:ring-offset-2"
            >
              Create account
            </Link>
          </>
        )}
      </div>
    </header>
  );
}

function UserAvatar() {
  const { user } = useAuth();
  return (
    <span className="flex h-8 w-8 items-center justify-center rounded-full bg-blue-light/30 text-xs font-semibold text-blue-deep">
      {(user?.full_name || user?.email || "?").charAt(0).toUpperCase()}
    </span>
  );
}

function AccountName({
  as: Tag = "span",
  className,
}: {
  as?: "span" | "p";
  className?: string;
}) {
  const { user } = useAuth();
  return <Tag className={className}>{user?.full_name || user?.email?.split("@")[0] || "Account"}</Tag>;
}

function AccountEmail() {
  const { user } = useAuth();
  return <p className="truncate text-xs text-muted">{user?.email}</p>;
}

export function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  const pathname = usePathname();
  const { isAuthenticated } = useAuth();
  const panelRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef(onClose);

  useEffect(() => {
    closeRef.current = onClose;
  }, [onClose]);

  useEffect(() => {
    if (!open) return;

    const previousFocus = document.activeElement as HTMLElement | null;
    const originalOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    const focusableSelector =
      'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])';
    const panel = panelRef.current;
    const firstFocusable = panel?.querySelector<HTMLElement>(focusableSelector);
    window.setTimeout(() => (firstFocusable ?? panel)?.focus(), 0);

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        closeRef.current();
        return;
      }

      if (event.key !== "Tab" || !panel) return;
      const focusable = Array.from(panel.querySelectorAll<HTMLElement>(focusableSelector));
      if (focusable.length === 0) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];

      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = originalOverflow;
      previousFocus?.focus?.();
    };
  }, [open]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 md:hidden">
      <div
        className="absolute inset-0 bg-ink/40 backdrop-blur-[2px]"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        id="app-drawer"
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-label="Application navigation"
        tabIndex={-1}
        className="absolute inset-y-0 left-0 flex w-[85%] max-w-xs flex-col border-r border-baby-blue-deep bg-baby-blue shadow-xl focus:outline-none"
      >
        <div className="flex h-16 items-center justify-between border-b border-baby-blue-deep px-4 bg-baby-blue/50">
          <Link
            href={isAuthenticated ? "/dashboard" : "/"}
            onClick={onClose}
            className="rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
          >
            <AQVERAHorizontalLogo size={26} variant="light" />
          </Link>
          <button
            type="button"
            onClick={onClose}
            className="flex h-10 w-10 items-center justify-center rounded-md text-muted transition-colors hover:bg-surface hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-blue"
            aria-label="Close navigation"
          >
            <CloseIcon size={20} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-3 py-4">
          {isAuthenticated ? (
            <div className="mb-5">
              <StartConversationButton fullWidth size="sm" variant="primary" />
            </div>
          ) : null}
          <NavSections pathname={pathname} onNavigate={onClose} />
          <div className="mt-6 space-y-0.5 border-t border-baby-blue-deep pt-4">
            <NavLink
              item={{ href: "/settings", label: "Settings", icon: SettingsIcon }}
              pathname={pathname}
              onNavigate={onClose}
            />
          </div>
        </div>

        <div className="shrink-0 border-t border-baby-blue-deep p-3 bg-baby-blue/30">
          {isAuthenticated ? (
            <div className="flex items-center justify-between gap-2">
              <UserSummary compact />
              <SignOutButton iconOnly className="shrink-0" />
            </div>
          ) : (
            <div className="space-y-2">
              <Link
                href="/login"
                onClick={onClose}
                className="flex items-center justify-center rounded-md border border-border px-3 py-2.5 text-sm font-medium text-ink transition-colors hover:bg-surface"
              >
                Sign in
              </Link>
              <Link
                href="/register"
                onClick={onClose}
                className="flex items-center justify-center rounded-md bg-ink px-3 py-2.5 text-sm font-medium text-white transition-colors hover:bg-blue-deep"
              >
                Create account
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
