"""Tests for student intelligence: teaching preferences, memory, misconceptions,
adaptive mastery from evidence, and recommendations."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers(email: str = "intel@example.com",     password: str = "Secret123!") -> dict:
    client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Intel Test User"},
    )
    res = client.post("/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_course(headers: dict) -> int:
    res = client.post(
        "/courses",
        json={"title": "Intel Course", "subject_domain": "mathematics"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def _create_topic(headers: dict, course_id: int) -> int:
    res = client.post(
        f"/study/courses/{course_id}/topics",
        json={"title": "Algebra"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


# ---------------------------------------------------------------------------
# Teaching preferences
# ---------------------------------------------------------------------------

def test_teaching_preferences_save_and_retrieve():
    headers = _auth_headers("pref@example.com")
    payload = {
        "explanation_depth": "detailed",
        "teaching_style": "socratic_dialogue",
        "response_format": "worked_examples",
        "language": "mixed",
        "learning_pace": "slow_and_detailed",
        "difficulty": "intermediate",
        "teaching_interaction": "ask_questions_first",
    }
    res = client.put("/student/preferences", json=payload, headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    for key, value in payload.items():
        assert data[key] == value, (key, data.get(key))

    res = client.get("/student/preferences", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    for key, value in payload.items():
        assert data[key] == value, (key, data.get(key))
    assert data["id"] is not None
    assert data["user_id"] is not None


def test_teaching_preferences_reset():
    headers = _auth_headers("prefreset@example.com")
    client.put(
        "/student/preferences",
        json={"explanation_depth": "very_detailed", "language": "ar"},
        headers=headers,
    )
    res = client.post("/student/preferences/reset", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["explanation_depth"] == "standard"
    assert data["language"] == "en"
    assert data["teaching_style"] == "step_by_step"


def test_teaching_preferences_user_isolation():
    headers_a = _auth_headers("isola@example.com")
    headers_b = _auth_headers("isolb@example.com")
    client.put(
        "/student/preferences",
        json={"explanation_depth": "detailed"},
        headers=headers_a,
    )
    res = client.get("/student/preferences", headers=headers_b)
    assert res.status_code == 404


# ---------------------------------------------------------------------------
# Memory records
# ---------------------------------------------------------------------------

def test_memory_crud_and_isolation():
    headers = _auth_headers("mem@example.com")
    payload = {
        "scope": "long_term",
        "content": "Prefers worked examples before practice.",
        "source": "student_survey",
        "confidence": 0.9,
        "is_explicit": True,
    }
    res = client.post("/student/memory", json=payload, headers=headers)
    assert res.status_code == 201, res.text
    record = res.json()
    assert record["content"] == payload["content"]
    assert record["scope"] == "long_term"
    record_id = record["id"]

    res = client.get("/student/memory", headers=headers)
    assert res.status_code == 200, res.text
    assert any(r["id"] == record_id for r in res.json())

    # Update
    res = client.patch(
        f"/student/memory/{record_id}",
        json={"content": "Updated preference note."},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    assert res.json()["content"] == "Updated preference note."

    # Another user cannot see or delete it
    headers_b = _auth_headers("memb@example.com")
    res = client.get("/student/memory", headers=headers_b)
    assert res.status_code == 200
    assert all(r["id"] != record_id for r in res.json())
    res = client.delete(f"/student/memory/{record_id}", headers=headers_b)
    assert res.status_code == 404

    # Owner can delete
    res = client.delete(f"/student/memory/{record_id}", headers=headers)
    assert res.status_code == 204
    res = client.get("/student/memory", headers=headers)
    assert all(r["id"] != record_id for r in res.json())


# ---------------------------------------------------------------------------
# Misconceptions
# ---------------------------------------------------------------------------

def test_misconception_status_update():
    headers = _auth_headers("miscon@example.com")
    course_id = _create_course(headers)
    topic_id = _create_topic(headers, course_id)
    res = client.post(
        "/student/memory",
        json={"scope": "course", "course_id": course_id, "topic_id": topic_id,
              "content": "Repeated sign errors in algebra.", "is_explicit": False},
        headers=headers,
    )
    # Insert a misconception directly via the adaptive path is covered by
    # assessment tests; here we just verify the status transition API.
    res = client.post(
        "/student/misconceptions",
        json={
            "topic_id": topic_id,
            "course_id": course_id,
            "description": "Sign errors in algebra.",
            "confidence": 0.7,
            "status": "open",
        },
        headers=headers,
    )
    assert res.status_code == 201, res.text
    mid = res.json()["id"]

    res = client.patch(
        f"/student/misconceptions/{mid}/status",
        json={"status": "remediated"},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "remediated"
    assert res.json()["resolved_at"] is not None

    # Another user cannot update it
    headers_b = _auth_headers("misconb@example.com")
    res = client.patch(
        f"/student/misconceptions/{mid}/status",
        json={"status": "dismissed"},
        headers=headers_b,
    )
    assert res.status_code == 404


# ---------------------------------------------------------------------------
# Recommendations
# ---------------------------------------------------------------------------

def test_recommendations_endpoint():
    headers = _auth_headers("rec@example.com")
    res = client.get("/student/recommendations", headers=headers)
    assert res.status_code == 200, res.text
    assert isinstance(res.json(), list)


# ---------------------------------------------------------------------------
# Adaptive mastery from assessment evidence
# ---------------------------------------------------------------------------

def test_mastery_updated_from_assessment_evidence():
    headers = _auth_headers("mastery@example.com")
    course_id = _create_course(headers)
    topic_id = _create_topic(headers, course_id)

    res = client.post(
        "/study/assessments",
        json={"title": "Algebra Quiz", "course_id": course_id, "topic_id": topic_id},
        headers=headers,
    )
    assessment_id = res.json()["id"]

    res = client.post(
        f"/study/assessments/{assessment_id}/questions",
        json={
            "question_type": "multiple_choice",
            "stem": "What is 2+2?",
            "options": '[{"text": "4", "is_correct": true}]',
            "correct_answer": "4",
            "points": 1.0,
        },
        headers=headers,
    )
    question_id = res.json()["id"]

    res = client.post(
        f"/study/assessments/{assessment_id}/attempts", headers=headers
    )
    attempt_id = res.json()["id"]

    # Correct answer -> mastery should increase above 0
    client.post(
        f"/study/attempts/{attempt_id}/answers",
        json={"question_id": question_id, "answer_text": "4"},
        headers=headers,
    )
    client.post(f"/study/attempts/{attempt_id}/complete", headers=headers)

    res = client.get(f"/study/mastery/{topic_id}", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["estimated_mastery"] > 0.0
    assert data["evidence_count"] >= 1
    assert data["mastery_state"] in (
        "introduced", "learning", "practicing", "developing", "proficient",
    )

    # Another user sees no mastery for this topic
    headers_b = _auth_headers("masteryb@example.com")
    res = client.get(f"/study/mastery/{topic_id}", headers=headers_b)
    assert res.status_code == 404


def test_mastery_not_changed_without_evidence():
    headers = _auth_headers("noevidence@example.com")
    course_id = _create_course(headers)
    topic_id = _create_topic(headers, course_id)
    res = client.get(f"/study/mastery/{topic_id}", headers=headers)
    assert res.status_code == 404
