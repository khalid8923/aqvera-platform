# AQVERA User Flows

Status: DECIDED

This document details the complete user flows for AQVERA Experience 2.0.

## Flow 1: First Visit → Registration → Onboarding → Dashboard

### Entry Points
- Direct: `/`
- Referral: shared course link
- Search: "AQVERA academic learning"

### Steps

```
1. Landing Page (/)
   ├─ Hero: "Learn Smarter. Understand Deeper."
   ├─ Primary CTA: "Start your first course" → /register
   ├─ Secondary CTA: "Sign in" → /login
   ├─ Features grid (6 items)
   ├─ How it works (3 steps)
   ├─ Methodology section
   ├─ Available today checklist
   └─ Final CTA: "Create your account"

2. Registration (/register)
   ├─ Centered card (max-w-md)
   ├─ Fields: Full name, Email, Password, Confirm password
   ├─ Validation: inline, on blur + submit
   ├─ Submit → loading spinner → success → redirect /onboarding
   ├─ Error: inline + banner (network, validation, conflict)
   └─ Link: "Already have an account? Sign in" → /login

3. Onboarding (/onboarding) — Progressive, Skippable
   Step 1: Language preference (Arabic/English) → sets dir + locale
   Step 2: Learning interests (multi-select from 10 domains) → personalizes catalog
   Step 3: Current level per domain (beginner/intermediate/advanced) → difficulty filter
   Step 4: Study goals (free text + duration) → future study plan
   Step 5: Available time/week (slider) → future calendar
   ├─ Each step: "Skip" button (top-right)
   ├─ Progress indicator (5 dots)
   ├─ Final: "Complete setup" → /dashboard
   └─ Data stored in user preferences

4. Dashboard (/dashboard) — First Visit Empty State
   ├─ Welcome: "Welcome, [Name]!"
   ├─ Empty state: "No courses yet" + "Browse course library" CTA
   ├─ Quick actions: Create course, Browse catalog, Explore sections
   ├─ Learning goals: empty → "Set your first goal"
   └─ AI companion: launcher visible, panel closed
```

### Edge Cases
- User closes browser during onboarding → resume at last step
- Email already exists → inline error on email field
- Network failure → retry with preserved form data
- OAuth not implemented → email/password only

---

## Flow 2: Returning User → Sign In → Continue Learning

### Steps

```
1. Sign In (/login)
   ├─ Centered card
   ├─ Fields: Email, Password
   ├─ "Remember me" checkbox (extends session)
   ├─ Submit → loading → redirect /dashboard
   ├─ Error: "Invalid credentials" (generic, no enumeration)
   ├─ Link: "Create account" → /register
   └─ Forgot password: not yet implemented

2. Dashboard (/dashboard) — Populated
   ├─ Welcome back message
   ├─ Continue Learning card:
   │   ├─ Course title + thumbnail
   │   ├─ Last lesson: "Module 2, Lesson 3"
   │   ├─ Progress: "45% complete"
   │   └─ Primary CTA: "Continue" → /courses/[id]/lessons/[lessonId]
   ├─ Recommended Courses (based on interests + history)
   ├─ Explore Categories (academic sections grid)
   ├─ Weekly Learning Goals (if set)
   ├─ Recent Activity (last 5 actions)
   └─ Quick Actions row
```

### State Persistence
- Last lesson position: stored per user per lesson
- Course progress: calculated from completed lessons
- Dashboard layout: same for all users (no customization yet)

---

## Flow 3: Course Discovery → Selection → Learning Workspace

### Steps

```
1. Course Catalog (/catalog or /courses)
   ├─ Search bar: debounced, searches title + description + domain
   ├─ Filters (sidebar on desktop, drawer on mobile):
   │   ├─ Academic Section (10 domains)
   │   ├─ Difficulty (Beginner/Intermediate/Advanced)
   │   ├─ Language (en/ar)
   │   └─ Duration (if available)
   ├─ Sort: Relevance, Newest, Title A-Z, Progress
   ├─ Results: Table (desktop) / Cards (mobile)
   │   ├─ Title, Domain, Difficulty, Duration, Status
   │   ├─ Actions: Open (primary), Edit/Archive/Delete (owner)
   │   └─ Empty state: "No courses match" + clear filters
   └─ Create Course button (top-right, primary)

2. Course Detail / Workspace (/courses/[id])
   ├─ Breadcrumb: Home / Courses / [Course Title]
   ├─ Header: Title, Description, Metadata grid (4 cols)
   │   Domain, Difficulty, Duration, Language, Lessons count
   ├─ Tabs: Materials | Learning Activities | Progress
   │   (All show "Coming in Phase 2" honest placeholders)
   ├─ Primary Action: "Start Learning" or "Continue Learning"
   │   → /courses/[id]/lessons/[first-lesson-id]
   └─ Owner actions: Edit, Archive, Delete (dropdown)

3. Lesson View (/courses/[id]/lessons/[lessonId])
   ├─ Breadcrumb: Home / Courses / [Course] / [Lesson]
   ├─ Sidebar: Module/lesson navigation (collapsible on mobile)
   │   ├─ Module accordions
   │   ├─ Lesson items with status icons (locked/available/complete)
   │   └─ Current lesson highlighted
   ├─ Main content: Lesson content (markdown/video/embed)
   ├─ Top bar: Previous / Next lesson navigation
   ├─ Actions: Bookmark, Notes, AI Companion, Assessment
   └─ Bottom: "Mark complete" → updates progress
```

### Search & Filter Behavior
- Search debounce: 300ms
- Filters persist in URL (shareable)
- Clear filters button when any active
- Results count shown: "12 courses found"

---

## Flow 4: AI Companion Interaction

### States
| State | Trigger | Behavior |
|-------|---------|----------|
| Closed | Default | Floating launcher (bottom-right, orange, spark icon) |
| Open (Welcome) | Click launcher | Panel slides in, shows suggested prompts |
| Open (Contextual) | Open in course | Shows "About this lesson" banner + modes |
| Chatting | Send message | Streaming response, sources shown |
| Action Executing | AI calls action | Spinner + "Executing…" → completes → navigates |

### Interaction Patterns

```
1. Ask Question
   User: "Explain Newton's second law"
   AI: Streams explanation with sources from course materials
   User: "Give me an example" → follow-up in same context

2. Navigation Command
   User: "Open my Physics course"
   AI: Executes open_course action → panel closes → navigates
   Result: "Opened Physics 101" toast

3. Workflow Command
   User: "Create flashcards for this lesson"
   AI: Shows confirmation → on confirm → executes create_flashcards
   Result: "Created 12 flashcards" + link to /flashcards

4. Explanation Mode Selection
   User clicks: "Step by step" → sets mode → pre-fills input
   User sends → AI uses mode-specific prompt
```

### Context Awareness
- Current route, course, lesson, selected text
- User progress, preferences, conversation history
- Only relevant context sent to model (privacy)

---

## Flow 5: Voice Interaction (Batch Mode)

### Steps

```
1. Activate Voice
   Click microphone button in AI panel
   → VoiceInteraction component expands

2. Record
   "Start Recording" → MediaRecorder starts (audio/webm)
   Visual: pulsing mic icon, timer
   "Stop Recording" → blob created

3. Transcribe
   "Transcribe" button → POST /api/voice/transcribe
   Provider: Deepgram (preferred) → Groq → ElevenLabs
   Result: text appears in transcript box
   "Use in chat" → fills composer, sets mode to "explain"

4. Synthesize (Optional)
   After AI response: "Speak" button
   POST /api/voice/synthesize with AI response text
   Provider: ElevenLabs (preferred) → Cartesia
   Audio plays automatically, play/pause controls

5. Provider Status
   Shows: STT Available/Unavailable, TTS Available/Unavailable
   "Batch mode only" badge when real-time not available
```

### Permissions & Privacy
- Microphone permission requested on first record
- Clear recording indicator (browser + UI)
- Audio not stored server-side after transcription
- "Text-only" alternative always available

---

## Flow 6: Learning Productivity (Notes, Flashcards, Assessments)

### Notes
```
1. Open /notes → list view (table: Course, Lesson, Updated, Actions)
2. Create note: "New note" → modal with course/lesson selector + editor
3. Editor: markdown, autosave (debounced 1s), word count
4. Link to lesson: auto-populated when opened from lesson
5. Search: full-text across all notes
```

### Flashcards
```
1. Open /flashcards → due cards count + "Review now" CTA
2. Review session: spaced repetition (SM-2 algorithm)
   - Front → "Show answer" → Rate: Again/Hard/Good/Easy
   - Next due calculated, progress saved
3. Create deck: from lesson (AI) or manual
   - AI: "Create 10 flashcards from this lesson"
4. Stats: cards reviewed, streak, retention rate
```

### Assessments
```
1. Open /assessments → list: Practice quizzes, Mock exams
2. Start attempt: timer, question navigation, flag for review
3. Submit → grading → results: score, per-question breakdown
4. Review: correct answers + explanations
5. History: all attempts with scores, trends
```

---

## Flow 7: Settings & Account Management

### Tabs
| Tab | Contents |
|-----|----------|
| Profile | Name, email, avatar, timezone, language |
| Appearance | Light/Dark/System, Density (comfortable/cozy) |
| Notifications | Email push, in-app, frequency, quiet hours |
| Privacy | Data sharing, analytics, AI training opt-out |
| Data | Export (JSON), Delete account (confirmation) |
| Danger Zone | Delete account (type "DELETE" + password) |

### Language & RTL
- Language selector: English / Arabic
- On change: reloads with new locale + `dir` attribute
- All layouts mirror correctly (sidebar, breadcrumbs, icons)

---

## Flow 8: Command Palette (⌘K)

### Activation
- Global shortcut: `Ctrl/Cmd + K` (any page)
- Also: AI panel "Commands" button

### Commands
| Command | Action | Context |
|---------|--------|---------|
| Open Physics Course | `open_course` | Any |
| Continue Learning | `resume_learning` | Any |
| Search Courses | `search_courses` | Any |
| View Progress | `get_learning_progress` | Any |
| Open Notes | `open_user_notes` | Any |
| Open Settings | `open_settings` | Any |
| Browse Catalog | `open_course_library` | Any |

### Behavior
- Fuzzy search on label + description
- Keyboard: ↑↓ navigate, Enter execute, Esc close
- Recent commands prioritized
- Closes after execution (navigation) or stays (info)

---

## Flow 9: Error Recovery

### Network Errors
```
1. Request fails → show inline error + "Retry" button
2. Retry: exponential backoff (max 3)
3. After max retries → "Unable to connect. Check your connection."
4. Offline detection → banner "You're offline. Changes will sync when reconnected."
```

### AI Provider Unavailable
```
1. AI status check fails → banner "AI unavailable"
2. Chat input disabled, message: "Configure a provider to enable AI responses"
3. Settings → AI Providers: shows configured/available
4. User adds API key → re-check → re-enable
```

### Validation Errors
```
1. Form submit → client-side validation first
2. Server validation → field-level errors + summary
3. Focus first error field
4. Preserve user input
```

---

## Flow 10: Mobile-Specific Adaptations

### Navigation
- Hamburger → full-screen drawer (85% width)
- Bottom tab bar not used (drawer preferred for depth)
- AI launcher: bottom-center, smaller (h-10)

### Tables → Cards
- Course library: card grid (1-col)
- Notes/Flashcards/Assessments: card list

### Dialogs → Full-screen
- Create/edit modals: full-screen on mobile
- AI panel: full-height drawer from right

### Touch Targets
- All interactive: ≥44×44px
- Swipe gestures: drawer close, card actions

---

*These flows represent the implemented user experience as of Experience 2.0.*