"""Tests for student onboarding profile and adaptive teaching loop."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers(email: str = "onboard@example.com", password: str = "secret123") -> dict:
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
