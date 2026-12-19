"""Backend tests for the Content Studio layer.

Covers lesson versioning, learning objectives, prerequisites, AI generation
drafts (draft-first, no auto-publish), QA validation, visual content, and
content reviews, plus RBAC enforcement.
"""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers(email="contentstudio@example.com", password="Secret123!"):
    client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Content Studio User"},
    )
    res = client.post("/auth/login", json={"email": email, "password": password})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def _make_course(headers, title="CS Course", code="CS101"):
    resp = client.post(
        "/courses",
        json={"title": title, "course_code": code, "subject_domain": "mathematics"},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _make_module(headers, course_id):
    resp = client.post(
        f"/courses/{course_id}/modules",
        json={"title": "Module 1", "order_index": 0},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _make_topic(headers, course_id, module_id):
    resp = client.post(
        f"/study/courses/{course_id}/topics",
        json={"title": "Topic 1", "module_id": module_id, "order_index": 0},
        headers=headers,
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()["id"]


def _make_lesson(headers, course_id, topic_id):
    resp = client.post(
        f"/courses/{course_id}/lessons",
        json={
            "topic_id": topic_id,
            "title": "Lesson 1",
            "content": "Original content.",
            "is_published": False,
        },
        headers=headers,
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()["id"]


def _other_user_headers():
    return _auth_headers(email="contentstudio-other@example.com", password="Secret123!")


# ---------------------------------------------------------------------------
# Lesson versions
# ---------------------------------------------------------------------------

def test_create_lesson_version():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    resp = client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/versions",
        json={
            "lesson_id": lesson_id,
            "version_label": "v1.0",
            "title": "Lesson 1 v1",
            "content": "Draft content.",
            "state": "draft",
            "change_summary": "initial draft",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["version_label"] == "v1.0"
    assert data["state"] == "draft"


def test_publish_lesson_version():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/versions",
        json={
            "lesson_id": lesson_id,
            "version_label": "v1.0",
            "title": "Lesson 1 v1",
            "content": "Published content.",
            "state": "draft",
        },
        headers=headers,
    )
    resp = client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/publish",
        json={"version_label": "v1.0", "change_summary": "publish v1"},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["state"] == "published"

    # Lesson row mirrors published state.
    get_resp = client.get(f"/courses/{course_id}/lessons/{lesson_id}", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["is_published"] is True


def test_publish_only_one_version_at_a_time():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    for label in ("v1.0", "v1.1"):
        client.post(
            f"/content/courses/{course_id}/lessons/{lesson_id}/versions",
            json={
                "lesson_id": lesson_id,
                "version_label": label,
                "title": f"Lesson {label}",
                "content": f"content {label}",
                "state": "draft",
            },
            headers=headers,
        )
    client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/publish",
        json={"version_label": "v1.0"},
        headers=headers,
    )
    resp = client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/publish",
        json={"version_label": "v1.1"},
        headers=headers,
    )
    assert resp.status_code == 200
    # v1.0 should now be archived.
    versions = client.get(
        f"/content/courses/{course_id}/lessons/{lesson_id}/versions", headers=headers
    ).json()
    states = {v["version_label"]: v["state"] for v in versions}
    assert states["v1.0"] == "archived"
    assert states["v1.1"] == "published"


def test_archive_lesson_version():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/versions",
        json={
            "lesson_id": lesson_id,
            "version_label": "v1.0",
            "title": "Lesson 1",
            "content": "c",
            "state": "draft",
        },
        headers=headers,
    )
    versions = client.get(
        f"/content/courses/{course_id}/lessons/{lesson_id}/versions", headers=headers
    ).json()
    version_id = versions[0]["id"]

    resp = client.patch(
        f"/content/versions/{version_id}/archive", headers=headers
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["state"] == "archived"


# ---------------------------------------------------------------------------
# Learning objectives
# ---------------------------------------------------------------------------

def test_create_and_list_objectives():
    headers = _auth_headers()
    course_id = _make_course(headers)

    resp = client.post(
        f"/content/courses/{course_id}/objectives",
        json={"course_id": course_id, "code": "LO-1", "statement": "Understand limits."},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["code"] == "LO-1"

    list_resp = client.get(f"/content/courses/{course_id}/objectives", headers=headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) >= 1


def test_update_and_delete_objective():
    headers = _auth_headers()
    course_id = _make_course(headers)
    create_resp = client.post(
        f"/content/courses/{course_id}/objectives",
        json={"course_id": course_id, "code": "LO-1", "statement": "Understand X."},
        headers=headers,
    )
    objective_id = create_resp.json()["id"]

    upd = client.patch(
        f"/content/objectives/{objective_id}",
        json={"statement": "Understand X deeply."},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["statement"] == "Understand X deeply."

    del_resp = client.delete(f"/content/objectives/{objective_id}", headers=headers)
    assert del_resp.status_code == 204


# ---------------------------------------------------------------------------
# Lesson prerequisites
# ---------------------------------------------------------------------------

def test_create_prerequisite():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_a = _make_lesson(headers, course_id, topic_id)
    lesson_b = _make_lesson(headers, course_id, topic_id)

    resp = client.post(
        f"/content/courses/{course_id}/prerequisites",
        json={
            "course_id": course_id,
            "lesson_id": lesson_b,
            "prerequisite_lesson_id": lesson_a,
            "requirement_type": "required",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["requirement_type"] == "required"


# ---------------------------------------------------------------------------
# Content generation drafts (draft-first, no auto-publish)
# ---------------------------------------------------------------------------

def test_create_generation_draft_is_draft_not_published():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    resp = client.post(
        f"/content/courses/{course_id}/drafts",
        json={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "content_type": "lesson",
            "title": "AI Draft",
            "content": "AI-generated text.",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["status"] == "pending_review"
    assert data["estimated_cost_usd"] == 0.0  # zero-cost policy

    # Draft must NOT auto-publish the lesson.
    lesson_resp = client.get(f"/courses/{course_id}/lessons/{lesson_id}", headers=headers)
    assert lesson_resp.json()["is_published"] is False


def test_review_and_promote_draft():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    draft_resp = client.post(
        f"/content/courses/{course_id}/drafts",
        json={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "content_type": "lesson",
            "title": "AI Draft",
            "content": "AI-generated text.",
        },
        headers=headers,
    )
    draft_id = draft_resp.json()["id"]

    # Review: approve.
    review_resp = client.patch(
        f"/content/drafts/{draft_id}/review",
        json={"status": "approved", "review_note": "looks good"},
        headers=headers,
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["status"] == "approved"

    # Promote to a published version.
    promo_resp = client.post(
        f"/content/drafts/{draft_id}/promote",
        params={"version_label": "v1.0"},
        headers=headers,
    )
    assert promo_resp.status_code == 200, promo_resp.text
    assert promo_resp.json()["state"] == "published"
    assert promo_resp.json()["is_ai_generated"] is True


# ---------------------------------------------------------------------------
# Content validation
# ---------------------------------------------------------------------------

def test_deterministic_validation():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    # Add an objective linked to the lesson so coverage check passes.
    obj_resp = client.post(
        f"/content/courses/{course_id}/objectives",
        json={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "code": "LO-1",
            "statement": "Understand X.",
        },
        headers=headers,
    )
    assert obj_resp.status_code in (200, 201), obj_resp.text

    resp = client.post(
        f"/content/courses/{course_id}/validations",
        json={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "validation_type": "deterministic",
            "passed": True,
            "score": 100.0,
            "findings": "All checks passed.",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["passed"] is True
    assert resp.json()["score"] == 100.0


# ---------------------------------------------------------------------------
# Visual content
# ---------------------------------------------------------------------------

def test_create_visual_content():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    resp = client.post(
        f"/content/courses/{course_id}/visual",
        json={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "kind": "diagram",
            "title": "Flow diagram",
            "spec": {"nodes": ["A", "B"], "edges": [["A", "B"]]},
            "alt_text": "A flow from A to B",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["kind"] == "diagram"
    assert resp.json()["spec"]["nodes"] == ["A", "B"]


# ---------------------------------------------------------------------------
# Content reviews
# ---------------------------------------------------------------------------

def test_create_content_review():
    headers = _auth_headers()
    course_id = _make_course(headers)
    module_id = _make_module(headers, course_id)
    topic_id = _make_topic(headers, course_id, module_id)
    lesson_id = _make_lesson(headers, course_id, topic_id)

    resp = client.post(
        f"/content/courses/{course_id}/reviews",
        json={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "decision": "approved",
            "note": "Approved for publication.",
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["decision"] == "approved"


# ---------------------------------------------------------------------------
# RBAC: non-owner cannot modify content
# ---------------------------------------------------------------------------

def test_non_owner_cannot_publish():
    owner_headers = _auth_headers()
    other_headers = _other_user_headers()
    course_id = _make_course(owner_headers)
    module_id = _make_module(owner_headers, course_id)
    topic_id = _make_topic(owner_headers, course_id, module_id)
    lesson_id = _make_lesson(owner_headers, course_id, topic_id)

    client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/versions",
        json={
            "lesson_id": lesson_id,
            "version_label": "v1.0",
            "title": "Lesson 1",
            "content": "c",
            "state": "draft",
        },
        headers=owner_headers,
    )
    resp = client.post(
        f"/content/courses/{course_id}/lessons/{lesson_id}/publish",
        json={"version_label": "v1.0"},
        headers=other_headers,
    )
    assert resp.status_code in (403, 404)


def test_non_owner_cannot_create_draft():
    owner_headers = _auth_headers()
    other_headers = _other_user_headers()
    course_id = _make_course(owner_headers)

    resp = client.post(
        f"/content/courses/{course_id}/drafts",
        json={
            "course_id": course_id,
            "content_type": "lesson",
            "title": "Draft",
            "content": "x",
        },
        headers=other_headers,
    )
    assert resp.status_code in (403, 404)
