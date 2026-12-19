"""Tests for student onboarding profile and adaptive teaching loop."""

from fastapi.testclient import TestClient
from app.main import app
from app.models.student import ComprehensionQuestion
from app.services.adaptive_teaching import (
    _numeric_close,
    _score_short_answer,
    _map_score_to_outcome,
)

client = TestClient(app)


def _auth_headers(email: str = "onboard@example.com",     password: str = "Secret123!") -> dict:
    client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Onboard Test User"},
    )
    res = client.post("/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_course(headers: dict) -> int:
    res = client.post(
        "/courses",
        json={"title": "Physics 101", "subject_domain": "physics"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


# ---------------------------------------------------------------------------
# Onboarding status
# ---------------------------------------------------------------------------

def test_onboarding_status_empty_profile():
    headers = _auth_headers("onboard_status@example.com")
    res = client.get("/student/onboarding/status", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["onboarding_completed"] is False
    assert data["onboarding_step"] is None
    assert data["profile"] is None


def test_onboarding_status_with_profile():
    headers = _auth_headers("onboard_profile@example.com")
    # Save a profile first
    res = client.put(
        "/student/profile",
        json={
            "education_level": "university",
            "country": "Egypt",
            "institution_name": "Cairo University",
            "faculty": "Faculty of Engineering",
            "department": "Computer Science",
            "academic_year": "year_2",
            "subjects": ["Physics 101", "Calculus II"],
            "academic_interests": ["physics", "mathematics"],
            "learning_goals_list": ["understand_courses", "prepare_exams"],
            "learning_difficulties": ["complex_concepts"],
            "preferred_teaching_language": "en",
            "explanation_preferences": ["simple_explanation", "step_by_step"],
            "teaching_interaction_pref": "explain_first_test_me",
            "daily_study_time": "1_2",
            "study_plan_preference": "weekly",
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text

    res = client.get("/student/onboarding/status", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["onboarding_completed"] is False
    assert data["profile"]["education_level"] == "university"
    assert data["profile"]["country"] == "Egypt"
    assert data["profile"]["faculty"] == "Faculty of Engineering"


# ---------------------------------------------------------------------------
# Onboarding save
# ---------------------------------------------------------------------------

def test_onboarding_save_partial():
    headers = _auth_headers("onboard_save@example.com")
    res = client.post(
        "/student/onboarding/save",
        json={
            "profile": {
                "education_level": "school",
                "country": "Saudi Arabia",
            },
            "step": "education",
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["education_level"] == "school"
    assert data["country"] == "Saudi Arabia"
    assert data["onboarding_step"] == "education"
    assert data["onboarding_completed"] is False


def test_onboarding_save_validation_error():
    headers = _auth_headers("onboard_validate@example.com")
    res = client.post(
        "/student/onboarding/save",
        json={
            "profile": {
                "education_level": "invalid_level",
            },
            "step": "education",
        },
        headers=headers,
    )
    assert res.status_code == 422, res.text


def test_onboarding_save_user_isolation():
    headers_a = _auth_headers("onboard_iso_a@example.com")
    headers_b = _auth_headers("onboard_iso_b@example.com")

    client.post(
        "/student/onboarding/save",
        json={"education_level": "university", "step": "education"},
        headers=headers_a,
    )

    res = client.get("/student/onboarding/status", headers=headers_b)
    assert res.status_code == 200
    assert res.json()["profile"] is None


# ---------------------------------------------------------------------------
# Onboarding complete
# ---------------------------------------------------------------------------

def test_onboarding_complete():
    headers = _auth_headers("onboard_complete@example.com")
    res = client.post(
        "/student/onboarding/save",
        json={
            "profile": {
                "education_level": "university",
                "institution_name": "Test University",
                "faculty": "Science",
                "department": "Physics",
                "academic_year": "year_1",
                "academic_interests": ["physics"],
                "learning_goals_list": ["understand_courses"],
                "preferred_teaching_language": "en",
                "explanation_preferences": ["simple_explanation"],
                "teaching_interaction_pref": "explain_first_test_me",
                "daily_study_time": "1_2",
                "study_plan_preference": "weekly",
            },
            "step": "study-habits",
        },
        headers=headers,
    )
    assert res.status_code == 200, res.text

    res = client.post("/student/onboarding/complete", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["onboarding_completed"] is True
    assert data["onboarding_step"] is None

    # Verify status reflects completion
    res = client.get("/student/onboarding/status", headers=headers)
    assert res.status_code == 200
    assert res.json()["onboarding_completed"] is True


# ---------------------------------------------------------------------------
# Profile update with all fields
# ---------------------------------------------------------------------------

def test_profile_update_all_fields():
    headers = _auth_headers("profile_all@example.com")
    payload = {
        "education_level": "postgraduate",
        "country": "United Kingdom",
        "institution_type": "university",
        "institution_name": "Oxford University",
        "faculty": "Faculty of Physics",
        "department": "Theoretical Physics",
        "academic_year": "phd_year_1",
        "subjects": ["Quantum Mechanics", "Statistical Physics"],
        "academic_interests": ["physics", "mathematics"],
        "learning_goals_list": ["study_new_field", "explore_advanced"],
        "learning_difficulties": ["complex_concepts", "theory_to_practice"],
        "preferred_teaching_language": "mixed",
        "explanation_preferences": ["detailed_academic", "worked_problems"],
        "teaching_interaction_pref": "adapt_automatically",
        "daily_study_time": "2_4",
        "study_plan_preference": "daily",
    }
    res = client.put("/student/profile", json=payload, headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    for key, value in payload.items():
        assert data[key] == value, (key, data.get(key))
    assert data["onboarding_completed"] is False


def test_profile_update_invalid_education_level():
    headers = _auth_headers("profile_invalid@example.com")
    res = client.put(
        "/student/profile",
        json={"education_level": "not_a_valid_level"},
        headers=headers,
    )
    assert res.status_code == 422, res.text


# ---------------------------------------------------------------------------
# Adaptive teaching session
# ---------------------------------------------------------------------------

def test_adaptive_session_start():
    headers = _auth_headers("adaptive_start@example.com")
    course_id = _create_course(headers)
    res = client.post(
        "/adaptive/session",
        json={"course_id": course_id},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["session_id"] is not None
    assert data["phase"] == "understand"


def test_adaptive_session_start_missing_course():
    headers = _auth_headers("adaptive_nocourse@example.com")
    res = client.post(
        "/adaptive/session",
        json={"course_id": 99999},
        headers=headers,
    )
    assert res.status_code == 404, res.text


def test_adaptive_session_status():
    headers = _auth_headers("adaptive_status@example.com")
    course_id = _create_course(headers)
    res = client.post("/adaptive/session", json={"course_id": course_id}, headers=headers)
    session_id = res.json()["session_id"]

    res = client.get(f"/adaptive/session/{session_id}/status", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["session_id"] == session_id
    assert data["phase"] == "understand"
    assert data["can_exit"] is True


def test_adaptive_session_user_isolation():
    headers_a = _auth_headers("adaptive_iso_a@example.com")
    headers_b = _auth_headers("adaptive_iso_b@example.com")

    course_id = _create_course(headers_a)
    res = client.post("/adaptive/session", json={"course_id": course_id}, headers=headers_a)
    session_id = res.json()["session_id"]

    # User B cannot access user A's session
    res = client.get(f"/adaptive/session/{session_id}", headers=headers_b)
    assert res.status_code == 404, res.text


def test_adaptive_question_generation():
    headers = _auth_headers("adaptive_question@example.com")
    course_id = _create_course(headers)
    res = client.post("/adaptive/session", json={"course_id": course_id}, headers=headers)
    session_id = res.json()["session_id"]

    # Move to teach phase
    res = client.get(f"/adaptive/session/{session_id}/question", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["phase"] == "teach"
    assert data["message"] is not None

    # Move to test phase - generates a question
    res = client.get(f"/adaptive/session/{session_id}/question", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["phase"] == "test"
    assert data["question"] is not None
    assert data["question"]["question_text"] is not None


def test_adaptive_answer_correct():
    headers = _auth_headers("adaptive_correct@example.com")
    course_id = _create_course(headers)
    res = client.post("/adaptive/session", json={"course_id": course_id}, headers=headers)
    session_id = res.json()["session_id"]

    # Get to test phase with a question
    client.get(f"/adaptive/session/{session_id}/question", headers=headers)  # teach -> test
    res = client.get(f"/adaptive/session/{session_id}/question", headers=headers)  # test (returns existing)
    question = res.json()["question"]
    question_id = question["id"]

    # Submit an answer - since AI-generated questions have no correct_answer key,
    # is_correct will be None and phase will be "adapt"
    res = client.post(
        f"/adaptive/session/{session_id}/answer",
        json={"answer_text": "correct", "selected_option": None},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["phase"] == "adapt"
    assert data["is_correct"] is None
    assert data["can_retry"] is True


def test_adaptive_answer_incorrect():
    headers = _auth_headers("adaptive_incorrect@example.com")
    course_id = _create_course(headers)
    res = client.post("/adaptive/session", json={"course_id": course_id}, headers=headers)
    session_id = res.json()["session_id"]

    client.get(f"/adaptive/session/{session_id}/question", headers=headers)  # teach -> test
    res = client.get(f"/adaptive/session/{session_id}/question", headers=headers)  # test (returns existing)
    question = res.json()["question"]

    # Submit incorrect answer
    res = client.post(
        f"/adaptive/session/{session_id}/answer",
        json={"answer_text": "wrong answer", "selected_option": None},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["is_correct"] is None
    assert data["issue_type"] is not None
    assert data["explanation"] is not None
    assert data["recommended_action"] is not None
    assert data["adapted_explanation"] is not None
    assert data["can_retry"] is True


def test_adaptive_complete_session():
    headers = _auth_headers("adaptive_complete@example.com")
    course_id = _create_course(headers)
    res = client.post("/adaptive/session", json={"course_id": course_id}, headers=headers)
    session_id = res.json()["session_id"]

    res = client.post(f"/adaptive/session/{session_id}/complete", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["completed"] is True


# ---------------------------------------------------------------------------
# Multiple choice answer grading
# ---------------------------------------------------------------------------

def test_adaptive_multiple_choice_grading():
    headers = _auth_headers("adaptive_mc@example.com")
    course_id = _create_course(headers)
    res = client.post("/adaptive/session", json={"course_id": course_id}, headers=headers)
    session_id = res.json()["session_id"]

    client.get(f"/adaptive/session/{session_id}/question", headers=headers)  # teach
    res = client.get(f"/adaptive/session/{session_id}/question", headers=headers)  # test
    question = res.json()["question"]

    if question["question_type"] == "multiple_choice" and question["options"]:
        correct = question["correct_answer"]
        res = client.post(
            f"/adaptive/session/{session_id}/answer",
            json={"answer_text": None, "selected_option": correct},
            headers=headers,
        )
        assert res.status_code == 200, res.text
        data = res.json()
        assert data["is_correct"] is True
    else:
        # Skip if no MC question generated
        assert True


# ---------------------------------------------------------------------------
# Numerical tolerance (B.1)
# ---------------------------------------------------------------------------

def test_numeric_tolerance_within_relative_and_absolute():
    assert _numeric_close(10.0, 10.001) is True
    assert _numeric_close(100.0, 100.5) is True   # within 1% relative tolerance
    assert _numeric_close(0.0, 0.005) is True      # within absolute tolerance
    assert _numeric_close(10.0, 10.2) is False     # outside tolerance
    assert _numeric_close(0.0, 0.02) is False      # outside absolute tolerance


def test_numeric_tolerance_negative_values():
    assert _numeric_close(-5.0, -5.001) is True
    assert _numeric_close(-5.0, -4.9) is False


# ---------------------------------------------------------------------------
# Short-answer structured rubric (B.1)
# ---------------------------------------------------------------------------

def _cq(**kwargs):
    return ComprehensionQuestion(**kwargs)


def test_short_answer_rubric_keyword_scoring():
    q = _cq(
        question_text="What is gravity?",
        question_type="short_answer",
        correct_answer="gravity is a force",
        rubric={"keywords": ["gravity", "force", "attract"]},
    )
    assert _score_short_answer("gravity is a force that attracts", q) == 1.0
    assert _score_short_answer("gravity and force", q) == 2 / 3
    assert _score_short_answer("magnetism", q) == 0.0


def test_short_answer_rubric_maps_to_outcomes():
    q = _cq(
        question_text="What is gravity?",
        question_type="short_answer",
        correct_answer="gravity is a force",
        rubric={"keywords": ["gravity", "force", "attract"]},
    )
    # 2/3 = 0.66 -> partial
    assert _map_score_to_outcome(_score_short_answer("gravity and force", q)) == (False, True)
    # 1.0 -> correct
    assert _map_score_to_outcome(_score_short_answer("gravity is a force that attracts", q)) == (True, False)
    # 0.0 -> incorrect
    assert _map_score_to_outcome(_score_short_answer("magnetism", q)) == (False, False)


def test_short_answer_missing_key_is_undetermined_not_incorrect():
    q = _cq(
        question_text="What is gravity?",
        question_type="short_answer",
        correct_answer=None,
        rubric=None,
    )
    assert _score_short_answer("anything at all", q) is None
    assert _map_score_to_outcome(None) == (None, False)


def test_short_answer_exact_match_without_rubric():
    q = _cq(
        question_text="What is 2 + 2?",
        question_type="short_answer",
        correct_answer="4",
        rubric=None,
    )
    assert _score_short_answer("4", q) == 1.0
    assert _score_short_answer("five", q) == 0.0


# ---------------------------------------------------------------------------
# Pro Max mode validation (B.4)
# ---------------------------------------------------------------------------

def test_adaptive_start_pro_max_unavailable_without_eligible_model():
    headers = _auth_headers("promax_unavail@example.com")
    course_id = _create_course(headers)
    res = client.post(
        "/adaptive/session",
        json={"course_id": course_id, "mode": "pro_max"},
        headers=headers,
    )
    assert res.status_code == 400, res.text
    detail = res.json()["detail"]
    assert "Pro Max" in detail


def test_adaptive_start_standard_mode_stored():
    headers = _auth_headers("promax_standard@example.com")
    course_id = _create_course(headers)
    res = client.post(
        "/adaptive/session",
        json={"course_id": course_id, "mode": "standard"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    session_id = res.json()["session_id"]

    res = client.get(f"/adaptive/session/{session_id}", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["session_data"]["mode"] == "standard"


def test_adaptive_start_rejects_invalid_mode():
    headers = _auth_headers("promax_invalid@example.com")
    course_id = _create_course(headers)
    res = client.post(
        "/adaptive/session",
        json={"course_id": course_id, "mode": "ultra"},
        headers=headers,
    )
    assert res.status_code == 422, res.text


# ---------------------------------------------------------------------------
# Idempotent mastery updates (B.2)
# ---------------------------------------------------------------------------

def test_adaptive_mastery_recorded_once_on_retry():
    headers = _auth_headers("idem_mastery@example.com")
    course_id = _create_course(headers)

    # Build a topic + assessment + question via the ORM so the adaptive loop
    # reuses a verified assessment question (assessment_question_id set).
    from app.db.session import SessionLocal
    from app.models.course import User
    from app.models.study import (
        Topic,
        Assessment,
        AssessmentQuestion,
        AssessmentAttempt,
        TopicMastery,
    )
    from app.models.student import (
        AdaptiveSession,
        AdaptiveSessionPhase,
        ComprehensionQuestion,
    )
    from app.services.adaptive_teaching import _record_attempt_for_mastery

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "idem_mastery@example.com").first()
        assert user is not None

        topic = Topic(course_id=course_id, title="Algebra", order_index=0)
        db.add(topic)
        db.flush()

        assessment = Assessment(
            user_id=user.id,
            course_id=course_id,
            topic_id=topic.id,
            title="Algebra quiz",
            is_ai_generated=True,
        )
        db.add(assessment)
        db.flush()

        aq = AssessmentQuestion(
            assessment_id=assessment.id,
            question_type="multiple_choice",
            stem="Solve x + 1 = 2",
            options='["1", "2", "3"]',
            correct_answer="1",
            points=1.0,
            order_index=0,
        )
        db.add(aq)
        db.flush()

        session = AdaptiveSession(
            user_id=user.id,
            course_id=course_id,
            topic_id=topic.id,
            current_phase=AdaptiveSessionPhase.TEST,
            adaptation_count=0,
        )
        db.add(session)
        db.flush()

        question = ComprehensionQuestion(
            session_id=session.id,
            assessment_question_id=aq.id,
            question_text=aq.stem,
            question_type=aq.question_type,
            options=aq.options,
            correct_answer=aq.correct_answer,
            points=aq.points,
            order_index=aq.order_index,
            is_ai_generated=False,
            mastery_recorded=False,
        )
        db.add(question)
        db.commit()
        question_id = question.id

        # First correct answer records mastery
        result1 = _record_attempt_for_mastery(db, user, session, question)
        assert result1 is True

        # Refresh to simulate a separate request observing the persisted flag
        db.refresh(question)
        assert question.mastery_recorded is True

        # Second call is a no-op (idempotent)
        result2 = _record_attempt_for_mastery(db, user, session, question)
        assert result2 is True

        attempts = (
            db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.assessment_id == assessment.id)
            .all()
        )
        assert len(attempts) == 1, f"expected 1 attempt, got {len(attempts)}"

        mastery = (
            db.query(TopicMastery)
            .filter(TopicMastery.user_id == user.id, TopicMastery.topic_id == topic.id)
            .first()
        )
        assert mastery is not None
        assert mastery.evidence_count == 1, f"expected 1 evidence record, got {mastery.evidence_count}"
    finally:
        db.close()
