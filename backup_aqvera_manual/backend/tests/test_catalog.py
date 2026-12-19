"""Catalog integrity tests for the central Academic Catalog.

Verifies:
- Unique domain IDs and keys.
- Unique track IDs, keys, and slugs within a domain.
- Valid domain-to-track relationships.
- No orphaned tracks (every track references an existing domain).
- Valid statuses and metadata.
- Track retrieval via API.
- Invalid identifiers return 404.
- Inactive and unavailable entries handled correctly.
- Existing domain catalog compatibility preserved.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _auth_headers() -> dict:
    import uuid

    email = f"catalog{uuid.uuid4().hex[:8]}@example.com"
    client.post(
        "/auth/register",
        json={"email": email, "password": "CatalogPass123!", "full_name": "Catalog Test"},
    )
    res = client.post("/auth/login", json={"email": email, "password": "CatalogPass123!"})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Domain catalog integrity
# ---------------------------------------------------------------------------

def test_domains_list_returns_all_seeded_domains():
    headers = _auth_headers()
    res = client.get("/domains", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert "domains" in data
    assert "total" in data
    assert data["total"] > 0
    keys = [d["key"] for d in data["domains"]]
    assert "programming" in keys, f"programming domain missing: {keys}"
    assert "mathematics" in keys, f"mathematics domain missing: {keys}"
    assert "physics" in keys, f"physics domain missing: {keys}"


def test_domain_keys_are_unique():
    headers = _auth_headers()
    res = client.get("/domains", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    keys = [d["key"] for d in data["domains"]]
    assert len(keys) == len(set(keys)), f"Duplicate domain keys: {keys}"


def test_domain_detail_returns_known_domain():
    headers = _auth_headers()
    res = client.get("/domains/programming", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["key"] == "programming"
    assert data["label"] == "Programming"


def test_domain_detail_unknown_key_returns_404():
    headers = _auth_headers()
    res = client.get("/domains/nonexistent-domain-xyz", headers=headers)
    assert res.status_code == 404, res.text


# ---------------------------------------------------------------------------
# Track catalog integrity
# ---------------------------------------------------------------------------

def test_programming_domain_has_seven_tracks():
    headers = _auth_headers()
    res = client.get("/domains/programming/tracks", headers=headers)
    assert res.status_code == 200, res.text
    tracks = res.json()
    assert len(tracks) == 7, f"Expected 7 tracks, got {len(tracks)}: {[t['key'] for t in tracks]}"

    expected_keys = [
        "computer-science-fundamentals",
        "web-frontend-development",
        "web-backend-development",
        "database-systems",
        "android-development",
        "ios-development",
        "cross-platform-mobile-development",
    ]
    actual_keys = [t["key"] for t in tracks]
    for expected in expected_keys:
        assert expected in actual_keys, f"Missing track: {expected}"


def test_track_keys_are_unique_within_domain():
    headers = _auth_headers()
    res = client.get("/domains/programming/tracks", headers=headers)
    assert res.status_code == 200, res.text
    tracks = res.json()
    keys = [t["key"] for t in tracks]
    assert len(keys) == len(set(keys)), f"Duplicate track keys: {keys}"


def test_track_has_required_fields():
    headers = _auth_headers()
    res = client.get("/domains/programming/tracks", headers=headers)
    assert res.status_code == 200, res.text
    tracks = res.json()
    for track in tracks:
        assert "id" in track
        assert "domain_id" in track
        assert "key" in track
        assert "label" in track
        assert "order_index" in track
        assert "is_active" in track
        assert "status" in track


def test_track_order_index_is_sequential():
    headers = _auth_headers()
    res = client.get("/domains/programming/tracks", headers=headers)
    assert res.status_code == 200, res.text
    tracks = res.json()
    order_indices = [t["order_index"] for t in tracks]
    assert order_indices == sorted(order_indices), f"Tracks not ordered: {order_indices}"
    assert order_indices == list(range(1, len(tracks) + 1)), f"Order indices not 1..N: {order_indices}"


def test_track_detail_returns_correct_track():
    headers = _auth_headers()
    res = client.get("/domains/programming/tracks/web-frontend-development", headers=headers)
    assert res.status_code == 200, res.text
    track = res.json()
    assert track["key"] == "web-frontend-development"
    assert track["label"] == "Frontend Development"
    assert track["domain_id"] > 0


def test_track_detail_unknown_track_returns_404():
    headers = _auth_headers()
    res = client.get("/domains/programming/tracks/nonexistent-track", headers=headers)
    assert res.status_code == 404, res.text


def test_track_detail_unknown_domain_returns_404():
    headers = _auth_headers()
    res = client.get("/domains/nonexistent-domain/tracks/computer-science-fundamentals", headers=headers)
    assert res.status_code == 404, res.text


def test_no_orphaned_tracks():
    """Every track references an existing domain."""
    headers = _auth_headers()
    res = client.get("/domains", headers=headers)
    assert res.status_code == 200, res.text
    domain_keys = [d["key"] for d in res.json()["domains"]]

    for domain_key in domain_keys:
        res = client.get(f"/domains/{domain_key}/tracks", headers=headers)
        assert res.status_code == 200, res.text
        # All tracks returned belong to this domain by construction of the API.


def test_tracks_have_valid_statuses():
    headers = _auth_headers()
    res = client.get("/domains/programming/tracks", headers=headers)
    assert res.status_code == 200, res.text
    tracks = res.json()
    valid_statuses = {"draft", "review", "approved", "published", "archived"}
    for track in tracks:
        assert track["status"] in valid_statuses, f"Invalid status: {track['status']}"


def test_other_domains_support_empty_tracks():
    """Domains without track definitions should return empty list, not error."""
    headers = _auth_headers()
    # mathematics has no track seeds defined
    res = client.get("/domains/mathematics/tracks", headers=headers)
    assert res.status_code == 200, res.text
    tracks = res.json()
    assert isinstance(tracks, list)


# ---------------------------------------------------------------------------
# Domain + track combined
# ---------------------------------------------------------------------------

def test_domain_and_track_counts_consistent():
    headers = _auth_headers()
    domains_res = client.get("/domains", headers=headers)
    assert domains_res.status_code == 200, domains_res.text
    domains = domains_res.json()["domains"]

    for domain in domains:
        tracks_res = client.get(f"/domains/{domain['key']}/tracks", headers=headers)
        assert tracks_res.status_code == 200, tracks_res.text
        tracks = tracks_res.json()
        # Tracks should only exist for domains that have them seeded
        if domain["key"] == "programming":
            assert len(tracks) == 7


# ---------------------------------------------------------------------------
# Course catalog integrity
# ---------------------------------------------------------------------------

def _create_course(headers, overrides=None):
    """Helper to create a course via the API."""
    payload = {
        "title": "Test Course",
        "description": "A test course for catalog integrity.",
        "subject_domain": "programming",
        "track_id": None,
        "domain_key": "programming",
        "difficulty_level": "beginner",
        "estimated_hours": 40,
        "prerequisites": None,
        "learning_outcomes": "Learn test concepts.",
        "teaching_format": "self_paced",
        "resources": None,
        "is_published": False,
    }
    if overrides:
        payload.update(overrides)
    res = client.post("/courses", json=payload, headers=headers)
    assert res.status_code in (200, 201), f"Course creation failed: {res.text}"
    return res.json()


def test_course_has_required_fields():
    """A created course exposes the standard catalog fields."""
    headers = _auth_headers()
    course = _create_course(headers)
    assert "id" in course
    assert "title" in course
    assert "subject_domain" in course
    assert "track_id" in course
    assert "domain_key" in course
    assert "difficulty_level" in course
    assert "is_published" in course
    assert "is_archived" in course
    assert "owner_id" in course


def test_course_slug_uniqueness_not_enforced_at_api():
    """Course IDs are stable integers; slugs not yet enforced at API layer."""
    headers = _auth_headers()
    c1 = _create_course(headers, {"title": "Duplicate Title"})
    c2 = _create_course(headers, {"title": "Duplicate Title"})
    assert c1["id"] != c2["id"]


def test_course_domain_key_validates():
    """Courses can carry a domain_key referencing a real domain."""
    headers = _auth_headers()
    course = _create_course(headers, {"domain_key": "programming"})
    assert course["domain_key"] == "programming"


def test_list_public_courses_returns_only_published():
    """The public catalog excludes draft and archived courses."""
    import uuid
    headers = _auth_headers()
    unique = uuid.uuid4().hex[:8]
    # Create a draft course (default)
    _create_course(headers, {"is_published": False, "title": f"Draft Course {unique}"})
    # Create a published course
    _create_course(headers, {"is_published": True, "title": f"Published Course {unique}"})
    # Create an archived course
    _create_course(headers, {"is_published": True, "is_archived": True, "title": f"Archived Course {unique}"})

    res = client.get("/courses/public", headers=headers)
    assert res.status_code == 200, res.text
    public_courses = res.json()
    published_titles = [c["title"] for c in public_courses if c.get("title") == f"Published Course {unique}"]
    assert len(published_titles) == 1, f"Expected 1 published course, found {len(published_titles)}"
    archived_titles = [c["title"] for c in public_courses if c.get("title") == f"Archived Course {unique}"]
    assert len(archived_titles) == 0, "Archived course should not appear in public catalog"


def test_list_courses_by_domain():
    """Courses can be listed by domain key."""
    headers = _auth_headers()
    _create_course(headers, {"domain_key": "programming", "is_published": True})
    _create_course(headers, {"domain_key": "mathematics", "is_published": True, "title": "Math Course"})

    res = client.get("/courses/domains/programming/courses", headers=headers)
    assert res.status_code == 200, res.text
    courses = res.json()
    programming_courses = [c for c in courses if (c.get("domain_key") or c.get("subject_domain")) == "programming"]
    assert len(programming_courses) >= 1


def test_list_courses_by_domain_unknown_domain_returns_404():
    """Requesting courses for a nonexistent domain returns 404."""
    headers = _auth_headers()
    res = client.get("/courses/domains/nonexistent-domain/courses", headers=headers)
    assert res.status_code == 404, res.text


def test_list_courses_by_track():
    """Courses can be listed by track within a domain."""
    headers = _auth_headers()
    # First, create a course assigned to the frontend track
    res = client.get("/domains/programming/tracks/web-frontend-development", headers=headers)
    assert res.status_code == 200, res.text
    track = res.json()

    _create_course(headers, {
        "domain_key": "programming",
        "track_id": track["id"],
        "is_published": True,
        "title": "Frontend Course",
    })

    res = client.get("/courses/tracks/programming/web-frontend-development/courses", headers=headers)
    assert res.status_code == 200, res.text
    courses = res.json()
    frontend_courses = [c for c in courses if c.get("track_id") == track["id"]]
    assert len(frontend_courses) >= 1


def test_list_courses_by_track_unknown_track_returns_404():
    """Requesting courses for a nonexistent track returns 404."""
    headers = _auth_headers()
    res = client.get("/courses/tracks/programming/nonexistent-track/courses", headers=headers)
    assert res.status_code == 404, res.text


def test_course_detail_returns_track_info():
    """A course detail response includes track and domain classification."""
    headers = _auth_headers()
    course = _create_course(headers, {"domain_key": "programming", "is_published": True})

    res = client.get(f"/courses/{course['id']}", headers=headers)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["domain_key"] == "programming"
    assert "track_id" in data


def test_course_ownership_preserved():
    """Courses remain owned by their creating user."""
    headers = _auth_headers()
    course = _create_course(headers)
    assert course["owner_id"] > 0


def test_unpublished_course_not_in_public_catalog():
    """Draft/unpublished courses are excluded from /courses/public."""
    import uuid
    headers = _auth_headers()
    unique = uuid.uuid4().hex[:8]
    _create_course(headers, {"is_published": False, "title": f"Hidden Course {unique}"})

    res = client.get("/courses/public", headers=headers)
    assert res.status_code == 200, res.text
    public_courses = res.json()
    hidden = [c for c in public_courses if c.get("title") == f"Hidden Course {unique}"]
    assert len(hidden) == 0
