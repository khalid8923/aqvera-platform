"""Retrieval evaluation tests for the AI tutor RAG pipeline.

Tests BM25 keyword retrieval quality, course scoping (no cross-user or
cross-course leakage), and edge cases. All tests use in-memory SQLite
fixtures — no live provider calls.
"""

from __future__ import annotations

import sys
import os
from typing import Optional

# Make the project-root `ai/` package importable.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from app.services.retrieval import _keyword_score, retrieve_chunks
from app.db.session import SessionLocal, engine
from app.models.material import MaterialChunk, UploadedMaterial
from sqlalchemy import delete


def _cleanup_tables(db):
    db.execute(delete(MaterialChunk))
    db.execute(delete(UploadedMaterial))
    db.commit()


# ---------------------------------------------------------------------------
# Keyword scoring unit tests (no DB needed)
# ---------------------------------------------------------------------------


def test_keyword_score_empty_query():
    assert _keyword_score("", "some text") == 0.0


def test_keyword_score_empty_text():
    assert _keyword_score("calculus", "") == 0.0


def test_keyword_score_no_overlap():
    assert _keyword_score("calculus", "history and literature") == 0.0


def test_keyword_score_single_overlap():
    score = _keyword_score("calculus", "calculus is the study of change")
    assert score > 0.0


def test_keyword_score_stopwords_removed():
    score_with_stopwords = _keyword_score("the calculus text", "calculus is great text")
    score_without_stopwords = _keyword_score("calculus text", "calculus is great text")
    assert score_with_stopwords == score_without_stopwords


def test_keyword_score_exact_match_bonus():
    score_partial = _keyword_score("calculus", "calculus is great")
    score_exact = _keyword_score("calculus is great", "calculus is great")
    assert score_exact > score_partial


def test_keyword_score_consecutive_terms():
    score_consecutive = _keyword_score("calculus algebra", "calculus and algebra")
    score_scattered = _keyword_score("calculus algebra", "algebra ......... calculus")
    assert score_consecutive >= score_scattered


def test_keyword_score_short_terms_ignored():
    score = _keyword_score("a an", "a an the")
    assert score == 0.0


def test_keyword_score_case_insensitive():
    score_lower = _keyword_score("calculus", "Calculus is great")
    score_upper = _keyword_score("CALCULUS", "calculus is great")
    assert score_lower == score_upper


# ---------------------------------------------------------------------------
# Retrieval integration helpers
# ---------------------------------------------------------------------------


def _make_material(db, user_id: int, course_id: Optional[int], filename: str, status: str = "completed") -> UploadedMaterial:
    material = UploadedMaterial(
        user_id=user_id,
        original_filename=filename,
        stored_filename=filename,
        storage_path=f"/storage/{filename}",
        content_type="text/plain",
        file_size_bytes=100,
        sha256="dummy_hash_" + filename,
        status=status,
        primary_language="en",
        course_id=course_id,
    )
    db.add(material)
    db.flush()
    return material


def _make_chunk(db, material: UploadedMaterial, user_id: int, text: str, chunk_index: int = 0, page: Optional[int] = None, section: Optional[str] = None) -> MaterialChunk:
    chunk = MaterialChunk(
        material_id=material.id,
        user_id=user_id,
        chunk_index=chunk_index,
        text=text,
        section=section,
        page=page,
        word_count=len(text.split()),
    )
    db.add(chunk)
    db.flush()
    return chunk


# ---------------------------------------------------------------------------
# Retrieval integration tests (course scoping)
# ---------------------------------------------------------------------------


def test_retrieval_returns_matching_chunks():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_id = 1
        course_id = 10
        material = _make_material(db, user_id, course_id, "lesson1.txt")
        _make_chunk(db, material, user_id, "Introduction to calculus and algebra fundamentals.")
        _make_chunk(db, material, user_id, "History of ancient civilizations and empires.")
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_id,
            course_id=course_id,
            query="calculus algebra",
            top_k=5,
        ))

        assert len(result.chunks) >= 1
        assert result.method in ("keyword", "hybrid")
        assert result.course_scoped is True
        assert any("calculus" in c.chunk.text.lower() for c in result.chunks)
    finally:
        db.close()


def test_retrieval_course_scoping_no_cross_course():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_id = 1
        course_a = 10
        course_b = 20

        mat_a = _make_material(db, user_id, course_a, "course_a.txt")
        _make_chunk(db, mat_a, user_id, "Course A calculus content only.")

        mat_b = _make_material(db, user_id, course_b, "course_b.txt")
        _make_chunk(db, mat_b, user_id, "Course B history content only.")
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_id,
            course_id=course_a,
            query="calculus",
            top_k=5,
        ))

        assert len(result.chunks) >= 1
        for chunk in result.chunks:
            assert chunk.chunk.material.course_id == course_a
            assert "Course B" not in chunk.chunk.text
    finally:
        db.close()


def test_retrieval_no_cross_user_leakage():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_a = 1
        user_b = 2
        course_id = 10

        mat_a = _make_material(db, user_a, course_id, "user_a.txt")
        _make_chunk(db, mat_a, user_a, "User A private calculus notes.")
        mat_b = _make_material(db, user_b, course_id, "user_b.txt")
        _make_chunk(db, mat_b, user_b, "User B private history notes.")
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_a,
            course_id=course_id,
            query="calculus",
            top_k=5,
        ))

        assert len(result.chunks) >= 1
        for chunk in result.chunks:
            assert chunk.chunk.user_id == user_a
            assert "User B" not in chunk.chunk.text
    finally:
        db.close()


def test_retrieval_empty_results():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_id = 1
        course_id = 10
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_id,
            course_id=course_id,
            query="calculus",
            top_k=5,
        ))

        assert result.chunks == []
        assert result.method in ("keyword", "hybrid")
        assert result.course_scoped is True
    finally:
        db.close()


def test_retrieval_only_completed_materials():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_id = 1
        course_id = 10

        mat_completed = _make_material(db, user_id, course_id, "completed.txt", status="completed")
        _make_chunk(db, mat_completed, user_id, "Completed calculus material.")

        mat_pending = _make_material(db, user_id, course_id, "pending.txt", status="processing")
        _make_chunk(db, mat_pending, user_id, "Pending calculus material.")
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_id,
            course_id=course_id,
            query="calculus",
            top_k=5,
        ))

        assert len(result.chunks) == 1
        assert result.chunks[0].chunk.text == "Completed calculus material."
    finally:
        db.close()


def test_retrieval_material_ids_filter():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_id = 1
        course_id = 10

        mat_a = _make_material(db, user_id, course_id, "a.txt")
        _make_chunk(db, mat_a, user_id, "Material A calculus.")
        mat_b = _make_material(db, user_id, course_id, "b.txt")
        _make_chunk(db, mat_b, user_id, "Material B history.")
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_id,
            course_id=course_id,
            query="calculus",
            top_k=5,
            material_ids=[mat_a.id],
        ))

        assert len(result.chunks) == 1
        assert result.chunks[0].chunk.material_id == mat_a.id
        assert "Material B" not in result.chunks[0].chunk.text
    finally:
        db.close()


def test_retrieval_top_k_limit():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_id = 1
        course_id = 10

        material = _make_material(db, user_id, course_id, "many.txt")
        for i in range(10):
            _make_chunk(db, material, user_id, f"Calculus topic number {i} about derivatives.")
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_id,
            course_id=course_id,
            query="calculus derivatives",
            top_k=3,
        ))

        assert len(result.chunks) <= 3
    finally:
        db.close()


def test_retrieval_empty_query():
    db = SessionLocal()
    try:
        _cleanup_tables(db)
        user_id = 1
        course_id = 10
        db.commit()

        import asyncio
        result = asyncio.run(retrieve_chunks(
            db,
            user_id=user_id,
            course_id=course_id,
            query="",
            top_k=5,
        ))

        assert result.chunks == []
    finally:
        db.close()
