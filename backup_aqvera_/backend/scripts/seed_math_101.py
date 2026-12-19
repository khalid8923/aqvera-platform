#!/usr/bin/env python3
"""Seed a Math 101 (Calculus I) academic vertical slice into an isolated demo database.

This script creates platform-authored demonstration content only. It never
touches the development database, real users, or uploaded materials. All
academic content is authored by AQVERA as demonstration material and is
clearly identified as such — no external citations are claimed as verified.

Usage (from the backend directory):

    DATABASE_URL="sqlite:///./demo/demo.db" .venv/Scripts/python.exe scripts/seed_math_101.py

The script is idempotent: re-running it updates existing records rather than
duplicating them, so it is safe to use as a reset procedure.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

# Default to an isolated demo database so the development database is never
# modified by this script. Override with DATABASE_URL if desired.
DEMO_DIR = BACKEND_DIR / "demo"
DEMO_DIR.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{DEMO_DIR / 'demo.db'}")

from sqlalchemy.orm import Session

from app.db.session import SessionLocal, engine
from app.models import base as models_base
from app.models.course import User, Course, Module, Lesson
from app.models.study import Topic
from app.models.content import LearningObjective
from app.models.study import Assessment, AssessmentQuestion
from app.services import course as course_service
from app.services import study as study_service
from app.services import content as content_service
from app.schemas.content import (
    LearningObjectiveCreate,
)
from app.schemas.course import (
    CourseCreate, ModuleCreate, LessonCreate,
)
from app.schemas.study import (
    TopicCreate, AssessmentCreate, AssessmentQuestionCreate,
)

DEMO_USER_EMAIL = "demo-student@aqvera.local"
DEMO_USER_PASSWORD = "DemoStudent123!"
DEMO_USER_NAME = "Demo Student"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_demo_user(db: Session) -> User:
    user = db.query(User).filter(User.email == DEMO_USER_EMAIL).first()
    if user is None:
        user = User(
            email=DEMO_USER_EMAIL,
            password_hash="$2b$12$demo.placeholder.hash.do.not.use.for.real.auth",
            full_name=DEMO_USER_NAME,
            is_active=True,
            email_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def _ensure_course(db: Session, owner_id: int) -> Course:
    course = (
        db.query(Course)
        .filter(Course.owner_id == owner_id, Course.course_code == "MATH101")
        .first()
    )
    if course is None:
        course_in = CourseCreate(
            title="Math 101 — Calculus I: Differential Calculus",
            course_code="MATH101",
            subject_domain="mathematics",
            difficulty_level="beginner",
            estimated_hours=15.0,
            prerequisites="Algebra and trigonometry",
            learning_outcomes=(
                "Compute limits and derivatives of algebraic functions. "
                "Apply the power, product, and quotient rules. "
                "Interpret the derivative as an instantaneous rate of change. "
                "Solve applied problems involving tangent lines and motion."
            ),
            teaching_format="self_paced",
            resources=(
                "Platform-authored demonstration content. "
                "No external textbook is required to complete this course."
            ),
            is_published=True,
        )
        course = course_service.create_course(db, course_in, owner_id)
    else:
        # Refresh metadata in place so re-seeding keeps content current.
        update_data = {
            "title": "Math 101 — Calculus I: Differential Calculus",
            "course_code": "MATH101",
            "subject_domain": "mathematics",
            "difficulty_level": "beginner",
            "estimated_hours": 15.0,
            "prerequisites": "Algebra and trigonometry",
            "learning_outcomes": (
                "Compute limits and derivatives of algebraic functions. "
                "Apply the power, product, and quotient rules. "
                "Interpret the derivative as an instantaneous rate of change. "
                "Solve applied problems involving tangent lines and motion."
            ),
            "teaching_format": "self_paced",
            "resources": (
                "Platform-authored demonstration content. "
                "No external textbook is required to complete this course."
            ),
            "is_published": True,
        }
        for field, value in update_data.items():
            setattr(course, field, value)
        db.add(course)
        db.commit()
        db.refresh(course)
    return course


def _ensure_module(
    db: Session,
    course_id: int,
    owner_id: int,
    title: str,
    description: str,
    order_index: int,
    estimated_hours: float,
) -> Module:
    existing = (
        db.query(Module)
        .filter(Module.course_id == course_id, Module.title == title)
        .first()
    )
    if existing:
        existing.description = description
        existing.order_index = order_index
        existing.estimated_hours = estimated_hours
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing
    module_in = ModuleCreate(
        title=title,
        description=description,
        order_index=order_index,
        estimated_hours=estimated_hours,
    )
    return course_service.create_module_for_course(db, course_id, module_in, owner_id)


def _ensure_topic(
    db: Session,
    course_id: int,
    owner_id: int,
    module_id: int,
    title: str,
    description: str,
    order_index: int,
) -> Topic:
    existing = (
        db.query(Topic)
        .filter(Topic.course_id == course_id, Topic.title == title)
        .first()
    )
    if existing:
        existing.description = description
        existing.module_id = module_id
        existing.order_index = order_index
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing
    topic_in = TopicCreate(title=title, description=description, order_index=order_index)
    return study_service.create_topic(db, topic_in, course_id)


def _ensure_lesson(
    db: Session,
    topic_id: int,
    owner_id: int,
    title: str,
    content: str,
    order_index: int,
    estimated_minutes: int,
) -> Lesson:
    existing = (
        db.query(Lesson)
        .filter(Lesson.topic_id == topic_id, Lesson.title == title)
        .first()
    )
    if existing:
        existing.content = content
        existing.order_index = order_index
        existing.estimated_minutes = estimated_minutes
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing
    lesson_in = LessonCreate(
        topic_id=topic_id,
        title=title,
        content=content,
        order_index=order_index,
        estimated_minutes=estimated_minutes,
        is_published=True,
    )
    return course_service.create_lesson(db, lesson_in, owner_id)


def _ensure_assessment(
    db: Session,
    user_id: int,
    course_id: int,
    topic_id: int | None,
    title: str,
    description: str,
    time_limit_minutes: int | None,
    questions: list[dict],
) -> Assessment:
    existing = (
        db.query(Assessment)
        .filter(Assessment.user_id == user_id, Assessment.title == title)
        .first()
    )
    if existing:
        existing.description = description
        existing.topic_id = topic_id
        existing.time_limit_minutes = time_limit_minutes
        db.add(existing)
        db.commit()
        db.refresh(existing)
        assessment = existing
    else:
        assessment_in = AssessmentCreate(
            title=title,
            description=description,
            course_id=course_id,
            topic_id=topic_id,
            time_limit_minutes=time_limit_minutes,
            is_mock_exam=False,
        )
        assessment = study_service.create_assessment(db, assessment_in, user_id)

    # Replace existing questions for idempotency.
    existing_questions = (
        db.query(AssessmentQuestion)
        .filter(AssessmentQuestion.assessment_id == assessment.id)
        .all()
    )
    for q in existing_questions:
        db.delete(q)
    db.commit()

    for order_index, q in enumerate(questions):
        q_in = AssessmentQuestionCreate(
            question_type=q["question_type"],
            stem=q["stem"],
            options=q.get("options"),
            correct_answer=q.get("correct_answer"),
            explanation=q.get("explanation"),
            points=q.get("points", 1.0),
            order_index=order_index,
        )
        study_service.add_assessment_question(db, assessment.id, user_id, q_in)

    return assessment


def _ensure_objective(
    db: Session,
    course_id: int,
    lesson_id: int,
    code: str,
    statement: str,
    bloom_level: str | None = None,
    order_index: int = 0,
):
    existing = (
        db.query(LearningObjective)
        .filter(LearningObjective.course_id == course_id, LearningObjective.code == code)
        .first()
    )
    if existing:
        existing.statement = statement
        existing.lesson_id = lesson_id
        existing.bloom_level = bloom_level
        existing.order_index = order_index
        db.add(existing)
        db.commit()
        db.refresh(existing)
        return existing
    objective_in = LearningObjectiveCreate(
        course_id=course_id,
        lesson_id=lesson_id,
        code=code,
        statement=statement,
        bloom_level=bloom_level,
        order_index=order_index,
        is_core=True,
    )
    return content_service.create_learning_objective(db, course_id, objective_in)


# ---------------------------------------------------------------------------
# Lesson content (platform-authored demonstration material)
# ---------------------------------------------------------------------------

INTRO_LIMITS_CONTENT = """# What Is a Limit?

A limit describes the value that a function approaches as its input gets closer
and closer to some number — without necessarily ever reaching it.

## The core idea

Imagine driving toward a destination. As you get closer, your position
approaches the destination's address. You might never actually arrive (for
example, if the road ends just before), but your position still gets
arbitrarily close to that address. A limit captures exactly this "approaching"
behavior.

## Notation

We write:

> lim (x → c) f(x) = L

This is read as "the limit of f(x) as x approaches c equals L." It means: as x
gets closer and closer to c (from either side), f(x) gets closer and closer to L.

## Worked example: f(x) = 2x + 3, find lim (x → 4) f(x)

Substitute values close to 4:

- x = 3.9 → f(3.9) = 2(3.9) + 3 = 10.8
- x = 3.99 → f(3.99) = 2(3.99) + 3 = 10.98
- x = 4.01 → f(4.01) = 2(4.01) + 3 = 11.02
- x = 4.1 → f(4.1) = 2(4.1) + 3 = 11.2

As x approaches 4, f(x) approaches 11. Since f(x) = 2x + 3 is a continuous
polynomial, we can also evaluate directly: f(4) = 2(4) + 3 = 11.

> lim (x → 4) (2x + 3) = 11

## Exercises

1. Find lim (x → 2) (3x − 5).
2. Find lim (x → −1) (x² + 4x).
3. Explain in your own words why lim (x → c) f(x) = f(c) when f is continuous at c.
"""

ALGEBRAIC_LIMITS_CONTENT = """# Computing Limits Algebraically

When direct substitution gives a defined number, the limit is that number. When
it gives an indeterminate form such as 0/0, we simplify first.

## Direct substitution (easy case)

If f is continuous at c, then lim (x → c) f(x) = f(c).

**Example:** lim (x → 3) (x² − 2x + 1)
= 3² − 2(3) + 1 = 9 − 6 + 1 = 4.

## The 0/0 case: factor and cancel

**Example:** lim (x → 2) (x² − 4)/(x − 2)

Direct substitution gives (4 − 4)/(2 − 2) = 0/0, which is indeterminate.
Factor the numerator:

x² − 4 = (x − 2)(x + 2)

So:

(x² − 4)/(x − 2) = (x − 2)(x + 2)/(x − 2) = x + 2, for x ≠ 2.

Therefore:

lim (x → 2) (x² − 4)/(x − 2) = lim (x → 2) (x + 2) = 4.

> Note: The original function is undefined at x = 2, but the limit still exists
> because limits describe behavior *near* 2, not *at* 2.

## Worked example: rationalizing

**Example:** lim (x → 0) (√(x + 1) − 1)/x

Direct substitution gives 0/0. Multiply numerator and denominator by the
conjugate √(x + 1) + 1:

[(√(x + 1) − 1)(√(x + 1) + 1)] / [x(√(x + 1) + 1)]
= [(x + 1) − 1] / [x(√(x + 1) + 1)]
= x / [x(√(x + 1) + 1)]
= 1 / (√(x + 1) + 1), for x ≠ 0.

Now substitute x = 0:

lim = 1 / (√1 + 1) = 1/2.

## Exercises

1. Compute lim (x → 3) (x² − 9)/(x − 3).
2. Compute lim (x → 0) (√(x + 4) − 2)/x.
3. Compute lim (x → −2) (x² + 3x + 2)/(x + 2).
"""

CONTINUITY_CONTENT = """# Continuous Functions

A function is continuous at a point if its graph has no break, jump, or hole at
that point.

## Three conditions for continuity at x = c

A function f is continuous at c if and only if all three hold:

1. f(c) is defined.
2. lim (x → c) f(x) exists.
3. lim (x → c) f(x) = f(c).

## Example: continuous everywhere

f(x) = x² is continuous at every real number. For any c:

- f(c) = c² is defined.
- lim (x → c) x² = c² exists.
- lim (x → c) x² = c² = f(c).

✓ Continuous at c.

## Example: not continuous (removable hole)

f(x) = (x² − 1)/(x − 1)

At x = 1: f(1) is undefined (0/0). Condition 1 fails, so f is not continuous at
x = 1. However, lim (x → 1) f(x) = lim (x → 1) (x + 1) = 2, so the *limit*
exists — it's a removable discontinuity (a hole).

## Example: jump discontinuity

f(x) = { x + 1 if x < 2; x − 1 if x ≥ 2 }

lim (x → 2⁻) f(x) = 3, but lim (x → 2⁺) f(x) = 1. The left and right limits
differ, so the limit does not exist. Condition 2 fails — a jump discontinuity.

## Exercises

1. Is f(x) = 1/x continuous at x = 0? Why or why not?
2. Is f(x) = √x continuous at x = 0? Explain.
3. Classify the discontinuity of f(x) = (x² − 4)/(x − 2) at x = 2.
"""

DERIVATIVE_DEFINITION_CONTENT = """# The Derivative as a Rate of Change

The derivative measures how fast a function changes at a single point — the
instantaneous rate of change.

## From average to instantaneous rate of change

The average rate of change of f over [a, b] is:

> (f(b) − f(a)) / (b − a)

This is the slope of the secant line through (a, f(a)) and (b, f(b)).

As b gets closer to a, the secant line approaches the tangent line at a. The
derivative f'(a) is the limit of these average rates:

> f'(a) = lim (h → 0) [f(a + h) − f(a)] / h

## Worked example: f(x) = x², find f'(2)

f'(2) = lim (h → 0) [(2 + h)² − 2²] / h
      = lim (h → 0) [(4 + 4h + h²) − 4] / h
      = lim (h → 0) (4h + h²) / h
      = lim (h → 0) (4 + h)
      = 4

So f'(2) = 4. The tangent line to y = x² at x = 2 has slope 4.

## Interpretation

- If f(t) is position at time t, then f'(t) is velocity at time t.
- f'(x) > 0 means f is increasing at x; f'(x) < 0 means f is decreasing.

## Exercises

1. Use the definition to find f'(3) for f(x) = x².
2. Use the definition to find f'(1) for f(x) = 3x + 2.
3. What does f'(x) > 0 tell you about the graph of f?
"""

INSTANTANEOUS_RATE_CONTENT = """# The Derivative as Instantaneous Rate of Change

The derivative answers: "how fast is f changing right now, at this exact input?"

## Position and motion

If s(t) gives an object's position at time t, then:

> s'(t) = instantaneous velocity at time t

**Example:** s(t) = t² (position in meters, t in seconds).

s'(t) = 2t (using the power rule, derived next).

At t = 3 seconds: s'(3) = 2(3) = 6 m/s. The object's instantaneous velocity at
the 3-second mark is 6 meters per second.

Compare with average velocity over [3, 4]:

[s(4) − s(3)] / (4 − 3) = (16 − 9) / 1 = 7 m/s.

The average over the whole second is 7 m/s, but the instantaneous velocity at
the start of that second is 6 m/s — they differ because the object is
accelerating.

## Tangent line

The derivative f'(a) is also the slope of the tangent line to y = f(x) at x = a.

**Example:** f(x) = x² at x = 1. f'(1) = 2. The tangent line passes through
(1, 1) with slope 2:

y − 1 = 2(x − 1), or y = 2x − 1.

## Exercises

1. s(t) = 5t². Find the instantaneous velocity at t = 2.
2. Find the slope of the tangent line to f(x) = x³ at x = 1 (answer: 3).
3. A car's position is s(t) = 20t − t². When is its velocity zero?
"""

POWER_RULE_CONTENT = """# The Power Rule

The power rule is the most important shortcut in differential calculus. It lets
you differentiate powers of x without using the limit definition every time.

## The rule

For any real number n:

> d/dx [xⁿ] = n·x⁽ⁿ⁻¹⁾

**Why it works (sketch):** Using the limit definition on f(x) = xⁿ and
expanding (x + h)ⁿ with the binomial theorem, all terms containing h vanish as
h → 0 except n·x⁽ⁿ⁻¹⁾·h, giving f'(x) = n·x⁽ⁿ⁻¹⁾.

## Worked examples

**Example 1:** d/dx [x⁵] = 5x⁴

**Example 2:** d/dx [x^(1/2)] = (1/2)x^(−1/2) = 1/(2√x)

**Example 3:** d/dx [x^(−3)] = −3x^(−4) = −3/x⁴

**Example 4:** d/dx [7x³] = 7 · 3x² = 21x² (constant multiple rule)

## Step-by-step: differentiate f(x) = 4x³ − 2x² + 5x − 9

Apply the power rule term by term:

- d/dx [4x³] = 4 · 3x² = 12x²
- d/dx [−2x²] = −2 · 2x = −4x
- d/dx [5x] = 5 · 1x⁰ = 5
- d/dx [−9] = 0 (derivative of a constant)

Combine:

f'(x) = 12x² − 4x + 5

## Exercises

1. Differentiate f(x) = x⁷.
2. Differentiate f(x) = 5x⁴ − 3x² + 2.
3. Differentiate f(x) = 1/x² (rewrite as x^(−2) first).
4. Differentiate f(x) = √x (rewrite as x^(1/2) first).
"""

APPLYING_POWER_RULE_CONTENT = """# Applying the Power Rule — Practice

Work through these exercises to build fluency with the power rule.

## Guided practice

**Problem:** Differentiate f(x) = 3x⁴ − 5x³ + 2x − 7.

**Step 1:** Identify each term: 3x⁴, −5x³, 2x, −7.

**Step 2:** Apply the power rule to each term:
- d/dx [3x⁴] = 3 · 4x³ = 12x³
- d/dx [−5x³] = −5 · 3x² = −15x²
- d/dx [2x] = 2 · 1 = 2
- d/dx [−7] = 0

**Step 3:** Combine:

f'(x) = 12x³ − 15x² + 2

## Independent exercises

1. Differentiate f(x) = 2x⁵ + x³ − 4x.
2. Differentiate f(x) = 6x² − 9x + 1.
3. Differentiate f(x) = x^(1/3) − 4x^(−1).
4. Find f'(2) for f(x) = x³.
5. Find f'(−1) for f(x) = 2x⁴ − 3x².

> Work each problem on paper before checking the answer. Derivative fluency
> comes from doing, not just reading.
"""

PRODUCT_RULE_CONTENT = """# The Product Rule

When a function is a product of two differentiable functions, the derivative is
NOT the product of the derivatives.

## The rule

If f(x) = u(x)·v(x), then:

> f'(x) = u'(x)·v(x) + u(x)·v'(x)

("First times derivative of second, plus second times derivative of first.")

## Worked example: f(x) = x²·sin(x) — conceptual setup

Let u(x) = x² and v(x) = sin(x).
- u'(x) = 2x
- v'(x) = cos(x)

f'(x) = 2x·sin(x) + x²·cos(x)

## Worked example (algebraic): f(x) = (x² + 1)(x³ − 2x)

Let u(x) = x² + 1, v(x) = x³ − 2x.
- u'(x) = 2x
- v'(x) = 3x² − 2

f'(x) = 2x(x³ − 2x) + (x² + 1)(3x² − 2)

Expand:
= 2x⁴ − 4x² + (3x⁴ − 2x² + 3x² − 2)
= 2x⁴ − 4x² + 3x⁴ + x² − 2
= 5x⁴ − 3x² − 2

## Exercises

1. Differentiate f(x) = x²·(x + 3).
2. Differentiate f(x) = (2x + 1)(x² − 4).
3. Differentiate f(x) = x³·eˣ (conceptual: write the answer using the rule).
"""

QUOTIENT_RULE_CONTENT = """# The Quotient Rule

When a function is a quotient of two differentiable functions:

## The rule

If f(x) = u(x)/v(x) and v(x) ≠ 0, then:

> f'(x) = [u'(x)·v(x) − u(x)·v'(x)] / [v(x)]²

(Mnemonic: "low d-high minus high d-low, over the square of what's below.")

## Worked example: f(x) = x²/(x + 1)

Let u(x) = x², v(x) = x + 1.
- u'(x) = 2x
- v'(x) = 1

f'(x) = [2x(x + 1) − x²(1)] / (x + 1)²
     = [2x² + 2x − x²] / (x + 1)²
     = [x² + 2x] / (x + 1)²

## Worked example: f(x) = (3x − 1)/(2x + 5)

u(x) = 3x − 1, u'(x) = 3
v(x) = 2x + 5, v'(x) = 2

f'(x) = [3(2x + 5) − (3x − 1)(2)] / (2x + 5)²
     = [6x + 15 − 6x + 2] / (2x + 5)²
     = 17 / (2x + 5)²

## Exercises

1. Differentiate f(x) = x/(x + 1).
2. Differentiate f(x) = (x² + 1)/x.
3. Differentiate f(x) = (2x − 3)/(x + 4).
"""


# ---------------------------------------------------------------------------
# Question banks (deterministic, for assessment + mastery)
# ---------------------------------------------------------------------------

LIMITS_QUESTIONS = [
    {
        "question_type": "multiple_choice",
        "stem": "What does lim (x → c) f(x) = L mean?",
        "options": '["f(c) = L", "As x approaches c, f(x) approaches L", "f(x) equals L at x = c", "f is continuous at c"]',
        "correct_answer": "As x approaches c, f(x) approaches L",
        "explanation": "A limit describes the value f(x) approaches as x gets closer to c, not necessarily the value at c.",
        "points": 1.0,
        "order_index": 0,
    },
    {
        "question_type": "multiple_choice",
        "stem": "Find lim (x → 3) (2x + 1).",
        "options": '["5", "6", "7", "8"]',
        "correct_answer": "7",
        "explanation": "Substitute x = 3: 2(3) + 1 = 7. The polynomial is continuous, so direct substitution works.",
        "points": 1.0,
        "order_index": 1,
    },
    {
        "question_type": "multiple_choice",
        "stem": "lim (x → 2) (x² − 4)/(x − 2) equals:",
        "options": '["0", "2", "4", "undefined"]',
        "correct_answer": "4",
        "explanation": "Factor: (x² − 4)/(x − 2) = (x − 2)(x + 2)/(x − 2) = x + 2 for x ≠ 2. Then lim (x → 2) (x + 2) = 4.",
        "points": 1.0,
        "order_index": 2,
    },
    {
        "question_type": "multiple_choice",
        "stem": "A function f is continuous at x = c if:",
        "options": '["f(c) is defined", "lim (x → c) f(x) exists", "lim (x → c) f(x) = f(c)", "All of the above"]',
        "correct_answer": "All of the above",
        "explanation": "Continuity requires all three: f(c) defined, the limit exists, and they are equal.",
        "points": 1.0,
        "order_index": 3,
    },
    {
        "question_type": "short_answer",
        "stem": "Explain in one sentence why lim (x → 2) (x² − 4)/(x − 2) = 4 even though f(2) is undefined.",
        "correct_answer": "Because the limit describes values near x = 2, and after factoring and canceling (x − 2), the simplified expression x + 2 approaches 4.",
        "explanation": "The factor (x − 2) cancels for x ≠ 2, leaving x + 2, whose limit at x = 2 is 4. The hole at x = 2 does not affect the limit.",
        "points": 1.0,
        "order_index": 4,
    },
]

DERIVATIVES_QUESTIONS = [
    {
        "question_type": "multiple_choice",
        "stem": "If s(t) = t², what is the instantaneous velocity at t = 3?",
        "options": '["3 m/s", "6 m/s", "9 m/s", "12 m/s"]',
        "correct_answer": "6 m/s",
        "explanation": "s'(t) = 2t, so s'(3) = 2(3) = 6 m/s.",
        "points": 1.0,
        "order_index": 0,
    },
    {
        "question_type": "multiple_choice",
        "stem": "Using the definition, f'(2) for f(x) = x² equals:",
        "options": '["2", "4", "6", "8"]',
        "correct_answer": "4",
        "explanation": "f'(2) = lim (h → 0) [(2+h)² − 4]/h = lim (h → 0) (4 + h) = 4.",
        "points": 1.0,
        "order_index": 1,
    },
    {
        "question_type": "multiple_choice",
        "stem": "d/dx [x⁵] =",
        "options": '["5x⁴", "x⁵", "4x⁴", "5x⁵"]',
        "correct_answer": "5x⁴",
        "explanation": "Power rule: d/dx [xⁿ] = n·x⁽ⁿ⁻¹⁾, so d/dx [x⁵] = 5x⁴.",
        "points": 1.0,
        "order_index": 2,
    },
    {
        "question_type": "multiple_choice",
        "stem": "Differentiate f(x) = 4x³ − 2x² + 5x − 9.",
        "options": '["12x² − 4x + 5", "12x² − 4x + 5 − 9", "12x³ − 4x² + 5", "4x² − 4x + 5"]',
        "correct_answer": "12x² − 4x + 5",
        "explanation": "Term by term: 12x² − 4x + 5 + 0 = 12x² − 4x + 5.",
        "points": 1.0,
        "order_index": 3,
    },
    {
        "question_type": "short_answer",
        "stem": "Differentiate f(x) = x⁷ using the power rule.",
        "correct_answer": "7x⁶",
        "explanation": "Power rule: d/dx [x⁷] = 7x⁽⁷⁻¹⁾ = 7x⁶.",
        "points": 1.0,
        "order_index": 4,
    },
]

PRODUCT_QUOTIENT_QUESTIONS = [
    {
        "question_type": "multiple_choice",
        "stem": "The product rule states f'(x) = u'v + uv' for f = uv. This means:",
        "options": '["The derivative of a product is the product of the derivatives", "First times derivative of second plus second times derivative of first", "The derivative of a product is always zero", "Only the first function is differentiated"]',
        "correct_answer": "First times derivative of second plus second times derivative of first",
        "explanation": "f' = u'v + uv': derivative of first times second, plus first times derivative of second.",
        "points": 1.0,
        "order_index": 0,
    },
    {
        "question_type": "multiple_choice",
        "stem": "Differentiate f(x) = x²(x + 3).",
        "options": '["2x(x + 3) + x²", "2x(x + 3)", "x² + 2x", "3x² + 6x"]',
        "correct_answer": "2x(x + 3) + x²",
        "explanation": "u = x², u' = 2x; v = x + 3, v' = 1. f' = 2x(x + 3) + x²(1) = 2x(x + 3) + x².",
        "points": 1.0,
        "order_index": 1,
    },
    {
        "question_type": "multiple_choice",
        "stem": "The quotient rule denominator is:",
        "options": '["u(x)", "v(x)", "[v(x)]²", "[u(x)]²"]',
        "correct_answer": "[v(x)]²",
        "explanation": "f' = (u'v − uv') / v²; the denominator is the square of the bottom function.",
        "points": 1.0,
        "order_index": 2,
    },
    {
        "question_type": "multiple_choice",
        "stem": "Differentiate f(x) = (3x − 1)/(2x + 5).",
        "options": '["17/(2x + 5)²", "3/(2x + 5)", "6/(2x + 5)²", "1/(2x + 5)²"]',
        "correct_answer": "17/(2x + 5)²",
        "explanation": "f' = [3(2x + 5) − (3x − 1)(2)] / (2x + 5)² = [6x + 15 − 6x + 2] / (2x + 5)² = 17/(2x + 5)².",
        "points": 1.0,
        "order_index": 3,
    },
    {
        "question_type": "short_answer",
        "stem": "Differentiate f(x) = x/(x + 1) using the quotient rule.",
        "correct_answer": "1/(x + 1)²",
        "explanation": "u = x, u' = 1; v = x + 1, v' = 1. f' = [1(x + 1) − x(1)] / (x + 1)² = 1 / (x + 1)².",
        "points": 1.0,
        "order_index": 4,
    },
]


def main() -> int:
    # Ensure tables exist on the demo database.
    models_base.Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        user = _ensure_demo_user(db)
        owner_id = user.id

        course = _ensure_course(db, owner_id)

        # ── Module 1: Limits and Continuity ──
        m1 = _ensure_module(
            db, course.id, owner_id,
            "Module 1: Limits and Continuity",
            "Foundations: what a limit is, computing limits, and continuity.",
            order_index=0,
            estimated_hours=5.0,
        )

        t11 = _ensure_topic(
            db, course.id, owner_id, m1.id,
            "1.1 Introduction to Limits",
            "The concept of a limit and limit notation.",
            order_index=0,
        )
        _ensure_lesson(
            db, t11.id, owner_id,
            "1.1.1 What Is a Limit?",
            INTRO_LIMITS_CONTENT,
            order_index=0,
            estimated_minutes=20,
        )
        _ensure_lesson(
            db, t11.id, owner_id,
            "1.1.2 Computing Limits Algebraically",
            ALGEBRAIC_LIMITS_CONTENT,
            order_index=1,
            estimated_minutes=25,
        )

        t12 = _ensure_topic(
            db, course.id, owner_id, m1.id,
            "1.2 Continuity",
            "Continuous functions and the three conditions for continuity.",
            order_index=1,
        )
        _ensure_lesson(
            db, t12.id, owner_id,
            "1.2.1 Continuous Functions",
            CONTINUITY_CONTENT,
            order_index=0,
            estimated_minutes=20,
        )

        # ── Module 2: Derivatives ──
        m2 = _ensure_module(
            db, course.id, owner_id,
            "Module 2: Derivatives",
            "The derivative as a rate of change, power rule, product and quotient rules.",
            order_index=1,
            estimated_hours=10.0,
        )

        t21 = _ensure_topic(
            db, course.id, owner_id, m2.id,
            "2.1 The Derivative as a Rate of Change",
            "From average to instantaneous rate of change; the derivative definition.",
            order_index=0,
        )
        _ensure_lesson(
            db, t21.id, owner_id,
            "2.1.1 The Derivative Definition",
            DERIVATIVE_DEFINITION_CONTENT,
            order_index=0,
            estimated_minutes=25,
        )
        _ensure_lesson(
            db, t21.id, owner_id,
            "2.1.2 Instantaneous Rate of Change",
            INSTANTANEOUS_RATE_CONTENT,
            order_index=1,
            estimated_minutes=20,
        )

        t22 = _ensure_topic(
            db, course.id, owner_id, m2.id,
            "2.2 The Power Rule",
            "Differentiating powers of x and applying the rule term by term.",
            order_index=1,
        )
        _ensure_lesson(
            db, t22.id, owner_id,
            "2.2.1 The Power Rule",
            POWER_RULE_CONTENT,
            order_index=0,
            estimated_minutes=25,
        )
        _ensure_lesson(
            db, t22.id, owner_id,
            "2.2.2 Applying the Power Rule — Practice",
            APPLYING_POWER_RULE_CONTENT,
            order_index=1,
            estimated_minutes=30,
        )

        t23 = _ensure_topic(
            db, course.id, owner_id, m2.id,
            "2.3 Product and Quotient Rules",
            "Differentiating products and quotients of functions.",
            order_index=2,
        )
        _ensure_lesson(
            db, t23.id, owner_id,
            "2.3.1 The Product Rule",
            PRODUCT_RULE_CONTENT,
            order_index=0,
            estimated_minutes=25,
        )
        _ensure_lesson(
            db, t23.id, owner_id,
            "2.3.2 The Quotient Rule",
            QUOTIENT_RULE_CONTENT,
            order_index=1,
            estimated_minutes=25,
        )

        # ── Assessments (linked to topics for mastery tracking) ──
        _ensure_assessment(
            db, user.id, course.id, t11.id,
            "Quiz: Introduction to Limits",
            "Five questions on limits and limit notation.",
            time_limit_minutes=15,
            questions=LIMITS_QUESTIONS,
        )
        _ensure_assessment(
            db, user.id, course.id, t22.id,
            "Quiz: The Power Rule",
            "Five questions on differentiating powers of x.",
            time_limit_minutes=15,
            questions=DERIVATIVES_QUESTIONS,
        )
        _ensure_assessment(
            db, user.id, course.id, t23.id,
            "Quiz: Product and Quotient Rules",
            "Five questions on the product and quotient rules.",
            time_limit_minutes=15,
            questions=PRODUCT_QUOTIENT_QUESTIONS,
        )

        # ── Learning objectives linked to lessons (deterministic QA coverage) ──
        objective_specs = [
            ("1.1.1 What Is a Limit?", "LO-1.1", "Understand the concept of a limit and limit notation.", "understand"),
            ("1.1.2 Computing Limits Algebraically", "LO-1.2", "Compute limits using direct substitution, factoring, and rationalization.", "apply"),
            ("1.2.1 Continuous Functions", "LO-1.3", "Apply the three conditions for continuity and classify discontinuities.", "apply"),
            ("2.1.1 The Derivative Definition", "LO-2.1", "Compute the derivative using the limit definition and interpret it as a rate of change.", "apply"),
            ("2.1.2 Instantaneous Rate of Change", "LO-2.2", "Interpret the derivative as instantaneous velocity and tangent-line slope.", "apply"),
            ("2.2.1 The Power Rule", "LO-2.3", "Differentiate powers of x using the power rule, term by term.", "apply"),
            ("2.2.2 Applying the Power Rule — Practice", "LO-2.4", "Apply the power rule to polynomials and solve practice problems.", "apply"),
            ("2.3.1 The Product Rule", "LO-2.5", "Differentiate products of functions using the product rule.", "apply"),
            ("2.3.2 The Quotient Rule", "LO-2.6", "Differentiate quotients of functions using the quotient rule.", "apply"),
        ]
        for title, code, statement, bloom in objective_specs:
            lesson = (
                db.query(Lesson)
                .join(Topic, Lesson.topic_id == Topic.id)
                .filter(Topic.course_id == course.id, Lesson.title == title)
                .first()
            )
            if lesson:
                _ensure_objective(
                    db, course.id, lesson.id, code, statement, bloom_level=bloom,
                )

        db.commit()
        print("Math 101 demo content seeded successfully.")
        print(f"  user_id={user.id} email={DEMO_USER_EMAIL}")
        print(f"  course_id={course.id} code=MATH101 published={course.is_published}")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
