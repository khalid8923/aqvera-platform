"""Authentication integration tests against the real configured backend/database.

These tests exercise the live FastAPI app (TestClient) backed by the real
SQLite database. Every test registers/authenticates with a unique, synthetic
email so existing demo data is never modified or reset.
"""

import uuid

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def email(tag: str) -> str:
    return f"authflow-{tag}-{uuid.uuid4().hex[:8]}@example.com"


def register(payload=None):
    if payload is None:
        payload = {
            "email": email("reg"),
            "password": "SecurePass123!",
            "full_name": "Auth Flow User",
        }
    return client.post("/auth/register", json=payload)


def login(email_value, password):
    return client.post("/auth/login", json={"email": email_value, "password": password})


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def test_valid_registration_returns_201_and_persists_user():
    res = register()
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["email"] == payload_email(res)
    assert body["is_active"] is True
    # Database persistence: the user can log in immediately with the same password.
    login_res = login(body["email"], "SecurePass123!")
    assert login_res.status_code == 200, login_res.text
    assert "access_token" in login_res.json()
    assert "refresh_token" in login_res.json()


def test_registration_response_contract():
    res = register()
    assert res.status_code == 201
    body = res.json()
    for field in ("id", "email", "full_name", "is_active"):
        assert field in body, f"missing field {field}: {body}"
    assert isinstance(body["id"], int)


def test_duplicate_email_rejected():
    res = register()
    assert res.status_code == 201, res.text
    existing_email = res.json()["email"]
    dup = register(payload={"email": existing_email, "password": "SecurePass123!", "full_name": "Dup"})
    assert dup.status_code == 400, dup.text
    assert "already" in dup.json()["detail"].lower()


def test_invalid_email_rejected():
    res = client.post(
        "/auth/register",
        json={"email": "not-an-email", "password": "SecurePass123!", "full_name": "Bad Email"},
    )
    assert res.status_code == 422, res.text


def test_registration_password_stored_with_bcrypt():
    res = register()
    assert res.status_code == 201, res.text
    from app.core.security import verify_password
    from app.services.auth import get_user_by_email
    from app.db.session import SessionLocal

    db = SessionLocal()
    try:
        user = get_user_by_email(db, res.json()["email"])
        assert user is not None
        assert user.password_hash.startswith("$2b$"), "password not bcrypt hashed"
        assert verify_password("SecurePass123!", user.password_hash)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


def test_valid_login_issues_tokens():
    reg = register()
    assert reg.status_code == 201
    user_email = reg.json()["email"]
    res = login(user_email, "SecurePass123!")
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"


def test_incorrect_password_rejected():
    reg = register()
    assert reg.status_code == 201
    user_email = reg.json()["email"]
    res = login(user_email, "WrongPassword123!")
    assert res.status_code == 401, res.text
    assert res.json()["detail"] == "Incorrect email or password"


def test_nonexistent_email_rejected():
    res = login(email("nonexistent"), "SecurePass123!")
    assert res.status_code == 401, res.text
    assert res.json()["detail"] == "Incorrect email or password"


def test_login_creates_refresh_session():
    reg = register()
    assert reg.status_code == 201
    user_email = reg.json()["email"]
    login_res = login(user_email, "SecurePass123!")
    assert login_res.status_code == 200
    refresh_token = login_res.json()["refresh_token"]
    refresh_res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_res.status_code == 200, refresh_res.text
    assert "access_token" in refresh_res.json()


# ---------------------------------------------------------------------------
# Logout
# ---------------------------------------------------------------------------


def test_logout_revokes_session_and_returns_204():
    reg = register()
    assert reg.status_code == 201
    user_email = reg.json()["email"]
    login_res = login(user_email, "SecurePass123!")
    assert login_res.status_code == 200
    refresh_token = login_res.json()["refresh_token"]
    access_token = login_res.json()["access_token"]

    # Need the current user id: fetch profile to confirm token works, then logout.
    prof = client.get("/auth/profile", headers={"Authorization": f"Bearer {access_token}"})
    assert prof.status_code == 200, prof.text

    logout_res = client.post(
        "/auth/logout",
        json={"refresh_token": refresh_token},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert logout_res.status_code == 204, logout_res.text

    # Old refresh token must no longer issue tokens.
    refresh_res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert refresh_res.status_code == 401, refresh_res.text


# ---------------------------------------------------------------------------
# Profile / protected routes
# ---------------------------------------------------------------------------


def test_profile_returns_user_data():
    reg = register()
    assert reg.status_code == 201
    user_email = reg.json()["email"]
    login_res = login(user_email, "SecurePass123!")
    assert login_res.status_code == 200
    access_token = login_res.json()["access_token"]

    prof = client.get("/auth/profile", headers={"Authorization": f"Bearer {access_token}"})
    assert prof.status_code == 200, prof.text
    body = prof.json()
    assert body["email"] == user_email
    assert body["is_active"] is True


def test_protected_route_rejects_missing_token():
    res = client.get("/auth/profile")
    assert res.status_code == 401, res.text


def test_invalid_token_rejected():
    res = client.get("/auth/profile", headers={"Authorization": "Bearer not-a-real-token"})
    assert res.status_code == 401, res.text


def payload_email(res):
    return res.json()["email"]
