# AQVERA — Demo Scenario: "Maya Learns Calculus"

**Student:** Maya (demo-student@aqvera.local) — a synthetic demo persona. No real
user data is used.
**Course:** Math 101 — Calculus I: Differential Calculus (MATH101).
**Total demo time:** 8–10 minutes.
**Goal:** A judge experiences one complete learning cycle:
assess → learn → grounded AI help → practice → assess → diagnose → adapt →
track mastery → recommend next step.

Every step below lists **what to do**, **what to expect**, and **the evidence
to show**.

---

## 0. Setup (before the demo)

Run `backend/scripts/seed_math_101.py` against the isolated demo database,
then start the backend and frontend per `docs/demo/COMPETITION_DEMO_GUIDE.md`.
Open http://localhost:3000.

The demo DB contains a published Math 101 course with 9 lessons across 2
modules and 3 topic-linked assessments. Maya is pre-seeded but has no
assessment evidence yet (mastery = 0 everywhere).

---

## 1. Sign in and discover the course (≈1 minute)

**What to do:**
1. On the landing page, choose **Sign in**.
2. Enter `demo-student@aqvera.local` / `DemoStudent123!`.
3. On the dashboard / course library, locate **Math 101 — Calculus I** and open
   it.

**What to expect:**
- Course card shows title, code MATH101, domain "mathematics", estimated
  hours, prerequisites ("Algebra and trigonometry"), and learning outcomes.
- The course is published and viewable.

**Evidence to show:** The course detail page lists modules (Limits and
Continuity; Derivatives) and topics with lesson titles and estimated minutes.

---

## 2. Learn from course materials (≈2 minutes)

**What to do:**
1. Open **Module 2: Derivatives → Topic 2.2: The Power Rule → Lesson
   "2.2.1 The Power Rule"**.
2. Read the lesson: definition of the power rule, worked examples
   (d/dx[x⁵], d/dx[7x³]), and the step-by-step example
   `f(x) = 4x³ − 2x² + 5x − 9 → f'(x) = 12x² − 4x + 5`.
3. Mark the lesson complete.

**What to expect:**
- Lesson renders with headings, worked examples, and exercises.
- A "Completed" badge appears; progress is saved so Maya can resume later.

**Evidence to show:** Lesson content with a verified worked example; the
completion badge and progress rollup on the course page.

---

## 3. Grounded AI tutor assistance (≈2 minutes)

**What to do:**
1. In the lesson, click **Ask AI tutor** (floating companion opens).
2. Ask: *"How do I apply the power rule to 4x³ − 2x² + 5x − 9?"*
3. Observe the answer and the **Evidence** section (citations with
   [citation_id], document title, section, page).

**What to expect:**
- If a live AI provider is configured: a source-grounded answer with
  traceable citations and an evidence-type badge.
- If no provider is configured (default): an honest message — *"No live AI
  provider is configured. Your message is saved, but an answer cannot be
  generated yet."* AQVERA does **not** present a template as AI.

**Evidence to show:** Either cited sources with the evidence badge, or the
honest unavailable-state message. Both demonstrate academic integrity.

---

## 4. Practice and timed assessment (≈2 minutes)

**What to do:**
1. From the lesson or course page, open **Quiz: The Power Rule** (5 questions,
   15-minute limit).
2. Answer the multiple-choice and short-answer questions (e.g. "d/dx[x⁵]",
   "Differentiate 4x³ − 2x² + 5x − 9").
3. Submit and view results.

**What to expect:**
- Deterministic grading: each question marked correct/incorrect with points
  earned.
- Correct answers and explanations are shown for review.

**Evidence to show:** The graded attempt with per-question correctness and
the score.

---

## 5. Misconception diagnosis (≈1 minute)

**What to do:**
1. Open the **Progress** page.
2. Look at the "Topics by mastery" section for the Power Rule topic.

**What to expect:**
- Mastery estimate and confidence derived from the actual assessment answers
  Maya just submitted (evidence count increases).
- If Maya answered ≥2 questions incorrectly on a topic, an **open
  misconception** is recorded with a confidence level and a suggested
  remediation ("Review the foundational concepts… with worked examples").

**Evidence to show:** Mastery percentage, confidence, evidence count, and any
open misconception with its recommended remediation.

---

## 6. Adapted explanation (≈1 minute)

**What to do:**
1. From the progress page or AI tutor, start an **adaptive teaching session**
   for Math 101.
2. Work through the comprehension-check question.
3. Submit an incorrect answer to trigger a diagnosis.

**What to expect:**
- The session diagnoses the issue type (e.g. incorrect formula, calculation
  mistake, missing prerequisite).
- An **adapted explanation** is returned, targeted to the diagnosed
  difficulty — not a repeat of the original explanation.
- Sources are cited where available.

**Evidence to show:** The diagnosis card (correct / partially correct /
incorrect), the adapted explanation text, and cited sources.

---

## 7. Track mastery and recommend next step (≈1 minute)

**What to do:**
1. Return to the **Progress** page.
2. Review **Overall mastery** (average across assessed topics) and the
   **Recommended next steps** section.

**What to expect:**
- Each recommendation shows: topic, priority (high/medium), reason grounded
  in actual mastery evidence, and a suggested action (e.g. "Review the topic
  with worked examples, then attempt similar exercises").
- Clicking a recommendation opens the relevant course content.

**Evidence to show:** The "Recommended next steps" list with evidence-based
reasons and links back to course lessons.

---

## 8. Resume later (≈30 seconds)

**What to do:**
1. Sign out and sign back in as the demo student.
2. Open the Progress page / course library.

**What to expect:**
- Maya's enrollment, lesson completion, mastery, and misconceptions persist.
- The "Continue learning" surface offers to resume at the last accessed
  lesson.

**Evidence to show:** Persistence of progress across sessions.

---

## Honest limitations to disclose during the demo

| Claim | Reality |
|-------|---------|
| "Live AI tutor" | No provider key is configured; answers are unavailable by default and the platform says so. |
| "Citations" | Citation rendering exists; live cited answers require a configured provider + ingested verified sources. |
| "Mastery from AI" | Mastery comes from **deterministic assessment evidence only**. The AI never assigns mastery. |
| "Zero-cost AI" | `estimated_cost_usd=0.0`; no paid fallbacks, no silent credit consumption. |

---

## Slide mapping (8–10 minutes, ≤15 slides)

| Minute | Slide(s) | Demo action |
|--------|----------|-------------|
| 0:00–1:00 | 1–3 | Title, platform identity, Math 101 vertical slice diagram |
| 1:00–2:00 | 4 | Sign in, course discovery |
| 2:00–3:30 | 5 | Read a lesson, mark complete |
| 3:30–5:00 | 6 | AI tutor question + citations (or honest unavailable state) |
| 5:00–6:30 | 7 | Timed quiz + deterministic grading + review |
| 6:30–7:30 | 8 | Progress page: mastery, misconception diagnosis |
| 7:30–8:30 | 9 | Adapted explanation + recommended next step |
| 8:30–9:30 | 10–11 | Design system, RTL, accessibility, academic integrity |
| 9:30–10:00 | 12–15 | Security, verification matrix, roadmap, Q&A |
