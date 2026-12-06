"""Tests for the learning journey: lessons, enrollment, and lesson progress."""

import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _unique_email(prefix: str = "journey") -> str:
    return f"{prefix}{uuid.uuid4().hex[:8]}@example.com"


def _auth_headers(email: str = None, password: str = "JourneyPass123!") -> dict:
    if email is None:
        email = _unique_email()
    client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Journey Student"},
    )
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _create_course(headers):
    res = client.post(
        "/courses",
        json={
            "title": "Introduction to Calculus",
            "course_code": "MATH101",
            "subject_domain": "mathematics",
            "difficulty_level": "beginner",
            "estimated_hours": 12,
            "prerequisites": "Algebra",
            "learning_outcomes": "Understand derivatives and integrals.",
            "teaching_format": "self_paced",
            "resources": "Stewart Calculus, Ch. 2-4",
            "description": "Differential and integral calculus",
        },
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def _create_topic(headers, course_id):
    res = client.post(
        f"/study/courses/{course_id}/topics",
        json={"title": "Derivatives", "description": "Differentiation rules", "order_index": 0},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    return res.json()["id"]


def test_lesson_crud_and_listing():
    headers = _auth_headers()
    course_id = _create_course(headers)
    topic_id = _create_topic(headers, course_id)

    # Create a lesson
    res = client.post(
        f"/courses/{course_id}/lessons",
        json={
            "topic_id": topic_id,
            "title": "The Power Rule",
            "content": "The derivative of x^n is n*x^(n-1).",
            "order_index": 0,
            "estimated_minutes": 20,
        },
        headers=headers,
    )
    assert res.status_code == 201, res.text
    lesson = res.json()
    assert lesson["title"] == "The Power Rule"
    assert lesson["topic_id"] == topic_id
    lesson_id = lesson["id"]

    # List lessons for the course
    res = client.get(f"/courses/{course_id}/lessons", headers=headers)
    assert res.status_code == 200, res.text
    lessons = res.json()
    assert len(lessons) == 1
    assert lessons[0]["id"] == lesson_id

    # Get a single lesson
    res = client.get(f"/courses/{course_id}/lessons/{lesson_id}", headers=headers)
    assert res.status_code == 200, res.text
    assert res.json()["id"] == lesson_id
    assert "content" in res.json()

    # Update the lesson
    res = client.patch(
        f"/courses/{course_id}/lessons/{lesson_id}",
        json={"title": "Power Rule (Revised)", "estimated_minutes": 25},
        headers=headers,
    )
    assert res.status_code == 200, res.text
    assert res.json()["title"] == "Power Rule (Revised)"
    assert res.json()["estimated_minutes"] == 25

    # Delete the lesson
    res = client.delete(f"/courses/{course_id}/lessons/{lesson_id}", headers=headers)
    assert res.status_code == 204, res.text
    res = client.get(f"/courses/{course_id}/lessons", headers=headers)
    assert len(res.json()) == 0


def test_lesson_ownership_isolation():
    headers_a = _auth_headers()
    headers_b = _auth_headers()
    course_id = _create_course(headers_a)
    topic_id = _create_topic(headers_a, course_id)

    res = client.post(
        f"/courses/{course_id}/lessons",
        json={"topic_id": topic_id, "title": "Private Lesson"},
        headers=headers_a,
    )
    assert res.status_code == 201
    lesson_id = res.json()["id"]

    # User B cannot list, get, update, or delete User A's lesson (course is owner-only)
    res = client.get(f"/courses/{course_id}/lessons", headers=headers_b)
    assert res.status_code == 404, res.text

    res = client.get(f"/courses/{course_id}/lessons/{lesson_id}", headers=headers_b)
    assert res.status_code == 404, res.text

    res = client.patch(
        f"/courses/{course_id}/lessons/{lesson_id}", json={"title": "Hacked"},
        headers=headers_b,
    )
    assert res.status_code == 404, res.text

    res = client.delete(f"/courses/{course_id}/lessons/{lesson_id}", headers=headers_b)
    assert res.status_code == 404, res.text


def test_enrollment_and_progress():
    headers = _auth_headers()
    course_id = _create_course(headers)
    topic_id = _create_topic(headers, course_id)
    lesson_res = client.post(
        f"/courses/{course_id}/lessons",
        json={"topic_id": topic_id, "title": "Lesson One", "order_index": 0},
        headers=headers,
    )
    lesson_id = lesson_res.json()["id"]

    # Enroll
    res = client.post(
        "/courses/enrollments",
        json={"course_id": course_id},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    enrollment = res.json()
    enrollment_id = enrollment["id"]
    assert enrollment["status"] == "active"

    # Idempotent re-enroll
    res = client.post(
        "/courses/enrollments",
        json={"course_id": course_id},
        headers=headers,
    )
    assert res.status_code == 201
    assert res.json()["id"] == enrollment_id

    # List enrollments
    res = client.get("/courses/enrollments", headers=headers)
    assert res.status_code == 200
    assert len(res.json()) == 1

    # Mark lesson complete
    res = client.post(
        f"/courses/enrollments/{enrollment_id}/lessons/{lesson_id}/complete",
        json={"lesson_id": lesson_id, "status": "completed"},
        headers=headers,
    )
    assert res.status_code == 201, res.text
    progress = res.json()
    assert progress["status"] == "completed"
    assert progress["lesson_id"] == lesson_id

    # Course progress rollup
    res = client.get(f"/courses/{course_id}/progress", headers=headers)
    assert res.status_code == 200, res.text
    rollup = res.json()
    assert rollup["course_id"] == course_id
    assert rollup["total_lessons"] == 1
    assert rollup["completed_lessons"] == 1
    assert rollup["remaining_lessons"] == 0
    assert rollup["percent_complete"] == 100.0


def test_progress_without_enrollment_returns_empty():
    headers = _auth_headers()
    course_id = _create_course(headers)
    res = client.get(f"/courses/{course_id}/progress", headers=headers)
    assert res.status_code == 200
    rollup = res.json()
    assert rollup["status"] == "not_enrolled"
    assert rollup["total_lessons"] == 0


def test_other_user_cannot_complete_or_see_progress():
    headers_a = _auth_headers()
    headers_b = _auth_headers()
    course_id = _create_course(headers_a)
    topic_id = _create_topic(headers_a, course_id)
    lesson_res = client.post(
        f"/courses/{course_id}/lessons",
        json={"topic_id": topic_id, "title": "Lesson One"},
        headers=headers_a,
    )
    lesson_id = lesson_res.json()["id"]

    enrollment_res = client.post(
        "/courses/enrollments", json={"course_id": course_id}, headers=headers_a
    )
    enrollment_id = enrollment_res.json()["id"]

    # User B cannot complete a lesson in User A's enrollment
    res = client.post(
        f"/courses/enrollments/{enrollment_id}/lessons/{lesson_id}/complete",
        json={"lesson_id": lesson_id, "status": "completed"},
        headers=headers_b,
    )
    assert res.status_code == 404, res.text

    # User B cannot see User A's course progress (course is owner-only)
    res = client.get(f"/courses/{course_id}/progress", headers=headers_b)
    assert res.status_code == 404, res.text

    # User B cannot see User A's enrollment
    res = client.get("/courses/enrollments", headers=headers_b)
    assert res.status_code == 200
    assert len(res.json()) == 0


def test_course_detail_fields_roundtrip():
    headers = _auth_headers()
    course_id = _create_course(headers)
    res = client.get(f"/courses/{course_id}", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["difficulty_level"] == "beginner"
    assert data["estimated_hours"] == 12
    assert data["prerequisites"] == "Algebra"
    assert data["learning_outcomes"] == "Understand derivatives and integrals."
    assert data["teaching_format"] == "self_paced"
    assert data["resources"] == "Stewart Calculus, Ch. 2-4"


def test_get_nonexistent_lesson_and_course():
    headers = _auth_headers()
    res = client.get("/courses/99999", headers=headers)
    assert res.status_code == 404
    res = client.get("/courses/1/lessons/99999", headers=headers)
    assert res.status_code == 404
