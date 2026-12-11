# AQVERA — Accessibility Report

**Date:** 2026-12-10
**Scope:** WCAG 2.2 AA (axe-core automated) + manual observations

---

## 1. Automated axe-core results (FAIL)

`tests/ux-accessibility.spec.ts` runs axe with tags `wcag2a, wcag2aa, wcag21aa, wcag22aa` across 18 core pages, asserting **zero critical or serious violations**.

**Result: FAILED — 24 violations**, all `color-contrast`, found on the landing page (test stops at first failing page; other pages not fully reported).

| Violation ID | Help | Sample targets |
|--------------|------|----------------|
| `color-contrast` | Elements must meet minimum color contrast ratio thresholds | `.text-[10px]`, `.text-[11px].tracking-[0.12em]`, `.block.text-xs.truncate` |

All violations are insufficient color contrast on small text (10px/11px/`text-xs`). WCAG 2.2 AA requires ≥ 4.5:1 contrast for normal text (small text needs the full 4.5:1; only large text ≥18pt bold / ≥24pt may use 3:1).

**WCAG 2.2 AA: NOT met.** This confirms the README's honest "Partial" status. Do not claim full WCAG compliance from automated scans alone.

## 2. Manual observations

- Keyboard navigation: present (skip-to-content link, visible focus styles, `LangDirection` global RTL/LTR).
- Semantic structure: landmarks (banner, navigation, main, complementary), headings, aria labels present on core pages.
- Arabic RTL / English LTR: implemented globally; not exhaustively E2E-tested per locale.
- Loading / empty / error / success states: implemented on progress, lesson, assessment pages.
- Responsive: mobile drawer + Tailwind breakpoints implemented.

## 3. Accessibility remediation (required before any real-student trial)

| Item | Effort |
|------|--------|
| Fix color-contrast on small text (landing page, and audit all pages) | Low–Medium |
| Re-run axe-core after fixes; target zero critical/serious violations | Low |
| Manual keyboard + screen-reader spot checks | Medium |
| Verify focus visibility and contrast in both light/dark themes | Low |

## Conclusion

Accessibility is a **blocking gap** for a real-student trial: 24 color-contrast violations on the landing page alone. WCAG 2.2 AA compliance cannot be claimed. Remediate contrast ratios before inviting students who rely on assistive technologies or low-vision accommodations.
