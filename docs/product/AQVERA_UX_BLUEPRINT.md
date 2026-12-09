# AQVERA UX Blueprint

Status: DECIDED

This document captures the complete UX blueprint for AQVERA Experience 2.0.

## Product Vision

**AQVERA — Discover knowledge, understand deeply, and learn intelligently.**

An AI-powered adaptive academic learning platform that owns the learning experience. AI models provide capabilities; the platform owns the structure, methodology, and academic record.

## Information Architecture

### Public Pages
| Route | Purpose | Auth Required |
|-------|---------|---------------|
| `/` | Landing page - value prop, features, CTA | No |
| `/login` | Sign in | No |
| `/register` | Create account | No |
| `/onboarding` | First-time user setup | Yes |

### Authenticated Pages
| Route | Purpose | Navigation Group |
|-------|---------|------------------|
| `/dashboard` | Personal learning home | Workspace |
| `/courses` | Course library (user's courses) | Workspace |
| `/catalog` | Public course catalog | Workspace |
| `/sections` | Academic sections explorer | Workspace |
| `/sections/[id]` | Section detail with courses | Workspace |
| `/courses/[id]` | Course workspace | Workspace |
| `/learning` | Study overview | Study |
| `/notes` | Private study notes | Study |
| `/flashcards` | Spaced repetition cards | Study |
| `/assessments` | Quizzes and mock exams | Study |
| `/progress` | Mastery analytics | Study |
| `/tools` | Academic tools catalog | Study |
| `/resources` | Study resources | Library |
| `/chat/[id]` | AI conversation | (via AI panel) |
| `/settings` | Account preferences | (footer) |

## User Personas

### Primary: University Student
- **Goals**: Pass courses, understand material, study efficiently
- **Pain points**: Disorganized materials, unclear progress, passive content
- **Needs**: Structured courses, active recall, evidence-based progress

### Secondary: Self-directed Learner
- **Goals**: Learn new subjects at own pace
- **Pain points**: No curriculum, no feedback, no progress tracking
- **Needs**: Curated paths, AI guidance, milestones

## Core User Journeys

### 1. First Visit → Active Learner
1. Land on `/` → understand value prop
2. Click "Create account" → `/register`
3. Complete progressive onboarding (skippable)
4. Reach `/dashboard` with personalized empty state
5. Browse `/catalog` or `/sections` → find course
6. Open course → `/courses/[id]` → view syllabus
7. Start first lesson → begin learning

### 2. Returning Learner → Continue Learning
1. Sign in → `/login` → redirect to `/dashboard`
2. See "Continue Learning" card with last course/lesson
3. Click → resume at exact position
4. Use AI companion for questions
5. Create notes/flashcards
6. Take practice quiz
7. Progress updates automatically

### 3. AI-Assisted Navigation
1. Open AI companion (floating launcher)
2. Ask: "Open my Physics course" or "Continue where I left off"
3. AI executes typed action → navigates
4. Conversation continues in context

### 4. Voice Interaction (Batch Mode)
1. Click microphone in AI panel
2. Record question → transcribe (Deepgram/Groq)
3. Text appears in composer → send
4. AI response → click "Speak" → synthesize (ElevenLabs)
5. Audio plays back

## Feature Inventory

### Implemented & Verified
- [x] Landing page with new design system
- [x] Authentication (login/register/onboarding)
- [x] Dashboard with continue learning + course grid
- [x] Course library (table view + card view)
- [x] Course workspace (syllabus + metadata)
- [x] Academic sections explorer
- [x] Notes, flashcards, assessments, progress, resources, tools, settings (shells)
- [x] Floating AI companion (launcher + panel)
- [x] AI chat with explanation modes
- [x] AI agent actions (navigation + creation)
- [x] Command palette (⌘K)
- [x] Voice interaction (batch STT/TTS)
- [x] Design system (colors, typography, spacing, components)
- [x] RTL/LTR support
- [x] Responsive layouts (mobile/tablet/desktop)

### Planned (Not Yet Implemented)
- [ ] Real-time WebRTC voice (streaming)
- [ ] Adaptive study recommendations
- [ ] Semantic retrieval across materials
- [ ] Learning calendar with scheduling
- [ ] Study plan generation with milestones
- [ ] Gamification (milestones, achievements)
- [ ] Notification center
- [ ] Offline support
- [ ] Advanced analytics (retention curves, weak areas)

### Honest Placeholders (Phase 2)
- Course materials section
- Learning activities section  
- Progress section in course workspace
- Flashcard due cards logic
- Assessment attempt flow
- Progress mastery estimates

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| Three-color identity (White 60%, Baby Blue 30%, Orange 10%) | Owner directive; clean, academic, trustworthy |
| Primary buttons: Ink bg + White text | WCAG AA contrast (12.6:1); owner complained about blue buttons |
| Baby Blue for navigation/sidebar | 30% distribution; calm, academic feel |
| Orange for CTAs + destructive | 10% accent; high visibility for important actions |
| Inter + Crimson Text | Professional sans + editorial serif for headings |
| No emojis as icons | Consistent SVG icon system |
| Honest empty/loading states | No fake data; build trust |
| AI actions: typed, authorized | Security; no arbitrary LLM execution |
| Voice: batch mode only | Real-time WebRTC not yet implemented |

## Accessibility (WCAG 2.2 AA)

- [x] Color contrast ≥4.5:1 for text
- [x] Focus rings on all interactive elements
- [x] Semantic HTML (landmarks, headings, lists)
- [x] ARIA labels on icon-only buttons
- [x] Skip links on all pages
- [x] Keyboard navigation (Tab order = visual order)
- [x] Reduced motion support
- [x] RTL support with logical properties
- [x] Form labels + error associations
- [x] Dialog focus trapping

## Responsive Breakpoints

| Breakpoint | Width | Sidebar | Grid | Dialogs |
|------------|-------|---------|------|---------|
| Mobile | 360-390px | Drawer (85%) | 1-col | Full-screen |
| Tablet | 768px (`md:`) | Collapsible | 2-col | Centered |
| Laptop | 1024px (`lg:`) | Persistent | 3-col | Centered |
| Desktop | 1280px (`xl:`) | Persistent | 3-col capped | Centered |

## Technical Architecture

### Frontend
- Next.js 16.4.6 (App Router)
- React 19.3.0
- TypeScript strict mode
- Tailwind CSS 4.3.3 (design tokens via CSS variables)
- Playwright for E2E

### Backend
- FastAPI (Python)
- SQLAlchemy + SQLite (dev) / PostgreSQL (prod)
- Multi-provider AI orchestration
- Credential manager (env vars only)

### AI Subsystem
- Provider registry: OpenAI-compatible, Anthropic, Gemini, Cloudflare
- Tutor: source-grounded explanations
- Voice: Deepgram (STT), ElevenLabs (TTS) - batch mode
- Agent actions: typed, server-authorized

---

*This blueprint reflects implemented functionality as of Experience 2.0.*