"""Persistence and conversation-integrity tests for chat messages.

These cover the defects fixed in the chat workflow: exactly-once persistence,
attachment-only messages, user-only creation, edit/resend truncation, and
in-place regeneration.
"""

from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.api import tutor as tutor_api
from app.db.session import SessionLocal
from app.services import chat as chat_service

client = TestClient(app)


def _auth_headers() -> dict:
    email = f"chat-{uuid4().hex[:12]}@example.com"
    password = "Secret123!"
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Chat Test User"},
    )
    assert response.status_code in (200, 201), response.text
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _conversation(headers: dict) -> int:
    response = client.post("/conversations", json={"title": "Chat integrity"}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _messages(conversation_id: int, headers: dict) -> list:
    response = client.get(f"/conversations/{conversation_id}/messages", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


ATTACHMENT = {
    "id": "upload-1",
    "original_filename": "lecture.pdf",
    "status": "uploaded",
    "material_id": 42,
}


def test_attachment_only_message_is_persisted_once():
    headers = _auth_headers()
    conversation_id = _conversation(headers)

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "", "attachments": [ATTACHMENT]},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    saved = response.json()
    assert saved["content"] == ""
    assert saved["attachments"] == [ATTACHMENT]

    mixed = client.post(
        f"/conversations/{conversation_id}/messages",
        json={
            "role": "user",
            "content": "Explain the attached lecture.",
            "attachments": [ATTACHMENT],
        },
        headers=headers,
    )
    assert mixed.status_code == 201, mixed.text
    assert mixed.json()["content"] == "Explain the attached lecture."

    messages = _messages(conversation_id, headers)
    assert len(messages) == 2
    assert messages[0]["id"] == saved["id"]
    assert messages[0]["attachments"][0]["material_id"] == 42
    assert messages[1]["attachments"][0]["material_id"] == 42


def test_message_creation_rejects_assistant_role_and_empty_payloads():
    headers = _auth_headers()
    conversation_id = _conversation(headers)

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "assistant", "content": "Fabricated answer"},
        headers=headers,
    )
    assert response.status_code == 422

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "   ", "attachments": []},
        headers=headers,
    )
    assert response.status_code == 422
    assert _messages(conversation_id, headers) == []


def test_edit_and_resend_truncates_following_messages():
    headers = _auth_headers()
    conversation_id = _conversation(headers)

    first = client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "First question"},
        headers=headers,
    ).json()
    with SessionLocal() as db:
        chat_service.create_message(db, conversation_id, "assistant", "First answer")
        chat_service.create_message(db, conversation_id, "user", "Later question")

    response = client.patch(
        f"/conversations/{conversation_id}/messages/{first['id']}",
        json={"content": "Edited question"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["content"] == "Edited question"

    response = client.delete(
        f"/conversations/{conversation_id}/messages/{first['id']}/following",
        headers=headers,
    )
    assert response.status_code == 204, response.text

    messages = _messages(conversation_id, headers)
    assert [message["content"] for message in messages] == ["Edited question"]


def test_regenerate_replaces_assistant_message_in_place(monkeypatch):
    headers = _auth_headers()
    conversation_id = _conversation(headers)

    client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "Explain derivatives"},
        headers=headers,
    )
    with SessionLocal() as db:
        assistant = chat_service.create_message(
            db, conversation_id, "assistant", "Old answer"
        )
        assistant_id = assistant.id
        chat_service.create_message(db, conversation_id, "user", "A later question")

    async def fake_generate_answer(db, **kwargs):
        return (
            "Regenerated answer.",
            [],
            "model_knowledge",
            SimpleNamespace(provider="test-provider", model="test-model"),
        )

    monkeypatch.setattr(tutor_api, "_runtime", lambda: SimpleNamespace(configured=True))
    monkeypatch.setattr(tutor_api, "_generate_answer", fake_generate_answer)

    response = client.post(
        "/ai/tutor/regenerate",
        json={"conversation_id": conversation_id, "message_id": assistant_id},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    regenerated = response.json()
    assert regenerated["id"] == assistant_id
    assert regenerated["content"] == "Regenerated answer."
    assert regenerated["provider"] == "test-provider"

    messages = _messages(conversation_id, headers)
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[1]["id"] == assistant_id


def test_regenerate_without_provider_leaves_conversation_intact(monkeypatch):
    headers = _auth_headers()
    conversation_id = _conversation(headers)

    client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "Explain integrals"},
        headers=headers,
    )
    with SessionLocal() as db:
        assistant = chat_service.create_message(
            db, conversation_id, "assistant", "Existing answer"
        )
        assistant_id = assistant.id

    monkeypatch.setattr(tutor_api, "_runtime", lambda: SimpleNamespace(configured=False))

    response = client.post(
        "/ai/tutor/regenerate",
        json={"conversation_id": conversation_id, "message_id": assistant_id},
        headers=headers,
    )
    assert response.status_code == 503

    messages = _messages(conversation_id, headers)
    assert messages[-1]["id"] == assistant_id
    assert messages[-1]["content"] == "Existing answer"


def test_message_routes_enforce_conversation_ownership():
    owner = _auth_headers()
    conversation_id = _conversation(owner)
    other = _auth_headers()

    response = client.post(
        f"/conversations/{conversation_id}/messages",
        json={"role": "user", "content": "Should not be visible"},
        headers=other,
    )
    assert response.status_code == 404

    response = client.get(
        f"/conversations/{conversation_id}/messages", headers=other
    )
    assert response.status_code == 404
