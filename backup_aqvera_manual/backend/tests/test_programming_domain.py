"""Tests for the Programming domain manifest and contracts.

These tests load ``manifest.py`` and ``contracts.py`` directly by file path so
they run in isolation. They do not go through the ``app.tools.domains``
package, which is currently blocked by a pre-existing broken import in
``domains/biology.py`` (``cannot import name 'choose' from 'app.tools.helpers'``,
unchanged from HEAD and unrelated to Programming).

The manifest and contracts modules import only the standard library and pydantic,
so they are safe to load directly.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_DOMAINS_PROG_DIR = _HERE.parent / "app" / "tools" / "domains" / "programming"


def _load_module(name: str, file_name: str):
    path = _DOMAINS_PROG_DIR / file_name
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


manifest = _load_module("test_prog_manifest", "manifest.py")
contracts = _load_module("test_prog_contracts", "contracts.py")

ProgrammingDomainManifest = manifest.ProgrammingDomainManifest
PROGRAMMING_TRACKS = manifest.PROGRAMMING_TRACKS
get_manifest = manifest.get_manifest
track_keys = manifest.track_keys

ProgrammingAIContext = contracts.ProgrammingAIContext
ContextProvenance = contracts.ContextProvenance
ContextResolutionResult = contracts.ContextResolutionResult

EXPECTED_TRACK_KEYS = [
    "computer-science-fundamentals",
    "web-frontend-development",
    "web-backend-development",
    "database-systems",
    "android-development",
    "ios-development",
    "cross-platform-mobile-development",
]


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------

def test_manifest_domain_key_is_programming():
    m = get_manifest()
    assert m.domain_key == "programming"
    assert m.domain_label == "Programming & Computer Science"
    assert m.domain_slug == "programming"


def test_manifest_has_seven_tracks():
    m = get_manifest()
    assert len(m.tracks) == 7, f"Expected 7 tracks, got {len(m.tracks)}"


def test_manifest_track_keys_match_seeded_catalog():
    m = get_manifest()
    actual_keys = [t.key for t in m.tracks]
    for expected in EXPECTED_TRACK_KEYS:
        assert expected in actual_keys, f"Missing track: {expected}"


def test_manifest_track_keys_are_unique():
    m = get_manifest()
    keys = [t.key for t in m.tracks]
    assert len(keys) == len(set(keys)), f"Duplicate track keys: {keys}"


def test_manifest_track_order_index_is_sequential():
    m = get_manifest()
    order_indices = [t.order_index for t in m.tracks]
    assert order_indices == list(range(1, len(m.tracks) + 1))


def test_manifest_content_reported_honestly():
    m = get_manifest()
    assert m.content_available is False
    assert m.is_complete is False
    assert m.feature_ids == []
    assert m.levels == ["beginner", "intermediate", "advanced"]


def test_manifest_to_dict_structure():
    m = get_manifest()
    data = m.to_dict()
    assert data["domain_key"] == "programming"
    assert isinstance(data["tracks"], list)
    assert len(data["tracks"]) == 7
    first = data["tracks"][0]
    for field in ("key", "label", "description", "order_index", "is_active", "status",
                  "difficulty_level", "estimated_hours"):
        assert field in first, f"Missing field {field} in track dict"


def test_track_keys_function():
    keys = track_keys()
    assert isinstance(keys, set)
    for expected in EXPECTED_TRACK_KEYS:
        assert expected in keys, f"Missing track key: {expected}"
    assert len(keys) == 7


# ---------------------------------------------------------------------------
# Contracts
# ---------------------------------------------------------------------------

def test_programming_ai_context_defaults():
    ctx = ProgrammingAIContext(question="How do loops work?")
    assert ctx.domain_key == "programming"
    assert ctx.track_key is None
    assert ctx.course_id is None
    assert ctx.lesson_id is None
    assert ctx.student_level == "beginner"
    assert ctx.question == "How do loops work?"
    assert ctx.feature_id == ""
    assert ctx.mode == "explain"
    assert ctx.language == "en"


def test_programming_ai_context_accepts_all_fields():
    ctx = ProgrammingAIContext(
        domain_key="programming",
        track_key="computer-science-fundamentals",
        course_id=42,
        lesson_id=7,
        topic="loops",
        learning_objective="Understand iteration",
        student_level="intermediate",
        question="How do loops work?",
        code_snippet="for i in range(10): print(i)",
        execution_output="0\n1\n2",
        feature_id="PRG-01",
        mode="explain",
        language="en",
    )
    assert ctx.track_key == "computer-science-fundamentals"
    assert ctx.course_id == 42
    assert ctx.lesson_id == 7
    assert ctx.topic == "loops"
    assert ctx.student_level == "intermediate"


def test_programming_ai_context_forbids_extra_fields():
    with pytest.raises(Exception):
        ProgrammingAIContext(question="q", nonexistent_field="value")


def test_context_provenance_defaults():
    prov = ContextProvenance()
    assert prov.domain_resolved is False
    assert prov.track_resolved is False
    assert prov.course_resolved is False
    assert prov.lesson_resolved is False
    assert prov.topic_resolved is False
    assert prov.student_level_resolved is False
    assert prov.code_provided is False
    assert prov.execution_output_provided is False
    assert prov.missing_fields == []


def test_context_resolution_result_is_valid_true():
    ctx = ProgrammingAIContext(question="q")
    prov = ContextProvenance(domain_resolved=True)
    result = ContextResolutionResult(context=ctx, provenance=prov)
    assert result.is_valid is True


def test_context_resolution_result_is_valid_false():
    ctx = ProgrammingAIContext(question="q")
    prov = ContextProvenance(domain_resolved=False)
    result = ContextResolutionResult(
        context=ctx, provenance=prov, errors=["Domain not supported"]
    )
    assert result.is_valid is False
