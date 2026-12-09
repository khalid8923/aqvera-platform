# AQVERA Product Maturity Audit

Status: IN_PROGRESS

This document provides a comprehensive inventory of AQVERA's current capabilities, identifying what is implemented, partially implemented, or missing.

## Audit Date
2026-12-09

## Current Branch
`release/15-user-launch`

## Repository State
- Git status: Clean (no uncommitted changes from previous Experience 2.0 work)
- Frontend: Next.js 16.4.6, React 19, TypeScript strict, Tailwind CSS 4
- Backend: FastAPI, SQLAlchemy, SQLite (dev)
- AI: Multi-provider architecture with agent actions

---

## Capability Inventory

### 1. Design System & UI Foundation

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Color tokens (CSS variables) | ✅ Implemented | `globals.css` lines 3-22 | Matches approved palette |
| Typography (Inter + Crimson Text) | ✅ Implemented | `globals.css` lines 24-25 | Loaded via next/font |
| Spacing scale (4px base) | ✅ Implemented | Tailwind config | Consistent |
| Border radius tokens | ✅ Implemented | `globals.css` lines 27-30 | sm/md/lg/xl |
| Button component | ⚠️ **Needs Fix** | `Button.tsx` | Primary uses ink bg, should be orange+ink |
| Badge component | ✅ Implemented | `Badge.tsx` | Multiple tones |
| Alert component | ✅ Implemented | `Alert.tsx` | Error/success/info |
| EmptyState component | ✅ Implemented | `EmptyState.tsx` | With action support |
| Skeleton loading | ✅ Implemented | `Skeleton.tsx` | Respects reduced motion |
| Dialog component | ✅ Implemented | `Dialog.tsx` | Accessible modal |
| Field/Form components | ✅ Implemented | `Field.tsx` | Consistent inputs |
| RTL support | ⚠️ Partial | `globals.css` lines 90-107 | Basic, needs verification |
| Reduced motion | ✅ Implemented | `globals.css` lines 75-88 | Disables animations |

### 2. Public Experience

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Landing page | ✅ Implemented | `app/page.tsx` | Hero, features, CTA |
| Login page | ✅ Implemented | `app/login/page.tsx` | Email/password, validation |
| Register page | ✅ Implemented | `app/register/page.tsx` | Name/email/password |
| Onboarding flow | ✅ Implemented | `app/onboarding/page.tsx` | 5-step progressive |

### 3. Authentication & User Management

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| JWT authentication | ✅ Implemented | `AuthContext.tsx` | Bearer tokens |
| Protected routes | ✅ Implemented | `AuthRequired.tsx` | Redirects to login |
| Session persistence | ✅ Implemented | localStorage + cookie | Survives refresh |
| Password hashing | ✅ Implemented | Backend auth service | bcrypt |
| User profile | ✅ Implemented | `app/settings/page.tsx` | Name, email, avatar |
| Language preference | ✅ Implemented | `app/settings/page.tsx` | EN/AR toggle |
| Appearance settings | ✅ Implemented | `app/settings/page.tsx` | Light/dark/system |

### 4. Navigation & Shell

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Desktop sidebar | ✅ Implemented | `Navigation.tsx` | Persistent, baby-blue bg |
| Mobile drawer | ✅ Implemented | `Navigation.tsx` | 85% width, focus trap |
| Top bar + breadcrumbs | ✅ Implemented | `Navigation.tsx` | Clickable breadcrumbs |
| User menu | ✅ Implemented | `Navigation.tsx` | Settings, sign out |
| Skip links | ✅ Implemented | `Shell.tsx` | Accessible |
| AI launcher | ✅ Implemented | `AiLauncher.tsx` | Orange, bottom-right |
| AI panel | ✅ Implemented | `AiPanel.tsx` | Slide-in/drawer |
| Command palette | ✅ Implemented | `AgentCommandPalette.tsx` | ⌘K shortcut |

### 5. Course Management

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Course library (user's courses) | ✅ Implemented | `app/courses/page.tsx` | Table view, filters |
| Course creation | ✅ Implemented | `CourseFormDialog.tsx` | Modal with validation |
| Course editing | ✅ Implemented | `CourseFormDialog.tsx` | Pre-filled form |
| Course archiving | ✅ Implemented | `app/courses/page.tsx` | PATCH /archive |
| Course deletion | ✅ Implemented | `app/courses/page.tsx` | DELETE with confirmation |
| Course publishing | ✅ Implemented | `app/courses/page.tsx` | Publish/unpublish |
| Public course catalog | ✅ Implemented | `app/catalog/page.tsx` | Browse published |
| Course detail/workspace | ⚠️ **Partial** | `app/courses/[id]/page.tsx` | Shell only, content placeholders |
| Modules/lessons structure | ❌ **Missing** | - | No lesson content models |
| Lesson content rendering | ❌ **Missing** | - | No lesson page |
| Learning progress | ⚠️ **Partial** | `app/progress/page.tsx` | Shell only |
| Course search & filters | ✅ Implemented | `app/courses/page.tsx` | Debounced, URL-persisted |

### 6. Academic Sections

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Sections explorer | ✅ Implemented | `app/sections/page.tsx` | Grid of domains |
| Section detail | ✅ Implemented | `app/sections/[section]/page.tsx` | Filtered courses |
| Domain color coding | ✅ Implemented | `lib/sections.ts` | 10 domains |

### 7. Learning Features (Core)

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Learning workspace | ❌ **Missing** | - | No lesson view, no progress |
| Lesson content | ❌ **Missing** | - | No lesson renderer |
| Video/audio player | ❌ **Missing** | - | No media support |
| Previous/Next navigation | ❌ **Missing** | - | No lesson sequence |
| Bookmarks | ❌ **Missing** | - | No bookmark system |
| Personal notes | ⚠️ **Partial** | `app/notes/page.tsx` | CRUD shell, no lesson association |
| Flashcards | ⚠️ **Partial** | `app/flashcards/page.tsx` | Deck shell, no SM-2/FSRS |
| Assessments | ⚠️ **Partial** | `app/assessments/page.tsx` | List shell, no engine |
| Progress analytics | ⚠️ **Partial** | `app/progress/page.tsx` | Shell only |
| Study resources | ⚠️ **Partial** | `app/resources/page.tsx` | Shell only |
| Learning overview | ⚠️ **Partial** | `app/learning/page.tsx` | Shell only |

### 8. AI Companion (Floating Agent)

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Floating launcher | ✅ Implemented | `AiLauncher.tsx` | Orange, accessible |
| Chat panel | ✅ Implemented | `AiPanel.tsx` | Persistent across routes |
| Conversation history | ✅ Implemented | `app/chat/[id]/page.tsx` | Server-persisted |
| Streaming responses | ✅ Implemented | `AiPanel.tsx` | Token-by-token |
| Explanation modes | ✅ Implemented | `AiPanel.tsx` | 7 modes with prefill |
| Lesson context awareness | ✅ Implemented | `AiPanel.tsx` | Banner with lesson title |
| Attachment upload | ✅ Implemented | `ConversationComposer.tsx` | File upload |
| Regenerate/edit messages | ✅ Implemented | `ChatMessage.tsx` | Truncates history |
| Agent Actions (Level 1) | ✅ Implemented | `agent-actions.ts` | Chat/explain |
| Agent Actions (Level 2 - Nav) | ✅ Implemented | `agent-executor.ts` | 11 navigation actions |
| Agent Actions (Level 3 - Create) | ⚠️ **Partial** | `agent.py` | Endpoints exist, logic pending |
| Command palette | ✅ Implemented | `AgentCommandPalette.tsx` | 8 commands |

### 9. Voice Interaction

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Audio recording | ✅ Implemented | `useVoiceRecording.ts` | MediaRecorder API |
| Speech-to-text (batch) | ✅ Implemented | `app/api/voice/transcribe` | Deepgram/Groq fallback |
| Text-to-speech (batch) | ✅ Implemented | `app/api/voice/synthesize` | ElevenLabs/Cartesia |
| Audio playback | ✅ Implemented | `VoiceInteraction.tsx` | Auto-play + controls |
| Provider status | ✅ Implemented | `app/api/voice/status` | Shows availability |
| Real-time conversational | ❌ **Missing** | - | WebRTC not implemented |
| Arabic STT/TTS | ⚠️ **Partial** | Providers support | Not fully tested |

### 10. Academic Tools

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Tool catalog (320 tools) | ✅ Implemented | `app/tools/page.tsx` | 10 domains, 3 levels |
| Tool execution | ✅ Implemented | `POST /tools/execute` | Deterministic computation |
| Tool results persistence | ✅ Implemented | `tool_results` table | Conversation-scoped |
| Docker sandbox | ⚠️ **Partial** | 3 tools | 3 unavailable (no daemon) |
| Chat integration | ✅ Implemented | `ToolBrowser` in chat | Unified surface |

### 11. Backend Infrastructure

| Capability | Status | Evidence | Notes |
|------------|--------|----------|-------|
| Multi-provider AI registry | ✅ Implemented | `ai/providers/` | 5 provider adapters |
| Credential management | ✅ Implemented | `ai/credentials/manager.py` | Env vars only |
| Rate limiting | ✅ Implemented | `ai/rate_limits.py` | Per-provider |
| Cost tracking | ✅ Implemented | `ai/cost_control.py` | Per-request |
| Circuit breaker | ✅ Implemented | `ai/resilience/__init__.py` | Failure detection |
| Prompt injection guard | ✅ Implemented | `ai/security.py` | Sanitization |
| Database migrations (Alembic) | ✅ Implemented | `alembic/` | Additive only |
| File storage | ⚠️ **Partial** | Local filesystem | No S3/MinIO yet |

---

## Critical Issues Identified

### 1. Button Contrast & Brand Colors (HIGH PRIORITY)
- **Current**: Primary button uses `bg-ink text-white` (dark blue background)
- **Required**: Primary CTA should be `bg-orange text-ink` (orange background, dark text)
- **WCAG Check**: Orange (#F4A261) + Ink (#17324D) = ~5.2:1 ✅ PASS
- **Danger button**: `bg-orange-deep text-white` = ~2.8:1 ❌ FAIL
- **Secondary button**: Current implementation OK

### 2. Course Library Layout (HIGH PRIORITY)
- **Current**: Vertical list (`flex flex-col sm:flex-row`)
- **Required**: Horizontal course rows/cards on desktop
- **RTL**: Must support Arabic right-to-left reading

### 3. Core Learning Experience (HIGH PRIORITY)
- **No lesson content system**: No modules, lessons, content rendering
- **No learning workspace**: No lesson view, progress tracking
- **No assessment engine**: No quiz creation, grading, review
- **No spaced repetition**: Flashcards lack SM-2/FSRS algorithm
- **No study planning**: Goals, calendar, recommendations missing

### 4. AI Tutor Context (MEDIUM PRIORITY)
- **Retrieval quality**: Not audited for grounded explanations
- **Source citations**: Not implemented
- **Selected text explanation**: Not implemented

### 5. Voice Real-time (MEDIUM PRIORITY)
- **WebRTC/WebSocket**: Not implemented
- **Streaming STT/TTS**: Not implemented
- **Interruption handling**: Not implemented

### 6. Documentation Inconsistencies (MEDIUM PRIORITY)
- Acceptance Matrix: 135 criteria claimed, but rows total 131
- Agent Actions: 19 declared, 15 documented
- Command Palette: 8 commands vs 7 in older table
- Button colors: Design system says primary=ink, owner wants orange

---

## Next Steps (Wave 1 - Immediate UX Defects)

1. **Fix Button component**: Primary = Orange + Ink, Danger = Orange-deep + Ink (not white)
2. **Fix Course Library**: Horizontal layout for desktop
3. **Verify all button variants** across product
4. **Update design system docs** to match owner requirements
5. **Test contrast ratios** for all critical combinations

---

*This audit will be updated as implementation progresses.*