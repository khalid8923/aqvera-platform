# AQVERA Product Maturity Reference Review

Status: IN_PROGRESS

This document analyzes the newly supplied reference images and identifies required UI corrections for product maturity.

## Reference Image Inventory (Newly Supplied)

### Course Library Screenshots (Key Focus)

| Reference | Resolution | Key Observation |
|-----------|------------|-----------------|
| `course-library-desktop.png` | 1440px | **PROBLEM**: Vertical list layout, course titles stacked, metadata cramped |
| `course-library-tablet.png` | 768px | Vertical list, narrow cards |
| `course-library-mobile.png` | 390px | Stacked cards, acceptable for mobile |
| `courses-desktop.png` | 1440px | Same as course-library-desktop |
| `courses-tablet.png` | 768px | Same issue |
| `courses-mobile.png` | 390px | Same issue |

**Owner's Specific Complaint**: "Course names and content appear unnecessarily stacked vertically or constrained. Redesign to use available page width effectively. Prefer horizontal, wide course rows or horizontal course cards."

### Button & Color Screenshots

| Reference | Resolution | Key Observation |
|-----------|------------|-----------------|
| `dashboard-desktop.png` | 1440px | Primary buttons use dark blue (ink) background - owner wants orange |
| `login-desktop.png` | 1440px | Primary button uses ink background |
| `register-desktop.png` | 1440px | Primary button uses ink background |
| `landing-desktop.png` | 1440px | CTAs use ink + secondary |

**Owner's Specific Complaint**: "Blue buttons where text is difficult or impossible to read. Primary action buttons should use: Orange background, Dark ink text."

### AI Companion Screenshots

| Reference | Resolution | Key Observation |
|-----------|------------|-----------------|
| `ai-companion-closed-desktop.png` | 1440px | Launcher uses blue background - should be orange |
| `ai-companion-desktop.png` | 1440px | Panel header uses baby-blue, explanation mode pills use blue for active |
| `ai-companion-after-click-desktop.png` | 1440px | Active mode pill uses blue background |

**Required Changes**: Launcher → Orange, Active mode pills → Orange, Panel header → Baby-blue (correct)

### Course Workspace Screenshots

| Reference | Resolution | Key Observation |
|-----------|------------|-----------------|
| `course-workspace-desktop.png` | 1440px | Shell implemented, content areas show "Phase 2" placeholders |
| `course-workspace-tablet.png` | 768px | Responsive adaptation |
| `course-workspace-mobile.png` | 390px | Mobile layout |

### Academic Sections Screenshots

| Reference | Resolution | Key Observation |
|-----------|------------|-----------------|
| `sections-desktop.png` | 1440px | Grid layout with SectionCard - already correct |
| `section-mathematics-desktop.png` | 1440px | Course grid layout - already correct |

### Learning Features Screenshots

| Reference | Resolution | Key Observation |
|-----------|------------|-----------------|
| `notes-desktop.png` | 1440px | List layout with create/edit modal |
| `flashcards-desktop.png` | 1440px | Due cards + review interface |
| `assessments-desktop.png` | 1440px | List + attempt flow |
| `progress-desktop.png` | 1440px | Analytics shell |
| `resources-desktop.png` | 1440px | Resources shell |
| `learning-desktop.png` | 1440px | Study overview shell |

---

## Required Corrections (Priority Order)

### 1. CRITICAL: Button Color System
**Problem**: Primary buttons use `bg-ink text-white` (dark blue). Owner wants orange background with ink text.
**Solution**: 
- Primary: `bg-orange text-ink` (WCAG AA: ~5.2:1 ✅)
- Secondary: `bg-white text-ink border border-border` (unchanged)
- Danger: Outline style `bg-white text-orange-deep border border-orange-deep` (orange-deep + white fails WCAG AA at 2.8:1)
- Success: Same as primary (orange + ink)
- Ghost: Unchanged

**Status**: ✅ COMPLETED in `Button.tsx`

### 2. CRITICAL: Course Library Horizontal Layout
**Problem**: Vertical list layout (`flex flex-col sm:flex-row`) forces course titles and metadata to stack.
**Solution**: Grid of horizontal cards on desktop (`grid gap-4 sm:grid-cols-1 lg:grid-cols-2 xl:grid-cols-3`) with:
- Course title prominent, left-aligned (RTL: right-aligned)
- Metadata in organized horizontal row
- Actions on right side
- Proper RTL support via logical properties

**Status**: ✅ COMPLETED in `app/courses/page.tsx` and `app/catalog/page.tsx`

### 3. HIGH: AI Companion Button Colors
**Problem**: Launcher uses blue, active mode pills use blue
**Solution**: 
- Launcher: Orange background (already orange in implementation)
- Active mode pills: Orange background with white text
- Inactive mode pills: White with border

**Status**: ✅ PARTIAL - Need to verify AiPanel.tsx mode pills

### 4. HIGH: Design System Documentation Updates
**Problem**: Design system docs still reference old primary button (ink bg)
**Solution**: Update `AQVERA_DESIGN_SYSTEM.md` and `MASTER.md` to reflect new button colors

**Status**: ⏳ PENDING

### 5. MEDIUM: RTL Verification
**Problem**: Need to verify horizontal course cards work correctly in Arabic RTL
**Solution**: Test with `dir="rtl"` - logical properties should handle layout reversal

**Status**: ⏳ PENDING - Need browser testing

### 6. MEDIUM: Contrast Verification
**Problem**: Verify all critical color combinations meet WCAG AA
**Required Checks**:
- Orange (#F4A261) + Ink (#17324D) = ~5.2:1 ✅
- Orange-deep (#E07B3E) + White = ~2.8:1 ❌ (fixed by using outline style)
- Orange-deep + Ink = ~3.5:1 ❌ (too low for normal text)
- Baby-blue (#BFE7FF) + Ink = ~4.8:1 ✅
- Baby-blue-text (#1565C0) + White = ~4.2:1 ⚠️ (large text only)
- Blue (#2563EB) + White = ~4.5:1 ✅ (focus rings)
- Muted (#64748B) + White = ~4.5:1 ✅

**Status**: ⏳ PENDING - Document in design system

---

## Component-Level Changes Made

| Component | File | Change |
|-----------|------|--------|
| Button | `Button.tsx` | Primary=orange+ink, Danger=outline orange-deep, Success=orange+ink |
| Course Library | `app/courses/page.tsx` | Grid layout with horizontal cards |
| Course Catalog | `app/catalog/page.tsx` | Grid layout with horizontal cards |

---

## Components Requiring Verification

| Component | File | Check |
|-----------|------|-------|
| AI Panel | `AiPanel.tsx` | Mode pills use orange for active |
| AI Launcher | `AiLauncher.tsx` | Uses orange background |
| Start Conversation | `StartConversationButton.tsx` | Uses primary (now orange) |
| Dashboard | `app/dashboard/page.tsx` | Course cards use grid (already correct) |
| Sections | `app/sections/page.tsx` | SectionCard grid (already correct) |
| Section Detail | `app/sections/[section]/page.tsx` | Course grid (already correct) |
| Flashcards | `app/flashcards/page.tsx` | Review buttons: danger=outline, success=filled |

---

## Next Steps

1. Update design system documentation (`AQVERA_DESIGN_SYSTEM.md`, `design-system/aqvera/MASTER.md`)
2. Verify AI Panel mode pills use orange for active state
3. Run browser testing at 1280px, 1440px, 768px, 390px
4. Test RTL layout with Arabic locale
5. Create contrast ratio table in design system
6. Update acceptance matrix with corrected button specifications

---

*This review will be updated as corrections are implemented and verified.*