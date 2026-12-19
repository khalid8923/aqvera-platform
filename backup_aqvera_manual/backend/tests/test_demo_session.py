"""Anonymous demonstration-session behaviour.

These tests verify the demo workspace is cookie-bound, isolated per browser,
idempotent, and cannot reach registered-user or admin surface area.
"""

import uuid

from fastapi.testclient import TestClient

from app.main import app


def _new_client() -> TestClient:
    return TestClient(app)


def _start_demo(client: TestClient):
    response = client.post("/auth/demo-session")
    assert response.status_code == 200, response.text
    return response


def test_demo_session_is_idempotent_and_httponly():
    client = _new_client()
    first = _start_demo(client)
    cookie = first.headers.get("set-cookie", "")
    assert "aqvera_demo_session=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie

    second = _start_demo(client)
    assert second.status_code == 200
    assert second.json()["demo_user_id"] == first.json()["demo_user_id"]
    assert second.json()["role"] == "guest"


def test_demo_session_survives_profile_and_core_student_reads():
    client = _new_client()
    _start_demo(client)

    assert client.get("/auth/profile").status_code == 200
    assert client.get("/domains").status_code == 200
    assert client.get("/courses/public").status_code == 200
    assert client.get("/study/notes").status_code == 200
    assert client.get("/study/flashcards/decks").status_code == 200
    assert client.get("/tools/catalog").status_code == 200


def test_demo_session_cannot_reach_admin_or_account_management():
    client = _new_client()
    _start_demo(client)

    assert client.get("/admin/content/coverage").status_code in (401, 403)
    assert client.get("/auth/sessions").status_code == 403
    assert (
        client.post(
            "/auth/password/change",
            json={"current_password": "x", "new_password": "Abcdefg1!"},
        ).status_code
        == 403
    )


def test_two_demo_browsers_are_isolated():
    first_client = _new_client()
    first = _start_demo(first_client)
    created = first_client.post(
        "/conversations",
        json={"title": "Private demo conversation", "course_id": None},
    )
    assert created.status_code == 201, created.text
    conversation_id = created.json()["id"]

    second_client = _new_client()
    second = _start_demo(second_client)
    assert second.json()["demo_user_id"] != first.json()["demo_user_id"]
    assert second_client.get(f"/conversations/{conversation_id}").status_code == 404


def test_registered_bearer_identity_takes_precedence_over_demo_cookie():
    client = _new_client()
    _start_demo(client)

    email = f"precedence-{uuid.uuid4().hex[:10]}@example.com"
    password = "Secret123!"
    register = client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Registered User"},
    )
    assert register.status_code == 201, register.text
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text

    profile = client.get(
        "/auth/profile",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert profile.status_code == 200
    assert profile.json()["email"] == email


def test_revoked_demo_cookie_recovers_as_a_new_workspace():
    client = _new_client()
    first = _start_demo(client)
    first_id = first.json()["demo_user_id"]

    assert client.delete("/auth/demo-session").status_code == 204
    assert client.get("/auth/profile").status_code == 401

    recovered = _start_demo(client)
    assert recovered.status_code == 200
    assert recovered.json()["demo_user_id"] != first_id
