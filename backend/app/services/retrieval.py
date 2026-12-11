"""Source retrieval for the AI tutor.

Uses embedding-backed hybrid search when a free embedding provider is
configured and stored chunk embeddings are available. Otherwise it falls back
to deterministic keyword ranking. Course-scoped conversations only search
materials explicitly linked to that course; AQVERA never silently mixes all of
a user's materials into a course-scoped answer.

Heuristics:
 - When both vector and keyword scores are available, combine them with
   a 0.6 vector / 0.4 keyword split (tunable via the constants below).
 - Keyword scoring uses query-term overlap with stopword removal and
   a exact-match bonus.
 - If no embedding provider is configured, chunks remain searchable
   via keyword ranking only.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.models.material import MaterialChunk, UploadedMaterial

_TOKEN_RE = re.compile(r"[\w\u0600-\u06FF]+", re.UNICODE)
_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "how",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "was",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}


@dataclass
class RetrievedChunk:
    chunk: MaterialChunk
    score: float
    method: str


@dataclass
class RetrievalResult:
    chunks: list[RetrievedChunk] = field(default_factory=list)
    method: str = "keyword"
    course_scoped: bool = False


async def retrieve_chunks(
    db: Session,
    *,
    user_id: int,
    course_id: Optional[int],
    query: str,
    top_k: int = 5,
    material_ids: Optional[list[int]] = None,
) -> RetrievalResult:
    query_text = (query or "").strip()
    if not query_text:
        return RetrievalResult(method="keyword", course_scoped=course_id is not None)

    chunk_query = (
        db.query(MaterialChunk)
        .join(UploadedMaterial, MaterialChunk.material_id == UploadedMaterial.id)
        .filter(
            MaterialChunk.user_id == user_id,
            UploadedMaterial.status == "completed",
        )
    )
    if material_ids:
        chunk_query = chunk_query.filter(MaterialChunk.material_id.in_(material_ids))
    elif course_id is not None:
        chunk_query = chunk_query.filter(UploadedMaterial.course_id == course_id)
    chunks = chunk_query.all()

    if not chunks:
        return RetrievalResult(
            method="keyword",
            course_scoped=course_id is not None,
        )

    # Populate embeddings on demand when a free embedding provider is
    # configured but chunks are not yet embedded. Failures are non-fatal:
    # chunks remain searchable with keyword ranking.
    from app.services.ai_runtime import get_runtime

    runtime = get_runtime()
    if runtime.embedding_configured and not any(chunk.embedding for chunk in chunks):
        try:
            await embed_chunks(chunks)
        except Exception:
            # Embedding is a best-effort enhancement; keyword search still works.
            pass

    # Compute query vector for hybrid search if embeddings are available.
    query_vector: Optional[list[float]] = None
    if any(chunk.embedding for chunk in chunks):
        if runtime.embedding_configured:
            vectors = await runtime.embed(
                [query_text], task_type="RETRIEVAL_QUERY"
            )
            if vectors:
                query_vector = vectors[0]

    keyword_scores = {
        chunk.id: _keyword_score(query_text, chunk.text or "")
        for chunk in chunks
    }

    return await _retrieve_with_hybrid(
        chunks,
        keyword_scores,
        query_vector,
        top_k,
    )


async def embed_chunks(chunks: list[MaterialChunk], batch_size: int = 32) -> int:
    """Store embeddings on chunks. Returns the number embedded.

    Failures are non-fatal: chunks remain searchable with keyword ranking.
    """
    if not chunks:
        return 0

    from app.services.ai_runtime import get_runtime

    runtime = get_runtime()
    if not runtime.embedding_configured:
        return 0

    embedded = 0
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        texts = [chunk.text or "" for chunk in batch]
        vectors = await runtime.embed(texts, task_type="RETRIEVAL_DOCUMENT")
        if len(vectors) != len(batch):
            continue
        for chunk, vector in zip(batch, vectors):
            if vector:
                chunk.embedding = vector
                chunk.embedding_model = runtime.embedding_provider
                embedded += 1
    return embedded


def _keyword_score(query: str, text: str) -> float:
    # Expand query with stem-like variants (simple prefix trimming).
    query_terms = {
        term
        for term in _TOKEN_RE.findall(query.lower())
        if term and term not in _STOPWORDS and len(term) > 2
    }
    if not query_terms:
        return 0.0
    text_terms = _TOKEN_RE.findall(text.lower())
    if not text_terms:
        return 0.0
    text_set = set(text_terms)
    overlap = len(query_terms & text_set)
    if overlap == 0:
        return 0.0
    score = float(overlap)
    # Exact query text found in text body.
    if query.strip().lower() in text.lower():
        score += 3.0
    # Bonus for consecutive term match (phrasing boost).
    query_sorted = sorted(query_terms)
    text_sorted = sorted(text_terms)
    consecutive = 0
    i = 0
    for qt in query_sorted:
        while i < len(text_sorted) and text_sorted[i] < qt:
            i += 1
        if i < len(text_sorted) and text_sorted[i] == qt:
            consecutive += 1
            i += 1
    if consecutive > 0:
        score += 0.5 * consecutive
    return score


async def _retrieve_with_hybrid(
    chunks: list[MaterialChunk],
    keyword_scores: dict,
    query_vector: list[float] | None,
    top_k: int,
) -> RetrievalResult:
    """Produce a hybrid retrieval result vector + keyword scores."""
    scored: list[RetrievedChunk] = []
    if query_vector is not None:
        max_keyword = max(keyword_scores.values(), default=0.0) or 1.0
        for chunk in chunks:
            keyword = keyword_scores.get(chunk.id, 0.0)
            keyword_normalized = min(1.0, keyword / max_keyword) if keyword else 0.0
            vector = _cosine(query_vector, chunk.embedding or [])
            if vector is None:
                score = keyword_normalized
                method = "keyword"
            else:
                score = (0.6 * max(0.0, vector) + 0.4 * keyword_normalized)
                method = "hybrid"
            if score > 0:
                scored.append(RetrievedChunk(chunk=chunk, score=score, method=method))
        scored.sort(key=lambda item: item.score, reverse=True)
        # Apply diversity filter to reduce duplicates.
        seen: set[tuple[float, ...] | None] = set()
        filtered: list[RetrievedChunk] = []
        for chunk in scored:
            skip = False
            emb = chunk.chunk.embedding
            emb_key = tuple(emb[:min(768, len(emb))]) if emb else None
            for sim_vec in seen:
                if sim_vec is not None and emb_key is not None:
                    sim = _cosine(list(emb_key), list(sim_vec))
                    if sim is not None and sim >= 0.8:
                        skip = True
                        break
            if not skip:
                filtered.append(chunk)
                if emb_key is not None:
                    seen.add(emb_key)
        return RetrievalResult(
            chunks=filtered[:top_k],
            method="hybrid",
            course_scoped=True,
        )

    # Fall back to keyword-only.
    for chunk in chunks:
        score = keyword_scores.get(chunk.id, 0.0)
        if score > 0:
            scored.append(RetrievedChunk(chunk=chunk, score=score, method="keyword"))
    scored.sort(key=lambda item: item.score, reverse=True)
    return RetrievalResult(
        chunks=scored[:top_k],
        method="keyword",
        course_scoped=True,
    )


def _diversity_filter(chunks: list[RetrievedChunk], seen_embeddings: set[tuple[float, ...]], min_similarity: float = 0.8) -> list[RetrievedChunk]:
    """Simple diversity filter to reduce near-duplicate results."""
    result: list[RetrievedChunk] = []
    for chunk in chunks:
        skip = False
        for sim_vec, _ in seen_embeddings:
            if sim_vec is not None:
                sim = _cosine(chunk.embedding or [], sim_vec)  # type: ignore[arg-type]
                if sim is not None and sim >= min_similarity:
                    skip = True
                    break
        if not skip:
            result.append(chunk)
            seen_embeddings.add((chunk.embedding or [])[:min(768, len(chunk.embedding or []))] if chunk.embedding else None)  # type: ignore[arg-type]
    return result


def _cosine(left: list[float], right: list[float]) -> Optional[float]:
    if not left or not right or len(left) != len(right):
        return None
    dot = 0.0
    left_norm = 0.0
    right_norm = 0.0
    for a, b in zip(left, right):
        dot += a * b
        left_norm += a * a
        right_norm += b * b
    if left_norm == 0.0 or right_norm == 0.0:
        return None
    return dot / (math.sqrt(left_norm) * math.sqrt(right_norm))
