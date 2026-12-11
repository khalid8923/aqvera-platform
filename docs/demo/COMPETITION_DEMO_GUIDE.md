# AQVERA — Competition Demo Guide

**Purpose:** Reproducible, safe demonstration environment for the AQVERA adaptive
learning platform. Suitable for a university technology competition demo (8–10
minute presentation, ≤15 slides).

**What this guide covers:**
1. Prerequisites
2. Seed/reset the isolated demo database (Math 101 vertical slice)
3. Start backend + frontend
4. Run the demo scenario (student journey)
5. AI provider availability & honest limitations

---

## 1. Prerequisites

- Python 3.11+ with the backend virtualenv at `backend/.venv`
- Node.js 18+ with frontend dependencies installed at `frontend/node_modules`
- No live AI provider key is required. The demo works with deterministic
  assessment grading and an honestly-disclosed unavailable AI provider.

**Important security rule:** The demo database is isolated
(`backend/demo/demo.db`). It never touches the development database
(`backend/aqvera.db`) or any real user data. Do not point the demo at a
database containing real users or personal information.

---

## 2. Seed / reset the isolated demo database

The seed script creates platform-authored demonstration content only
(Math 101 — Calculus I). It is idempotent: safe to re-run as a reset.

Open a terminal in `D:\AQVERA\backend`:

```powershell
# Activate the backend virtualenv (adjust path to your environment)
.venv\Scripts\Activate.ps1

# Seed the isolated demo database
$env:DATABASE_URL="sqlite:///D:/AQVERA/backend/demo/demo.db"
python scripts/seed_math_101.py
```

Expected output:

```
Math 101 demo content seeded successfully.
  user_id=1 email=demo-student@aqvera.local
  course_id=1 code=MATH101 published=True
```

**Demo credentials (synthetic, no real user data):**
- Email: `demo-student@aqvera.local`
- Password: `DemoStudent123!`

The seed creates:
- 1 course: Math 101 — Calculus I (MATH101, published)
- 2 modules: Limits and Continuity; Derivatives
- 5 topics (limits, continuity, derivative definition, power rule, product/quotient rules)
- 9 lessons with explanations, worked examples, and exercises
- 3 assessments (15 deterministic questions total) linked to topics for mastery tracking

**Reset:** Delete `backend/demo/demo.db` and re-run the seed script, or simply
re-run the seed script (it updates existing records in place).

---

## 3. Start the application

### Backend (terminal 1)

```powershell
.venv\Scripts\Activate.ps1
$env:DATABASE_URL="sqlite:///D:/AQVERA/backend/demo/demo.db"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend (terminal 2)

```powershell
cd D:\AQVERA\frontend
npm run dev
```

Open http://localhost:3000.

---

## 4. Demo scenario (student journey)

See `docs/demo/DEMO_SCENARIO.md` for the complete 8–10 minute walkthrough
with exactly what to click, what to expect, and the evidence-based outcomes
to show a judge.

High-level flow:

1. **Register / sign in** as the demo student.
2. **Course discovery:** Open Math 101 from the course library.
3. **Lesson → AI tutor:** Read a lesson (e.g. "The Power Rule"), open the AI
   study companion, ask a grounded question. Evidence citations are shown
   when a provider is configured; otherwise the unavailable state is shown
   honestly.
4. **Practice & assessment:** Take a quiz (e.g. "Quiz: The Power Rule").
   Deterministic grading records correct/incorrect per question.
5. **Diagnosis → mastery:** Assessment results update topic mastery using
   actual answer evidence only (no fabricated scores). Misconceptions are
   detected from repeated incorrect answers.
6. **Adapt → recommend:** The progress page shows mastery bars and
   "Recommended next steps" targeting topics below mastery, each linking to
   the relevant course content.
7. **Resume:** Progress and mastery persist; the student can resume later.

---

## 5. AI provider availability — honest limitations

| Item | Status | Notes |
|------|--------|-------|
| Live AI provider | **Not configured** | No provider key in the repository. |
| AI tutor answers | **Unavailable** | `/ai/tutor/ask` returns HTTP 503 with an honest message when no provider is configured. Messages are saved but no answer is generated. |
| MockProvider | **Tests only** | Used in automated tests; never presented to a demo user as live AI. |
| Zero-cost policy | **Enforced** | `estimated_cost_usd=0.0`; no paid fallbacks, no silent credit consumption. |
| Deterministic grading | **Available** | MCQ/short-answer assessments are graded deterministically and drive mastery. |
| Citations & grounding | **Implemented** | Source-grounded Q&A with citations exists in code; requires a configured provider + ingested verified sources to produce live answers. |

**Demo talking point:** "AQVERA never pretends a template or deterministic response is advanced AI reasoning. When no provider is configured, the platform says so explicitly and still delivers a complete, evidence-based learning journey through deterministic assessment, mastery tracking, and recommendations."

---

## 6. Slide outline (≤15 slides, 8–10 minutes)

1. Title / problem statement
2. AQVERA platform overview (identity, not a generic chatbot)
3. The Math 101 vertical slice (course → lesson → tutor → practice → assessment → diagnosis → adapt → progress)
4. Live demo: sign in & course discovery
5. Live demo: reading a lesson + AI tutor (grounded, cited)
6. Live demo: timed assessment + deterministic grading
7. Live demo: misconception diagnosis from actual evidence
8. Live demo: adapted explanation + mastery update
9. Live demo: recommended next step + resume
10. Design system (60% white / 30% baby blue / 10% orange, RTL + LTR, accessible)
11. Academic integrity (no fake citations, zero-cost AI, honest unavailable state)
12. Security (no real user data in repo, isolated demo DB)
13. What's implemented vs. planned (verification matrix)
14. Roadmap & next steps
15. Q&A / thank you

---

## 7. Files changed for this sprint

- `backend/scripts/seed_math_101.py` — new: isolated demo database seeder (Math 101)
- `frontend/src/app/progress/page.tsx` — wired recommendations ("Recommended next steps") into the progress page
- `DECISION_LOG.md` — recorded bug fixes + security verification
- `docs/demo/COMPETITION_DEMO_GUIDE.md` — new: this file
- `docs/demo/DEMO_SCENARIO.md` — new: student scenario walkthrough
- `docs/product/COMPETITION_READINESS.md` — new: readiness assessment
