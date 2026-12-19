"""Tests for the deterministic academic tool catalog, execution, and persistence."""

from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth_headers() -> dict:
    email = f"tools-{uuid4().hex[:12]}@example.com"
    password = "Secret123!"
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": "Tools Test User"},
    )
    assert response.status_code in (200, 201), response.text
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _create_conversation(headers: dict) -> int:
    response = client.post("/conversations", json={"title": "Tool session"}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_catalog_contains_320_unique_tools():
    response = client.get("/tools/catalog")
    assert response.status_code == 200, response.text
    data = response.json()
    tools = data["tools"]
    assert len(tools) == 360
    assert len({tool["id"] for tool in tools}) == 360
    assert data["levels"] == ["core", "advanced", "expert"]
    counts = {}
    for tool in tools:
        counts[(tool["domain"], tool["difficulty"])] = counts.get((tool["domain"], tool["difficulty"]), 0) + 1
    for domain in ("programming", "statistics", "mathematics", "physics", "chemistry", "biology", "ai_systems"):
        assert counts[(domain, "core")] == 20
        assert counts[(domain, "advanced")] == 10
        assert counts[(domain, "expert")] == 10
    for domain in ("engineering", "economics", "earth_sciences", "linguistics"):
        assert counts[(domain, "core")] == 10
        assert counts[(domain, "advanced")] == 6
        assert counts[(domain, "expert")] == 4
    sandbox_tools = [tool for tool in tools if tool["requires_sandbox"]]
    assert sandbox_tools
    assert all(not tool["available"] for tool in sandbox_tools)
    assert all(tool["unavailable_reason"] for tool in sandbox_tools)


def test_catalog_filtering():
    response = client.get("/tools/catalog", params={"domain": "chemistry", "level": "expert"})
    assert response.status_code == 200, response.text
    tools = response.json()["tools"]
    assert len(tools) == 10
    assert all(tool["domain"] == "chemistry" and tool["difficulty"] == "expert" for tool in tools)

    response = client.get("/tools/catalog", params={"query": "molar mass"})
    assert response.status_code == 200, response.text
    assert any(tool["id"] == "chem-molar-mass" for tool in response.json()["tools"])

    response = client.get("/tools/catalog", params={"domain": "not-a-domain"})
    assert response.status_code == 422


def test_execute_tool_and_persist_to_conversation():
    headers = _auth_headers()
    conversation_id = _create_conversation(headers)
    response = client.post(
        "/tools/execute",
        json={
            "tool_id": "chem-molar-mass",
            "input": {"formula": "C6H12O6"},
            "conversation_id": conversation_id,
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "success", data
    assert data["persisted"] is True
    assert abs(data["output"]["data"]["molar_mass"] - 180.156) < 0.01

    response = client.get("/tools/results", params={"conversation_id": conversation_id}, headers=headers)
    assert response.status_code == 200, response.text
    results = response.json()
    assert any(item["id"] == data["result_id"] for item in results)


def test_execute_math_and_biology_tools():
    headers = _auth_headers()
    response = client.post(
        "/tools/execute",
        json={"tool_id": "math-quadratic-analyzer", "input": {"a": 1, "b": -3, "c": 2}},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "success", data
    assert data["persisted"] is False

    response = client.post(
        "/tools/execute",
        json={"tool_id": "bio-translation", "input": {"sequence": "AUGGCUUAA"}},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "success", data
    assert data["output"]["data"]["protein"] == "MA"


def test_invalid_tool_input_returns_error_contract():
    headers = _auth_headers()
    response = client.post(
        "/tools/execute",
        json={"tool_id": "bio-dna-complement", "input": {"sequence": "ACGTX"}},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["status"] == "error"
    assert "Invalid DNA" in data["error_message"]

    response = client.post(
        "/tools/execute",
        json={"tool_id": "does-not-exist", "input": {}},
        headers=headers,
    )
    assert response.status_code == 404


def test_conversation_ownership_is_enforced():
    owner_headers = _auth_headers()
    conversation_id = _create_conversation(owner_headers)
    other_headers = _auth_headers()
    response = client.post(
        "/tools/execute",
        json={
            "tool_id": "math-quadratic-analyzer",
            "input": {"a": 1, "b": 0, "c": -4},
            "conversation_id": conversation_id,
        },
        headers=other_headers,
    )
    assert response.status_code == 404
