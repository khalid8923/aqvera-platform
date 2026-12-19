"""Student diagnostic engine.

Establishes a student's actual knowledge level in an academic domain before
teaching begins. The diagnostic is adaptive:

- It records the student's educational background and self-assessment.
- It selects questions from the domain's concept graph, starting at
  foundational concepts (no unmet prerequisites).
- A correct answer unlocks dependent concepts; a failed answer triggers
  prerequisite remediation.
- Concepts already demonstrated as mastered are not re-asked.
- Each concept is classified as unknown / partially understood / mastered.

All question generation and grading is deterministic so the engine works
without a live AI provider. AI may optionally enrich questions but is never a
hard dependency (zero-cost policy).
"""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from app.models.adaptive_learning import (
    AcademicDomain,
    Concept,
    ConceptPrerequisite,
    DiagnosticSession,
    DiagnosticQuestion,
    DiagnosticAnswer,
    DiagnosticResult,
    DiagnosticStatus,
    StudentConceptMastery,
    Subject,
)
from app.models.student import StudentProfile
from app.services import domain_service
from app.services.adaptive import MASTERY_THRESHOLD

MAX_DIAGNOSTIC_QUESTIONS = 12

DIFFICULTY_ORDER = ["beginner", "intermediate", "advanced"]


def _numeric_close(student_val: float, correct_val: float) -> bool:
    absolute_tolerance = 0.01
    relative_tolerance = 0.01
    return abs(student_val - correct_val) <= max(
        absolute_tolerance, relative_tolerance * abs(correct_val)
    )


RUBRIC_CORRECT_THRESHOLD = 0.70
RUBRIC_PARTIAL_THRESHOLD = 0.40


def _score_short_answer(answer_text: str, question: DiagnosticQuestion) -> Optional[float]:
    correct = (question.correct_answer or "").strip()
    student = (answer_text or "").strip()
    if not correct:
        return None
    rubric = question.rubric or {}
    if isinstance(rubric, dict):
        keywords = rubric.get("keywords")
        if keywords and isinstance(keywords, list) and keywords:
            student_lc = student.lower()
            matched = sum(1 for kw in keywords if str(kw).strip().lower() in student_lc)
            return min(1.0, matched / len(keywords))
    if student == correct:
        return 1.0
    correct_words = set(correct.lower().split())
    student_words = set(student.lower().split())
    if not correct_words:
        return None
    overlap = len(correct_words & student_words)
    return overlap / len(correct_words)


def _map_score_to_outcome(score: Optional[float]) -> tuple[Optional[bool], bool]:
    if score is None:
        return None, False
    if score >= RUBRIC_CORRECT_THRESHOLD:
        return True, False
    if score >= RUBRIC_PARTIAL_THRESHOLD:
        return False, True
    return False, False


@dataclass
class DiagnosticQuestionPayload:
    question_id: int
    concept_key: Optional[str]
    concept_label: Optional[str]
    question_text: str
    question_type: str
    options: Optional[list[str]]
    difficulty: str
    order_index: int


@dataclass
class DiagnosticNext:
    session_id: int
    status: str
    question: Optional[DiagnosticQuestionPayload] = None
    completed: bool = False
    result: Optional[dict] = None
    message: str = ""


@dataclass
class ConceptAssessment:
    concept_key: str
    concept_label: str
    difficulty: str
    state: str  # not_assessed | mastered | partial | failed
    score: Optional[float]


def _generate_question_text(concept: Concept, subject_label: str) -> str:
    return (
        f"What is {concept.label}, and why does it matter in {subject_label}? "
        f"Explain in your own words."
    )


def _rubric_keywords(concept: Concept) -> list[str]:
    words: list[str] = []
    for text in (concept.label or "", concept.description or ""):
        for word in text.lower().split():
            word = word.strip(".,;:()[]\"'-")
            if len(word) > 3 and word not in words:
                words.append(word)
    return words[:6] or [concept.label.lower()]


def _build_questions(
    db: Session,
    session: DiagnosticSession,
    concepts: list[Concept],
    subject_by_id: dict,
) -> list[DiagnosticQuestion]:
    questions: list[DiagnosticQuestion] = []
    for index, concept in enumerate(concepts):
        subject = subject_by_id.get(concept.subject_id)
        subject_label = subject.label if subject else "this subject"
        q = DiagnosticQuestion(
            session_id=session.id,
            domain_id=session.domain_id,
            concept_id=concept.id,
            question_text=_generate_question_text(concept, subject_label),
            question_type="short_answer",
            correct_answer=concept.description or concept.label,
            rubric={"keywords": _rubric_keywords(concept)},
            difficulty=concept.difficulty_level,
            order_index=index,
            source_evidence_ids=None,
            is_ai_generated=False,
        )
        db.add(q)
        questions.append(q)
    db.flush()
    return questions


def _concept_states(
    db: Session, session: DiagnosticSession, concepts: list[Concept]
) -> dict[int, ConceptAssessment]:
    answers = (
        db.query(DiagnosticAnswer)
        .join(DiagnosticQuestion, DiagnosticAnswer.question_id == DiagnosticQuestion.id)
        .filter(DiagnosticQuestion.session_id == session.id)
        .all()
    )
    question_by_id = {
        q.id: q
        for q in db.query(DiagnosticQuestion).filter(DiagnosticQuestion.session_id == session.id).all()
    }
    states: dict[int, ConceptAssessment] = {}
    for concept in concepts:
        states[concept.id] = ConceptAssessment(
            concept_key=concept.key,
            concept_label=concept.label,
            difficulty=concept.difficulty_level,
            state="not_assessed",
            score=None,
        )
    for answer in answers:
        question = question_by_id.get(answer.question_id)
        if question is None or question.concept_id is None:
            continue
        state = states[question.concept_id]
        if answer.is_correct is True:
            state.state = "mastered"
            state.score = answer.score or 1.0
        elif answer.is_partial:
            state.state = "partial"
            state.score = answer.score or 0.5
        elif answer.is_correct is False:
            state.state = "failed"
            state.score = answer.score or 0.0
    return states


def _prerequisite_map(
    db: Session, concepts: list[Concept]
) -> dict[int, list[Concept]]:
    concept_ids = [c.id for c in concepts]
    if not concept_ids:
        return {}
    rows = (
        db.query(ConceptPrerequisite)
        .filter(
            ConceptPrerequisite.concept_id.in_(concept_ids),
            ConceptPrerequisite.requirement_type == "required",
        )
        .all()
    )
    concept_by_id = {c.id: c for c in concepts}
    result: dict[int, list[Concept]] = {c.id: [] for c in concepts}
    for row in rows:
        prereq = concept_by_id.get(row.prerequisite_concept_id)
        if prereq is not None:
            result.setdefault(row.concept_id, []).append(prereq)
    return result


def _mastered_ids(states: dict[int, ConceptAssessment]) -> set[int]:
    return {cid for cid, s in states.items() if s.state == "mastered"}


def _unlocked_candidates(
    concepts: list[Concept],
    states: dict[int, ConceptAssessment],
    prereq_map: dict[int, list[Concept]],
    assessed_ids: set[int],
) -> list[Concept]:
    mastered = _mastered_ids(states)
    candidates: list[Concept] = []
    for concept in concepts:
        if concept.id in assessed_ids:
            continue
        prereqs = prereq_map.get(concept.id, [])
        if not prereqs or all(p.id in mastered for p in prereqs):
            candidates.append(concept)
    return candidates


def _next_difficulty(
    states: dict[int, ConceptAssessment],
    candidates: list[Concept],
) -> str:
    failed_bands = {
        states[cid].difficulty for cid, s in states.items() if s.state == "failed"
    }
    if failed_bands:
        order = {b: i for i, b in enumerate(DIFFICULTY_ORDER)}
        return DIFFICULTY_ORDER[min(order[b] for b in failed_bands)]
    mastered_bands = {states[cid].difficulty for cid in _mastered_ids(states)}
    if "beginner" in mastered_bands:
        return "intermediate"
    return "beginner"


def start_diagnostic_session(
    db: Session,
    user,
    domain_key: str,
    *,
    educational_background: Optional[str] = None,
    self_assessment: Optional[str] = None,
) -> DiagnosticNext:
    domain = domain_service.get_domain(db, domain_key)
    if domain is None:
        raise ValueError(f"Unknown domain: {domain_key}")
    if not domain.is_active:
        raise ValueError(f"Domain is not active: {domain_key}")

    concepts = domain_service.list_concepts(db, domain_id=domain.id)
    if not concepts:
        return DiagnosticNext(
            session_id=0,
            status="insufficient_content",
            completed=True,
            message=(
                f"The domain '{domain.label}' has no authored concept content "
                "yet, so a diagnostic cannot be generated. It is reported as "
                "incomplete until curriculum content is authored."
            ),
        )

    session = DiagnosticSession(
        user_id=user.id,
        domain_id=domain.id,
        status=DiagnosticStatus.IN_PROGRESS,
        session_data={
            "educational_background": educational_background,
            "self_assessment": self_assessment,
            "domain_key": domain_key,
        },
    )
    db.add(session)
    db.flush()

    subjects = db.query(Subject).filter(Subject.domain_id == domain.id).all()
    subject_by_id = {s.id: s for s in subjects}

    questions = _build_questions(db, session, concepts, subject_by_id)
    db.commit()
    db.refresh(session)

    prereq_map = _prerequisite_map(db, concepts)
    states = _concept_states(db, session, concepts)
    candidates = _unlocked_candidates(concepts, states, prereq_map, set())
    difficulty = _next_difficulty(states, candidates)
    band = [c for c in candidates if c.difficulty_level == difficulty] or candidates
    band.sort(key=lambda c: c.order_index)

    question = None
    if band:
        question = _question_for_concept(questions, band[0])
    elif questions:
        question = questions[0]

    return _next_payload(db, session, question)


def _question_for_concept(
    questions: list[DiagnosticQuestion], concept: Concept
) -> Optional[DiagnosticQuestion]:
    for q in questions:
        if q.concept_id == concept.id:
            return q
    return None


def _next_payload(
    db: Session, session: DiagnosticSession, question: Optional[DiagnosticQuestion]
) -> DiagnosticNext:
    payload = None
    if question is not None and question.concept_id is not None:
        concept = (
            db.query(Concept).filter(Concept.id == question.concept_id).first()
        )
        payload = DiagnosticQuestionPayload(
            question_id=question.id,
            concept_key=concept.key if concept else None,
            concept_label=concept.label if concept else None,
            question_text=question.question_text,
            question_type=question.question_type,
            options=question.options,
            difficulty=question.difficulty,
            order_index=question.order_index,
        )
    return DiagnosticNext(
        session_id=session.id,
        status=session.status,
        question=payload,
        completed=False,
        message=(
            "Answer the question to verify your knowledge. "
            "Questions adapt to what you show you know."
        )
        if payload
        else "No more questions to ask.",
    )


def submit_diagnostic_answer(
    db: Session,
    session_id: int,
    *,
    answer_text: Optional[str] = None,
    selected_option: Optional[str] = None,
) -> DiagnosticNext:
    session = db.query(DiagnosticSession).filter(DiagnosticSession.id == session_id).first()
    if session is None:
        raise ValueError("Diagnostic session not found")
    if session.status != DiagnosticStatus.IN_PROGRESS:
        return DiagnosticNext(
            session_id=session_id,
            status=session.status,
            completed=True,
            message="This diagnostic session is already finished.",
        )

    question = _next_unanswered_question(db, session_id)
    if question is None:
        return _finish(db, session)

    is_correct, is_partial, score = _grade_answer(db, question, answer_text, selected_option)

    answer = DiagnosticAnswer(
        session_id=session.id,
        question_id=question.id,
        answer_text=answer_text,
        selected_option=selected_option,
        is_correct=is_correct,
        is_partial=is_partial,
        score=score,
        difficulty_at_time=question.difficulty,
    )
    db.add(answer)

    if question.concept_id is not None:
        _update_concept_mastery(db, session.user_id, question.concept_id, score)

    db.commit()

    concepts = domain_service.list_concepts(db, domain_id=session.domain_id)
    states = _concept_states(db, session, concepts)
    prereq_map = _prerequisite_map(db, concepts)

    answered_count = (
        db.query(DiagnosticAnswer)
        .filter(DiagnosticAnswer.session_id == session_id)
        .count()
    )
    assessed_ids = {
        q.id
        for q in db.query(DiagnosticQuestion)
        .join(DiagnosticAnswer, DiagnosticAnswer.question_id == DiagnosticQuestion.id)
        .filter(DiagnosticQuestion.session_id == session_id)
        .all()
    }

    done = answered_count >= MAX_DIAGNOSTIC_QUESTIONS
    candidates = _unlocked_candidates(concepts, states, prereq_map, assessed_ids)
    difficulty = _next_difficulty(states, candidates)
    band = [c for c in candidates if c.difficulty_level == difficulty] or candidates
    band.sort(key=lambda c: c.order_index)

    next_question = None
    if not done and band:
        next_question = _question_for_concept(
            db.query(DiagnosticQuestion)
            .filter(DiagnosticQuestion.session_id == session_id)
            .all(),
            band[0],
        )
    if done or next_question is None:
        if not done and candidates:
            any_c = sorted(candidates, key=lambda c: c.order_index)
            next_question = _question_for_concept(
                db.query(DiagnosticQuestion)
                .filter(DiagnosticQuestion.session_id == session_id)
                .all(),
                any_c[0],
            )
        if next_question is None:
            done = True

    if done:
        session.status = DiagnosticStatus.COMPLETED
        session.completed_at = datetime.now(timezone.utc)
        db.add(session)
        db.commit()
        return _finish(db, session)

    return _next_payload(db, session, next_question)


def _next_unanswered_question(
    db: Session, session_id: int
) -> Optional[DiagnosticQuestion]:
    answered_ids = {
        row[0]
        for row in db.query(DiagnosticAnswer.question_id)
        .filter(DiagnosticAnswer.session_id == session_id)
        .all()
    }
    query = db.query(DiagnosticQuestion).filter(
        DiagnosticQuestion.session_id == session_id
    )
    if answered_ids:
        query = query.filter(~DiagnosticQuestion.id.in_(answered_ids))
    return query.order_by(DiagnosticQuestion.order_index.asc()).first()


def _grade_answer(
    db: Session, question: DiagnosticQuestion, answer_text: Optional[str], selected_option: Optional[str]
) -> tuple[Optional[bool], bool, Optional[float]]:
    if question.question_type in ("multiple_choice", "true_false"):
        if selected_option is None:
            return None, False, None
        correct = (question.correct_answer or "").strip()
        is_correct = selected_option.strip() == correct
        return is_correct, False, 1.0 if is_correct else 0.0
    if question.question_type == "numerical":
        if answer_text is None:
            return None, False, None
        try:
            student_val = float(answer_text.strip())
            correct_val = float((question.correct_answer or "").strip())
        except (ValueError, TypeError):
            return False, False, 0.0
        is_correct = _numeric_close(student_val, correct_val)
        return is_correct, False, 1.0 if is_correct else 0.0
    score = _score_short_answer(answer_text or "", question)
    is_correct, is_partial = _map_score_to_outcome(score)
    return is_correct, is_partial, score


def _update_concept_mastery(
    db: Session, user_id: int, concept_id: int, score: Optional[float]
) -> None:
    mastery = (
        db.query(StudentConceptMastery)
        .filter(StudentConceptMastery.user_id == user_id, StudentConceptMastery.concept_id == concept_id)
        .first()
    )
    if mastery is None:
        mastery = StudentConceptMastery(
            user_id=user_id,
            concept_id=concept_id,
            estimated_mastery=0.0,
            confidence=0.0,
            evidence_count=0,
            mastery_state="not_started",
        )
        db.add(mastery)
        db.flush()
    signal = 0.5 if score is None else score
    mastery.estimated_mastery = max(
        0.0, min(1.0, mastery.estimated_mastery + 0.25 * (signal - mastery.estimated_mastery))
    )
    mastery.evidence_count += 1
    mastery.confidence = min(1.0, mastery.evidence_count / 10.0)
    if mastery.estimated_mastery >= MASTERY_THRESHOLD:
        mastery.mastery_state = "mastered"
    elif mastery.estimated_mastery >= 0.4:
        mastery.mastery_state = "learning"
    elif mastery.evidence_count > 0:
        mastery.mastery_state = "introduced"
    else:
        mastery.mastery_state = "not_started"
    mastery.last_interaction_at = datetime.now(timezone.utc)
    db.add(mastery)


def _finish(db: Session, session: DiagnosticSession) -> DiagnosticNext:
    concepts = domain_service.list_concepts(db, domain_id=session.domain_id)
    states = _concept_states(db, session, concepts)
    prereq_map = _prerequisite_map(db, concepts)

    mastered = [s for s in states.values() if s.state == "mastered"]
    failed = [s for s in states.values() if s.state == "failed"]
    partial = [s for s in states.values() if s.state == "partial"]

    order = {b: i for i, b in enumerate(DIFFICULTY_ORDER)}
    level = "beginner"
    for band in ("advanced", "intermediate", "beginner"):
        if any(s.difficulty == band for s in mastered):
            level = band
            break

    strengths = [s.concept_label for s in mastered]
    weaknesses = [s.concept_label for s in failed]
    concept_by_key = {c.key: c for c in concepts}
    missing_prerequisites: list[str] = []
    for s in failed:
        concept = concept_by_key.get(s.concept_key)
        if concept is None:
            continue
        for p in prereq_map.get(concept.id, []):
            p_state = states.get(p.id)
            if p_state is None or p_state.state != "mastered":
                missing_prerequisites.append(p.label)
    missing_prerequisites = sorted(set(missing_prerequisites))
    misconceptions = [s.concept_label for s in partial]
    concept_levels = {s.concept_key: s.state for s in states.values()}
    confidence = min(1.0, len(states) / max(1, len(concepts)))

    result = DiagnosticResult(
        session_id=session.id,
        user_id=session.user_id,
        domain_id=session.domain_id,
        level=level,
        confidence=confidence,
        strengths=strengths,
        weaknesses=weaknesses,
        misconceptions=misconceptions,
        missing_prerequisites=missing_prerequisites,
        concept_levels=concept_levels,
        profile_snapshot={
            "educational_background": session.session_data.get("educational_background")
            if session.session_data else None,
            "self_assessment": session.session_data.get("self_assessment")
            if session.session_data else None,
            "assessed_count": len(states),
        },
    )
    db.add(result)

    profile = db.query(StudentProfile).filter(StudentProfile.user_id == session.user_id).first()
    snapshot = {
        "diagnosed_domain": session.domain_id,
        "diagnosed_level": level,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_prerequisites": missing_prerequisites,
        "misconceptions": misconceptions,
    }
    if profile is None:
        profile = StudentProfile(
            user_id=session.user_id,
            learning_goals=None,
            academic_interests=None,
            subjects=None,
        )
        db.add(profile)
        db.flush()
    profile.long_term_objectives = (
        (profile.long_term_objectives or "") + "\nDIAGNOSTIC: " + str(snapshot)
    )
    db.add(profile)

    db.commit()
    db.refresh(result)

    return DiagnosticNext(
        session_id=session.id,
        status=DiagnosticStatus.COMPLETED,
        completed=True,
        result={
            "level": result.level,
            "confidence": result.confidence,
            "strengths": result.strengths or [],
            "weaknesses": result.weaknesses or [],
            "misconceptions": result.misconceptions or [],
            "missing_prerequisites": result.missing_prerequisites or [],
            "concept_levels": result.concept_levels or {},
            "assessed_count": len(states),
        },
        message="Diagnostic complete. Your level has been assessed.",
    )


def get_diagnostic_result(db: Session, session_id: int) -> Optional[dict]:
    result = (
        db.query(DiagnosticResult).filter(DiagnosticResult.session_id == session_id).first()
    )
    if result is not None:
        return {
            "level": result.level,
            "confidence": result.confidence,
            "strengths": result.strengths or [],
            "weaknesses": result.weaknesses or [],
            "misconceptions": result.misconceptions or [],
            "missing_prerequisites": result.missing_prerequisites or [],
            "concept_levels": result.concept_levels or {},
            "assessed_count": len(result.concept_levels or {}),
        }
    session = db.query(DiagnosticSession).filter(DiagnosticSession.id == session_id).first()
    if session is None:
        return None
    if session.status != DiagnosticStatus.COMPLETED:
        return {"status": session.status}
    return _finish(db, session).result
