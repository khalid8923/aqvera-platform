"""Security regression tests for AQVERA.

Covers authentication enforcement, authorization/ownership isolation,
IDOR resistance, session invalidation, and cross-user data protection.
No secret values are printed or asserted.
"""

import uuid

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers(email=None, password="Secret123!"):
    if email is None:
        email = f"secy-{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Security User"},
    )
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _second_user_headers():
    return _auth_headers(password="Secret123!")


def _make_course(headers):
    resp = client.post(
        "/courses",
        json={"title": "Security Course", "subject_domain": "mathematics"},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


def _make_topic(headers, course_id):
    resp = client.post(
        f"/study/courses/{course_id}/topics",
        json={"title": "Security Topic", "module_id": 0, "order_index": 0},
        headers=headers,
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()["id"]


def _make_lesson(headers, course_id, topic_id):
    resp = client.post(
        f"/courses/{course_id}/lessons",
        json={
            "topic_id": topic_id,
            "title": "Security Lesson",
            "content": "Confidential lesson content.",
            "is_published": False,
        },
        headers=headers,
    )
    assert resp.status_code in (200, 201), resp.text
    return resp.json()["id"]


# ---------------------------------------------------------------------------
# Authentication enforcement
# ---------------------------------------------------------------------------

def test_protected_routes_reject_missing_token():
    for path, method, payload in [
        ("/courses", "post", {"title": "x", "subject_domain": "math"}),
        ("/courses/1", "get", None),
        ("/materials", "get", None),
        ("/content/courses/1/drafts", "post", {"content_type": "lesson", "title": "x", "content": "y"}),
    ]:
        kwargs = {} if payload is None else {"json": payload}
        resp = getattr(client, method)(path, **kwargs)
        assert resp.status_code == 401, f"{method.upper()} {path} should require auth: {resp.status_code}"


def test_invalid_token_rejected():
    resp = client.get("/courses", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_refresh_token_used_as_access_rejected():
    headers = _auth_headers()
    login_resp = client.post(
        "/auth/login",
        json={"email": "secy@example.com", "password": "Secret123!"},
    )
    refresh_token = login_resp.json()["refresh_token"]
    resp = client.get(
        "/courses",
        headers={"Authorization": f"Bearer {refresh_token}"},
    )
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Authorization / ownership isolation (IDOR resistance)
# ---------------------------------------------------------------------------

def test_user_cannot_access_another_users_course():
    owner = _auth_headers()
    other = _second_user_headers()
    course_id = _make_course(owner)

    # Any mutating/read access to another user's course must be rejected
    # (403 forbidden, 404 not-found to avoid leakage, or 405 method-not-allowed).
    for method in ("get", "patch", "delete"):
        kwargs = {} if method in ("get", "delete") else {"json": {"title": "x"}}
        resp = getattr(client, method)(f"/courses/{course_id}", headers=other, **kwargs)
        assert resp.status_code in (403, 404, 405), f"{method} /courses/{course_id}: {resp.status_code}"

    # Publish another user's course must be rejected.
    resp = client.post(
        f"/courses/{course_id}/publish",
        json={"version_label": "v1.0"},
        headers=other,
    )
    assert resp.status_code in (403, 404), resp.status_code


def test_user_cannot_access_another_users_lesson():
    owner = _auth_headers()
    other = _second_user_headers()
    course_id = _make_course(owner)
    topic_id = _make_topic(owner, course_id)
    lesson_id = _make_lesson(owner, course_id, topic_id)

    resp = client.get(
        f"/courses/{course_id}/lessons/{lesson_id}", headers=other
    )
    assert resp.status_code in (403, 404), resp.status_code


def test_user_cannot_access_another_users_materials():
    owner = _auth_headers()
    other = _second_user_headers()
    _make_course(owner)

    # List materials: must return only the owner's materials (none for other).
    resp = client.get("/materials", headers=other)
    assert resp.status_code == 200, resp.text
    assert resp.json() == []


def test_content_draft_requires_course_ownership():
    owner = _auth_headers()
    other = _second_user_headers()
    course_id = _make_course(owner)

    resp = client.post(
        f"/content/courses/{course_id}/drafts",
        json={
            "course_id": course_id,
            "content_type": "lesson",
            "title": "Illicit draft",
            "content": "should be rejected",
        },
        headers=other,
    )
    assert resp.status_code in (403, 404), resp.status_code


# ---------------------------------------------------------------------------
# Session invalidation
# ---------------------------------------------------------------------------

def test_password_change_revokes_old_password():
    email = f"sessionuser-{uuid.uuid4().hex[:8]}@example.com"
    headers = _auth_headers(email=email, password="Secret123!")

    # Change password.
    change_resp = client.post(
        "/auth/password/change",
        json={
            "current_password": "Secret123!",
            "new_password": "NewSecret456!",
        },
        headers=headers,
    )
    assert change_resp.status_code == 204, change_resp.text

    # Old password must no longer authenticate.
    old_login = client.post(
        "/auth/login",
        json={"email": email, "password": "Secret123!"},
    )
    assert old_login.status_code == 401, old_login.text

    # New password authenticates.
    new_login = client.post(
        "/auth/login",
        json={"email": email, "password": "NewSecret456!"},
    )
    assert new_login.status_code == 200, new_login.text


# ---------------------------------------------------------------------------
# Password reset does not leak email existence
# ---------------------------------------------------------------------------

def test_password_reset_request_never_reveals_email():
    known = client.post(
        "/auth/password/reset/request",
        json={"email": "secy@example.com"},
    )
    unknown = client.post(
        "/auth/password/reset/request",
        json={"email": "nonexistent@example.com"},
    )
    # Both must return 204 (no enumeration).
    assert known.status_code == 204, known.text
    assert unknown.status_code == 204, unknown.text


def test_login_creates_refresh_session_and_refresh_works():
    email = f"refreshuser-{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"email": email, "password": "Secret123!", "full_name": "Refresh User"},
    )
    login_resp = client.post(
        "/auth/login", json={"email": email, "password": "Secret123!"}
    )
    assert login_resp.status_code == 200, login_resp.text
    refresh_token = login_resp.json()["refresh_token"]

    # Refresh should now find the stored session and issue a new access token.
    refresh_resp = client.post(
        "/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert refresh_resp.status_code == 200, refresh_resp.text
    assert "access_token" in refresh_resp.json()
