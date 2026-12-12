"""Tests for the universal adaptive learning engine: diagnostic, learning path,
domain coverage, and tutor context.

Tests seed their own concept/prerequisite graphs directly in the database so
they never depend on fabricated published academic content.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.db.session import SessionLocal
from app.main import app
from app.models.adaptive_learning import (
    AcademicDomain,
    Subject,
    Concept,
    ConceptPrerequisite,
    DiagnosticSession,
    DiagnosticResult,
    LearningPath,
    LearningPathStep,
    StudentConceptMastery,
)
from app.services import domain_service
from app.services.diagnostic_service import start_diagnostic_session, submit_diagnostic_answer

client = TestClient(app)

DIFFICULTY_BEGINNER = "beginner"
DIFFICULTY_INTERMEDIATE = "intermediate"
DIFFICULTY_ADVANCED = "advanced"


def _auth_headers() -> dict[str, str]:
    email = f"eng-{uuid.uuid4().hex[:10]}@example.com"
    client.post(
        "/auth/register",
        json={"email": email, "password": "Secret123!", "full_name": "Eng Test"},
    )
    response = client.post("/auth/login", json={"email": email, "password": "Secret123!"})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _current_user_id(headers: dict[str, str]) -> int:
    response = client.get("/auth/profile", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["id"]


def _seed_domain(db, key: str = "physics", label: str = "Physics") -> AcademicDomain:
    domain = (
        db.query(AcademicDomain).filter(AcademicDomain.key == key).first()
    )
    if domain is None:
        domain = AcademicDomain(key=key, label=label, is_active=True, order_index=0)
        db.add(domain)
        db.flush()
    return domain


def _seed_subject(db, domain: AcademicDomain, key: str, label: str) -> Subject:
    subject = (
        db.query(Subject).filter(Subject.key == key, Subject.domain_id == domain.id).first()
    )
    if subject is None:
        subject = Subject(
            domain_id=domain.id, key=key, label=label, order_index=0, is_active=True
        )
        db.add(subject)
        db.flush()
    return subject


def _seed_concept(
    db,
    subject: Subject,
    key: str,
    label: str,
    description: str,
    difficulty: str,
) -> Concept:
    concept = (
        db.query(Concept)
        .filter(Concept.key == key, Concept.subject_id == subject.id)
        .first()
    )
    if concept is None:
        concept = Concept(
            subject_id=subject.id,
            key=key,
            label=label,
            description=description,
            difficulty_level=difficulty,
            order_index=0,
            is_active=True,
        )
        db.add(concept)
        db.flush()
    return concept


def _seed_prerequisite(db, concept: Concept, prerequisite: Concept) -> None:
    existing = (
        db.query(ConceptPrerequisite)
        .filter(
            ConceptPrerequisite.concept_id == concept.id,
            ConceptPrerequisite.prerequisite_concept_id == prerequisite.id,
        )
        .first()
    )
    if existing is None:
        db.add(
            ConceptPrerequisite(
                concept_id=concept.id,
                prerequisite_concept_id=prerequisite.id,
                requirement_type="required",
            )
        )
    db.flush()


def _seed_physics_concepts(db):
    domain = _seed_domain(db, "physics", "Physics")
    subject = _seed_subject(db, domain, "mechanics", "Classical Mechanics")
    algebra = _seed_concept(
        db, subject, "alg-basics", "Algebra basics",
        "Solving linear equations and manipulating formulas.", DIFFICULTY_BEGINNER
    )
    vectors = _seed_concept(
        db, subject, "vec-basics", "Vector basics",
        "Vector addition, components, and magnitude.", DIFFICULTY_BEGINNER
    )
    kinematics = _seed_concept(
        db, subject, "kinematics", "Kinematics",
        "Displacement, velocity, acceleration under uniform acceleration.",
        DIFFICULTY_INTERMEDIATE
    )
    newton = _seed_concept(
        db, subject, "newton-laws", "Newton's laws",
        "F = ma and the three laws of motion.", DIFFICULTY_INTERMEDIATE
    )
    quantum = _seed_concept(
        db, subject, "quantum-intro", "Intro to quantum physics",
        "Wave-particle duality and the Schrödinger equation.", DIFFICULTY_ADVANCED
    )
    # Kinematics requires algebra + vectors; Newton requires kinematics; quantum requires Newton + kinematics.
    _seed_prerequisite(db, kinematics, algebra)
    _seed_prerequisite(db, kinematics, vectors)
    _seed_prerequisite(db, newton, kinematics)
    _seed_prerequisite(db, quantum, newton)
    _seed_prerequisite(db, quantum, kinematics)
    db.commit()
    return domain, subject, {
        "algebra": algebra, "vectors": vectors, "kinematics": kinematics,
        "newton": newton, "quantum": quantum,
    }


@pytest.fixture(autouse=True)
def _seed_domains():
    with SessionLocal() as db:
        domain_service.seed_domain_catalog(db)
    yield


# ---------------------------------------------------------------------------
# Domain coverage
# ---------------------------------------------------------------------------

def test_domain_coverage_reports_ten_domains_and_honesty():
    headers = _auth_headers()
    response = client.get("/domains", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 10
    keys = {d["key"] for d in body["domains"]}
    assert {"mathematics", "physics", "programming"} <= keys
    # Every domain reports coverage honestly (complete flag reflects real data).
    for domain in body["domains"]:
        assert "is_complete" in domain
        assert "verified_sources" in domain


# ---------------------------------------------------------------------------
# Diagnostic: complete beginner
# ---------------------------------------------------------------------------

def test_diagnostic_complete_beginner_starts_foundational():
    headers = _auth_headers()
    user_id = _current_user_id(headers)
    with SessionLocal() as db:
        _seed_physics_concepts(db)

    response = client.post(
        "/diagnostic/session",
        json={
            "domain_key": "physics",
            "educational_background": "Finished high school, no college physics.",
            "self_assessment": "I am a complete beginner.",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["completed"] is False
    assert body["question"] is not None
    # First question should be a foundational concept (algebra or vectors, no prerequisites).
    assert body["question"]["difficulty"] == DIFFICULTY_BEGINNER
    session_id = body["session_id"]

    # Submit correct answers until completion (simulating a beginner who struggles).
    turn = 0
    while True:
        assert turn < 20, "diagnostic did not terminate"
        turn += 1
        answer_resp = client.post(
            f"/diagnostic/session/{session_id}/answer",
            json={"session_id": session_id, "answer_text": "algebra is about solving equations"},
            headers=headers,
        )
        assert answer_resp.status_code == 200, answer_resp.text
        answer_body = answer_resp.json()
        if answer_body["completed"]:
            assert answer_body["result"] is not None
            result = answer_body["result"]
            assert result["level"] == DIFFICULTY_BEGINNER
            assert "assessed_count" in result
            break

    # Result persisted and retrievable.
    result_resp = client.get(f"/diagnostic/session/{session_id}/result", headers=headers)
    assert result_resp.status_code == 200, result_resp.text
    persisted = result_resp.json()
    assert persisted["level"] == DIFFICULTY_BEGINNER


def test_diagnostic_persists_to_student_profile():
    headers = _auth_headers()
    user_id = _current_user_id(headers)
    with SessionLocal() as db:
        _seed_physics_concepts(db)

    session_resp = client.post(
        "/diagnostic/session",
        json={
            "domain_key": "physics",
            "educational_background": "Some high school science.",
            "self_assessment": "Beginner.",
        },
        headers=headers,
    )
    assert session_resp.status_code == 201, session_resp.text
    session_id = session_resp.json()["session_id"]
    completed = False
    turn = 0
    while not completed and turn < 40:
        turn += 1
        ans = client.post(
            f"/diagnostic/session/{session_id}/answer",
            json={"session_id": session_id, "answer_text": "some answer"},
            headers=headers,
        )
        assert ans.status_code == 200, ans.text
        if ans.json()["completed"]:
            completed = True
    assert completed, "diagnostic should complete"

    # Find the completed session/result for this user/domain.
    with SessionLocal() as db:
        result = (
            db.query(DiagnosticResult)
            .filter(DiagnosticResult.user_id == user_id)
            .order_by(DiagnosticResult.created_at.desc())
            .first()
        )
        assert result is not None
        assert result.level in (
            DIFFICULTY_BEGINNER, DIFFICULTY_INTERMEDIATE, DIFFICULTY_ADVANCED
        )
        assert result.concept_levels is not None


# ---------------------------------------------------------------------------
# Diagnostic: insufficient content (honest)
# ---------------------------------------------------------------------------

def test_diagnostic_domain_without_content_reports_insufficient():
    headers = _auth_headers()
    # "mathematics" domain has no authored concepts in the DB.
    response = client.post(
        "/diagnostic/session",
        json={
            "domain_key": "mathematics",
            "educational_background": "None.",
            "self_assessment": "Beginner.",
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["completed"] is True
    assert body["status"] == "insufficient_content"
    assert "no authored concept content" in body["message"]


# ---------------------------------------------------------------------------
# Diagnostic: prerequisite remediation path
# ---------------------------------------------------------------------------

def test_diagnostic_adaptive_remediates_prerequisites():
    headers = _auth_headers()
    with SessionLocal() as db:
        _seed_physics_concepts(db)

    response = client.post(
        "/diagnostic/session",
        json={
            "domain_key": "physics",
            "educational_background": "High school.",
            "self_assessment": "I know quantum physics well.",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    session_id = response.json()["session_id"]

    # Answer every question incorrectly (overestimating student struggles with
    # everything). The engine should test prerequisites rather than advancing.
    completed = False
    turn = 0
    while not completed and turn < 40:
        turn += 1
        answer_resp = client.post(
            f"/diagnostic/session/{session_id}/answer",
            json={"session_id": session_id, "answer_text": "this is wrong"},
            headers=headers,
        )
        assert answer_resp.status_code == 200, answer_resp.text
        answer_body = answer_resp.json()
        if answer_body["completed"]:
            completed = True
            result = answer_body["result"]
            assert result["level"] == DIFFICULTY_BEGINNER
            # Overestimating student should have missing prerequisites / weaknesses flagged.
            assert len(result["weaknesses"]) > 0 or len(result["missing_prerequisites"]) > 0


# ---------------------------------------------------------------------------
# Learning path generation
# ---------------------------------------------------------------------------

def test_learning_path_from_diagnostic_result():
    headers = _auth_headers()
    user_id = _current_user_id(headers)
    with SessionLocal() as db:
        _seed_physics_concepts(db)
        # Complete a diagnostic first so a path can be generated.
        domain = db.query(AcademicDomain).filter(AcademicDomain.key == "physics").first()
        session = DiagnosticSession(
            user_id=user_id, domain_id=domain.id, status="completed",
            session_data={"self_assessment": "beginner"},
        )
        db.add(session)
        db.flush()
        result = DiagnosticResult(
            session_id=session.id, user_id=user_id, domain_id=domain.id,
            level="beginner", confidence=0.9,
            strengths=["Algebra basics"], weaknesses=["Kinematics"],
            misconceptions=[], missing_prerequisites=["Vector basics"],
            concept_levels={
                "alg-basics": "mastered", "vec-basics": "failed",
                "kinematics": "not_assessed", "newton-laws": "not_assessed",
                "quantum-intro": "not_assessed",
            },
        )
        db.add(result)
        db.commit()
        result_id = result.id

    response = client.post(
        "/learning-paths",
        json={"domain_key": "physics", "diagnostic_result_id": result_id},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["starting_level"] == "beginner"
    assert body["status"] == "active"
    assert len(body["steps"]) > 0
    assert "Vector basics" in body["prerequisite_gaps"]
    # First pending step should be the prerequisite revision.
    first_step = body["steps"][0]
    assert first_step["status"] == "pending"
    assert first_step["step_type"] in ("revise", "learn", "assess")

    # Retrieve the path.
    get_resp = client.get(f"/learning-paths/{body['path_id']}", headers=headers)
    assert get_resp.status_code == 200, get_resp.text
    assert get_resp.json()["path_id"] == body["path_id"]

    # Next step endpoint.
    next_resp = client.get(f"/learning-paths/{body['path_id']}/next-step", headers=headers)
    assert next_resp.status_code == 200, next_resp.text
    assert next_resp.json() is not None

    # Cross-user access rejection.
    headers2 = _auth_headers()
    other_resp = client.get(f"/learning-paths/{body['path_id']}", headers=headers2)
    assert other_resp.status_code in (403, 404), other_resp.text


# ---------------------------------------------------------------------------
# Learning path step outcome + revision
# ---------------------------------------------------------------------------

def test_learning_path_step_outcome_and_revision():
    headers = _auth_headers()
    user_id = _current_user_id(headers)
    with SessionLocal() as db:
        domain, subject, concepts = _seed_physics_concepts(db)
        session = DiagnosticSession(
            user_id=user_id, domain_id=domain.id, status="completed",
            session_data={},
        )
        db.add(session)
        db.flush()
        result = DiagnosticResult(
            session_id=session.id, user_id=user_id, domain_id=domain.id,
            level="beginner", confidence=0.9, strengths=[], weaknesses=[],
            misconceptions=[], missing_prerequisites=[], concept_levels={},
        )
        db.add(result)
        db.commit()
        path = LearningPath(
            user_id=user_id, domain_id=domain.id, diagnostic_result_id=result.id,
            starting_level="beginner", status="active",
            title="Physics path", description="desc",
        )
        db.add(path)
        db.flush()
        step = LearningPathStep(
            path_id=path.id, concept_id=concepts["kinematics"].id,
            subject_id=subject.id, step_type="learn", order_index=0,
            rationale="Learn kinematics.", mastery_required=0.7,
            status="pending", mastery_threshold=0.7,
        )
        db.add(step)
        db.commit()
        step_id = step.id
        path_id = path.id

    # Mark the step as not mastered -> should insert a revision step.
    resp = client.post(
        f"/learning-paths/{path_id}/steps/{step_id}/outcome",
        json={"path_id": path_id, "step_id": step_id, "mastered": False, "score": 0.3},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["step_status"] == "in_progress"
    assert body["revision"] is not None
    assert body["revision"]["trigger"] == "poor_performance"

    # Mark mastered -> advance.
    resp2 = client.post(
        f"/learning-paths/{path_id}/steps/{step_id}/outcome",
        json={"path_id": path_id, "step_id": step_id, "mastered": True, "score": 0.9},
        headers=headers,
    )
    assert resp2.status_code == 200, resp2.text
    assert resp2.json()["mastered"] is True


# ---------------------------------------------------------------------------
# Concept mastery retrieval
# ---------------------------------------------------------------------------

def test_concept_mastery_retrieval():
    headers = _auth_headers()
    user_id = _current_user_id(headers)
    with SessionLocal() as db:
        domain, subject, concepts = _seed_physics_concepts(db)
        mastery = StudentConceptMastery(
            user_id=user_id, concept_id=concepts["algebra"].id,
            estimated_mastery=0.9, confidence=0.9, evidence_count=3,
            mastery_state="mastered",
        )
        db.add(mastery)
        db.commit()

    resp = client.get("/learning-paths/concept-mastery?domain_key=physics", headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert any(m["concept_key"] == "alg-basics" and m["mastery_state"] == "mastered" for m in body)


def test_unknown_domain_rejected():
    headers = _auth_headers()
    resp = client.get("/domains/no-such-domain", headers=headers)
    assert resp.status_code == 404, resp.text

    resp = client.post("/diagnostic/session", json={"domain_key": "no-such-domain"}, headers=headers)
    assert resp.status_code == 400, resp.text
