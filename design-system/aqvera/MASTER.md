# MASTER.md

# AQVERA Design System — Master Source of Truth

Status: DECIDED

This file is the single source of truth for AQVERA's visual design. All page-specific files define only justified exceptions to this master system. No new design language, unrelated colors, new typography pairings, or arbitrary spacing may be introduced without documenting and approving the design decision.

## Design source

Generated with input from UI/UX Pro Max (Next.js/React/Tailwind stack). Visual distribution: 60% white, 30% baby blue, 10% orange. The legacy sage/terracotta/paper (yellow/beige/sage) palette has been fully removed.

## Design personality

Academic, calm, trustworthy, clear. Minimalism & Swiss Style influence: spacious, functional, high contrast, geometric, grid-based, essential. Variance 3/10 (centered/minimal), Motion 4/10 (standard), Density 4/10 (standard).

## Semantic color roles

All colors defined as CSS variables and Tailwind tokens. These are the only colors permitted in AQVERA UI.

| Role | Token | Value | Usage |
|------|-------|-------|-------|
| ink (primary foreground) | `--color-ink` / `ink` | `#17324D` | Headings, body text, primary buttons |
| navy (deep blue) | `--color-navy` / `navy` | `#0F172A` | Hover states, secondary emphasis |
| background (page) | `--color-background` / `background` | `#FFFFFF` | Page background — pure white |
| white | `--color-white` / `white` | `#FFFFFF` | Cards, surfaces, dialogs |
| surface (card base) | `--color-surface` / `surface` | `#FFFFFF` | Elevated surfaces, hovered rows |
| surface-secondary | `--color-surface-secondary` / `surface-secondary` | `#F0F7FF` | Secondary surfaces — soft baby blue tint |
| baby-blue | `--color-baby-blue` / `baby-blue` | `#BFE7FF` | Sections, panels, navigation, secondary backgrounds (30%) |
| baby-blue-deep | `--color-baby-blue-deep` / `baby-blue-deep` | `#90CAF9` | Baby blue hover, active states |
| baby-blue-text | `--color-baby-blue-text` / `baby-blue-text` | `#1565C0` | Baby blue text emphasis |
| blue (primary brand) | `--color-blue` / `blue` | `#2563EB` | Links, focus rings, accents |
| blue-deep | `--color-blue-deep` / `blue-deep` | `#1D4ED8` | Link hover, focus ring deep |
| blue-light | `--color-blue-light` / `blue-light` | `#EFF6FF` | Light blue accent backgrounds |
| orange (accent) | `--color-orange` / `orange` | `#C65A2E` | Important actions, selective highlights (10%) |
| orange-deep | `--color-orange-deep` / `orange-deep` | `#8F3A18` | Accessible orange text, hover states, deeper emphasis |
| orange-light | `--color-orange-light` / `orange-light` | `#FFF1E8` | Soft orange surfaces, subtle accents |
| muted | `--color-muted` / `muted` | `#64748B` | Helper text, secondary labels |
| border | `--color-border` / `border` | `#DCEAF3` | Borders, dividers |
| success | `--color-success` / `success` | `#059669` | Success states (semantic only) |
| success-light | `--color-success-light` / `success-light` | `#ECFDF5` | Success backgrounds |

### Semantic role mapping (do not add new roles without approval)

| Semantic role | Maps to | Notes |
|---------------|---------|-------|
| foreground / body text | ink | |
| background / page | background | Pure white |
| card / surface base | surface | Pure white |
| secondary surface | surface-secondary | Baby blue tint |
| navigation / sidebar | baby-blue | 30% distribution |
| border | border | |
| focus ring | blue | |
| primary action (CTA) | orange | bg-orange-fill text-white — WCAG AA large text contrast (4.3:1) |
| primary action hover | orange-deep | |
| selective emphasis / highlight | orange | bg-orange text-ink — 10% max |
| destructive / danger | orange-deep | Outline style: bg-white text-orange border border-orange — Never color-only; pair with text |
| muted / helper | muted | |
| success | success | Semantic only — bg-success-fill text-success-text |
| error / warning | orange-deep | Semantic only |

## Typography

| Role | Font | Variable | Fallback | Usage |
|------|------|----------|----------|-------|
| Sans (body/UI) | Inter | `--font-inter` | ui-sans-serif, system-ui, sans-serif | Body, UI, labels, buttons |
| Editorial (headings) | Crimson Text | `--font-editorial` | ui-serif, Georgia, serif | Headings, display text |

- Weights: Inter 400/500/600; Crimson Text 400/600.
- No new font pairings may be introduced without approval.
- Fonts loaded via `next/font/google` (self-hosted, zero layout shift) in `layout.tsx`.

## Spacing

| Token | Value | Usage |
|-------|-------|-------|
| 1 | 0.25rem | tight gaps |
| 2 | 0.5rem | compact gaps |
| 3 | 0.75rem | standard small gaps |
| 4 | 1rem | standard section padding |
| 5 | 1.25rem | |
| 6 | 1.5rem | |
| 8 | 2rem | section padding |
| 10 | 2.5rem | |
| 12 | 3rem | |
| 16 | 4rem | large section padding |
| 20 | 5rem | |
| 24 | 6rem | |

No arbitrary spacing values outside this scale without approval.

## Layout grid

| Max-width container: `container` = 1200px. |
| Prose max-width: `prose` = 65ch. |
| Editorial max-width: `editorial` = 720px. |
| Page content centered with `max-w-6xl` / `max-w-5xl` / `max-w-3xl` per page type. |
| Mobile-first: default styles for narrow screens; enhance with `md:` (≥768px), `lg:` (≥1024px), `xl:` (≥1280px). |

## Radii

| Token | Value | Usage |
|-------|-------|-------|
| sm | 0.375rem | small elements, badges |
| md | 0.5rem | buttons, inputs, cards |
| lg | 0.75rem | modals, large cards |
| xl | 1rem | large cards, dialogs |

## Borders

| Role | Value | Usage |
|------|-------|-------|
| border | `#DCEAF3` | default borders, dividers |
| focus ring | `#2563EB` (blue) | 2px ring on focus |
| active border | blue | selected states |
| navigation border | `#BFE7FF` | sidebar/navigation divider |

## Elevation

- Cards: `border border-border` + subtle shadow on hover.
- Dialogs: `shadow-xl` + `border border-border`.
- Floating AI launcher: `shadow-lg` + `shadow-orange/20`.
- No heavy drop shadows; elevation via border + surface color + subtle shadow.

## Icons

- SVG only. No emojis as icons.
- Brand mark: AQVERA geometric symbol (A peak + open book + ascending chevron) in ink, blue, and orange.
- Directional icons (chevrons, arrows) mirrored for Arabic RTL.
- Non-directional icons (charts, math, logos, play) NOT mirrored.
- All icon buttons have `aria-label`.

## Motion

- Subtle hover transitions 150–300ms.
- Stagger list (standard): 300–450ms, easing back.out(1.4), only on load/scroll.
- Respect `prefers-reduced-motion: reduce` — skip non-essential motion, render final state immediately.
- No decorative animation; motion conveys state change or relationship only.

## Responsive behavior

| Breakpoint | Width | Behavior |
|------------|-------|----------|
| Mobile | 360–390px | Single column, hamburger/drawer nav, stacked cards, full-width dialogs |
| Tablet | 768px | `md:` — 2-column grids, collapsible sidebar |
| Laptop | 1024px | `lg:` — persistent sidebar, 3-column grids |
| Desktop | 1280px | `xl:` — full layout, max-w-5xl/6xl |
| Wide | 1440px | Layout caps at 1200px container |

## Component variants

- Buttons: primary (bg-orange text-ink, hover:bg-orange-deep — WCAG AA 5.2:1), secondary (border border-border text-ink, hover:bg-surface-secondary), danger (bg-white text-orange-deep border border-orange-deep, hover:bg-orange-light — outline style for WCAG AA), ghost (text-muted, hover:bg-surface-secondary), link (underline, text-ink).
- Inputs: `border border-border rounded-md focus:border-blue focus:outline-none focus:ring-2 focus:ring-blue/40`.
- Cards: `bg-white border border-border rounded-xl p-6`.
- Badges: inline-flex, rounded, px-2 py-1, text-xs font-medium (neutral: bg-white text-ink border border-border; warm: bg-orange-light text-orange-deep border border-orange/40; outline: bg-transparent text-muted border border-border; baby-blue: bg-baby-blue text-baby-blue-text border border-baby-blue/40).
- Dialogs: fixed centered, bg-white rounded-xl p-8, shadow-xl, border border-border, role="dialog" aria-modal.

## Interaction states

- Default, hover, focus (visible ring), active, disabled, loading, error, success.
- Focus ring: `focus:ring-2 focus:ring-blue focus:outline-none`.
- Disabled: opacity-reduced, not focusable, no hover.

## Loading states

- Skeletons: `bg-surface-secondary` with `animate-pulse` (disabled under `prefers-reduced-motion`).
- Spinners: blue, inline, accessible with `aria-busy`.
- Progress bars: `bg-surface-secondary` track with `bg-blue` fill.

## Error states

- Error alerts: `bg-orange-light/60 border border-orange-deep/40` with `bg-orange-deep text-white` icon.
- Error text: ink foreground, orange-deep for emphasis.
- No raw stack traces; human-friendly language with retry actions.

## Page-specific exceptions

Page-specific files under `pages/` define only justified exceptions to this master. Each exception must be documented with a reason.

(End of file - total 169 lines)