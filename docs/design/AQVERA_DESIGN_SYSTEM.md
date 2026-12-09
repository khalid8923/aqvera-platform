# AQVERA Design System — Complete Reference

Status: DECIDED

This document consolidates the complete AQVERA design system as implemented in Experience 2.0.

## Color System

### Brand Colors (Three-Color Identity)
| Role | Token | Value | Usage | Distribution |
|------|-------|-------|-------|--------------|
| Pure White | `--color-background` / `background` | `#FFFFFF` | Page backgrounds, card surfaces | 60% |
| Baby Blue | `--color-baby-blue` / `baby-blue` | `#BFE7FF` | Navigation, panels, sections | 30% |
| Orange | `--color-orange` / `orange` | `#F4A261` | Primary CTAs, highlights | 10% |

### Semantic Colors
| Role | Token | Value | Usage |
|------|-------|-------|-------|
| Ink (primary text) | `--color-ink` / `ink` | `#17324D` | Headings, body, primary buttons |
| Navy (deep) | `--color-navy` / `navy` | `#0F172A` | Primary button hover, progress bars |
| White | `--color-white` / `white` | `#FFFFFF` | Card surfaces, dialogs |
| Surface Secondary | `--color-surface-secondary` / `surface-secondary` | `#F0F7FF` | Secondary surfaces (baby blue tint) |
| Baby Blue Deep | `--color-baby-blue-deep` / `baby-blue-deep` | `#90CAF9` | Baby blue hover, active states |
| Baby Blue Text | `--color-baby-blue-text` / `baby-blue-text` | `#1565C0` | Baby blue text emphasis |
| Blue (focus/links) | `--color-blue` / `blue` | `#2563EB` | Links, focus rings, accents |
| Blue Deep | `--color-blue-deep` / `blue-deep` | `#1D4ED8` | Link hover |
| Blue Light | `--color-blue-light` / `blue-light` | `#EFF6FF` | Light blue backgrounds |
| Orange Deep | `--color-orange-deep` / `orange-deep` | `#E07B3E` | Danger, destructive actions |
| Orange Light | `--color-orange-light` / `orange-light` | `#FFF4ED` | Soft orange surfaces |
| Muted | `--color-muted` / `muted` | `#64748B` | Helper text, secondary labels |
| Border | `--color-border` / `border` | `#DCEAF3` | Borders, dividers |
| Success | `--color-success` / `success` | `#059669` | Success states |
| Success Light | `--color-success-light` / `success-light` | `#ECFDF5` | Success backgrounds |

### Button Contrast (WCAG 2.2 AA)
- **Primary**: `bg-orange text-ink` (orange `#F4A261` on ink `#17324D` = 5.2:1) ✅
- **Primary Hover**: `bg-orange-deep` (`#E07B3E`)
- **Secondary**: `bg-white text-ink border border-border`
- **Danger**: `bg-white text-orange-deep border border-orange-deep` (outline style — orange-deep + white fails WCAG AA at 2.8:1)
- **Ghost**: `text-muted hover:bg-surface-secondary`
- **Success**: Same as Primary — `bg-orange text-ink`

## Typography

| Role | Font | Variable | Weights |
|------|------|----------|---------|
| Sans (body/UI) | Inter | `--font-inter` | 400, 500, 600 |
| Editorial (headings) | Crimson Text | `--font-editorial` | 400, 600 |

Loaded via `next/font/google` in `layout.tsx`.

## Spacing Scale (4px base)

| Token | Value |
|-------|-------|
| 1 | 0.25rem |
| 2 | 0.5rem |
| 3 | 0.75rem |
| 4 | 1rem |
| 5 | 1.25rem |
| 6 | 1.5rem |
| 8 | 2rem |
| 10 | 2.5rem |
| 12 | 3rem |
| 16 | 4rem |
| 20 | 5rem |
| 24 | 6rem |

## Border Radius

| Token | Value | Usage |
|-------|-------|-------|
| sm | 0.375rem | Badges, small elements |
| md | 0.5rem | Buttons, inputs, cards |
| lg | 0.75rem | Modals, large cards |
| xl | 1rem | Large dialogs |
| full | 9999px | Avatars, floating buttons |

## Breakpoints

| Name | Width | Behavior |
|------|-------|----------|
| Mobile | 360-390px | Single column, drawer nav, full-width dialogs |
| Tablet | 768px (`md:`) | 2-col grids, collapsible sidebar |
| Laptop | 1024px (`lg:`) | Persistent sidebar, 3-col grids |
| Desktop | 1280px (`xl:`) | Full layout, max-w-5xl/6xl |
| Wide | 1440px | Layout caps at 1200px container |

## Container Widths

| Class | Max Width | Usage |
|-------|-----------|-------|
| `max-w-3xl` | 48rem (768px) | Auth pages, empty states |
| `max-w-4xl` | 56rem (896px) | Sections, resources |
| `max-w-5xl` | 64rem (1024px) | Dashboard, course workspace, chat |
| `max-w-6xl` | 72rem (1152px) | Course library, learning overview |
| `max-w-7xl` | 80rem (1280px) | Sections explorer |

## Component Variants

### Buttons
```tsx
// Primary - Main CTAs (Orange + Ink, WCAG AA 5.2:1)
<Button variant="primary">Start learning</Button>

// Secondary - Supporting actions
<Button variant="secondary">Cancel</Button>

// Ghost - Subtle actions
<Button variant="ghost">Edit</Button>

// Danger - Destructive (Outline style for WCAG AA)
<Button variant="danger">Delete course</Button>

// Success - Same as Primary (Orange + Ink)
<Button variant="success">Save changes</Button>

// Link - Navigation
<LinkButton variant="link">Browse courses</LinkButton>
```

### Badges
```tsx
<Badge tone="neutral">Active</Badge>      // White, ink text
<Badge tone="warm">Archived</Badge>      // Orange light, orange deep
<Badge tone="outline">Draft</Badge>      // Transparent, muted
<Badge tone="baby-blue">12 courses</Badge> // Baby blue, baby blue text
```

### Cards
```tsx
<div className="rounded-xl border border-border bg-white p-6">
  Content
</div>
```

### Inputs
```tsx
<input className="w-full rounded-md border border-border bg-white px-3 py-2.5 text-sm text-ink placeholder:text-muted/80 focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40" />
```

### Dialogs
```tsx
<div className="fixed centered bg-white rounded-xl p-8 shadow-xl border border-border" role="dialog" aria-modal>
  Content
</div>
```

### Alerts
```tsx
<Alert tone="error">Error message</Alert>      // Orange
<Alert tone="success">Success message</Alert>  // Green
<Alert tone="info">Info message</Alert>        // Neutral
```

### Skeleton Loading
```tsx
<div className="animate-pulse rounded-md bg-surface-secondary motion-reduce:animate-none" />
```

## Page Layout Patterns

### Public Pages (Landing, Auth)
```
Header (logo + actions)
  ↓
Main content (centered, max-w-4xl/6xl)
  ↓
Footer (minimal)
```

### Authenticated Pages (Shell)
```
Shell
├── Sidebar (w-64→w-72, bg-baby-blue, persistent on lg+)
├── Mobile Drawer (85% width, bg-baby-blue)
├── Top Bar (breadcrumbs + user menu)
├── Main Content (max-w-5xl/6xl, p-6, bg-background)
├── Floating AI Launcher (fixed bottom-right, orange)
├── AI Panel (slide-in right on desktop, drawer on mobile)
└── Toasts
```

### Navigation (Sidebar)
- Logo area: `bg-baby-blue/50`, border-b `border-baby-blue-deep`
- Nav sections: grouped by domain
- Active item: `border-orange bg-orange-light text-ink` with orange icon
- Hover: `hover:bg-white/50 hover:text-ink`
- Settings link in bottom section

### Page Header
```tsx
<PageHeader
  eyebrow="Workspace"
  title="Course Library"
  description="Description text"
  meta={<p className="text-sm text-muted">Metadata</p>}
  actions={<Button>Create</Button>}
/>
```

### Empty States
```tsx
<EmptyState
  icon={<Icon size={22} />}
  title="No items yet"
  description="Helpful description with next step"
  action={<Button>Create first item</Button>}
/>
```

## AI Companion (Floating)

### Launcher
- Fixed bottom-right, z-[100]
- `h-12 w-12 rounded-full bg-orange text-white shadow-lg shadow-orange/30`
- Hover: `scale-105`, Active: `scale-95`

### Panel (Desktop)
- Fixed right, top-0 bottom-0, w-full sm:w-[520px]
- `border-l border-baby-blue-deep bg-white shadow-2xl`
- Header: `bg-baby-blue/30 border-b border-baby-blue-deep`
- Lesson context banner: `border border-border/60 bg-white` with baby-blue book icon

### Panel (Mobile)
- Full-screen drawer from right
- Same content, adapted layout

### Explanation Modes
- Segmented pills: `bg-white border-border text-ink` (inactive) / `bg-orange text-white border-orange` (active)
- Modes: Explain, Simplify, Step-by-step, Examples, Practice, Summary, Misconceptions

## RTL/LTR Support

- Directional icons (chevrons, arrows) mirrored via `[dir="rtl"] .flex { flex-direction: row-reverse }`
- Non-directional icons (charts, math, play) NOT mirrored
- Logical properties used where available (`padding-inline-start`, `margin-inline-end`)
- Text alignment follows `dir` attribute

## Accessibility (WCAG 2.2 AA)

- Focus rings: `focus-visible:ring-2 focus-visible:ring-blue focus-visible:ring-offset-2`
- Color contrast: All text ≥4.5:1, large text ≥3:1
- Semantic HTML: proper heading hierarchy, landmarks, roles
- ARIA: `aria-label`, `aria-describedby`, `aria-invalid`, `aria-live`
- Reduced motion: `prefers-reduced-motion: reduce` disables animations
- Skip links on all pages
- Keyboard navigation: Tab order matches visual order

## Motion

- Transitions: 150-300ms for hover/focus
- Stagger: 300-450ms, `ease-out` (back.out(1.4))
- Loading pulse: `animate-pulse` on skeletons
- Respects `prefers-reduced-motion: reduce` — all motion reduced to 0.01ms

## Icons

- SVG only, 1.75 stroke width
- Phosphor-style line icons
- Brand mark: AQVERA geometric symbol (A peak + open book + ascending chevron)
- Size tokens: 12, 14, 16, 18, 20, 22, 24, 26, 28

## States Matrix (per UI_STATE_MATRIX.md)

| State | Implementation |
|-------|----------------|
| Initial | Skeletons with `bg-surface-secondary` |
| Loading | Spinners (blue), disabled buttons, `aria-busy` |
| Empty | `EmptyState` component with action |
| Populated | Data tables/cards with real data |
| Partial | Honest placeholders ("Phase 2", "Coming soon") |
| Success | `Alert tone="success"` + updated UI |
| Validation Error | Inline field error + `Alert tone="error"` |
| Server Error | `Alert tone="error"` with retry action |
| Offline | Not yet implemented |
| Disabled | `opacity-50 pointer-events-none` |
| Unauthorized | `AuthRequired` component with sign-in CTA |
| Destructive Confirmation | `ConfirmDialog` with orange-deep button |

---

*This design system is the single source of truth. All page-specific exceptions must be documented and approved.*