"""Version-aware caches for retrieval, answers, and embeddings.

Every cache key includes the current source-version fingerprint. When a source
version changes, keys no longer match and stale evidence cannot be reused.
Caches are process-local and bounded; they are an optimization, never a source
of truth.
"""

from __future__ import annotations

import hashlib
import threading
import time
from collections import OrderedDict
from typing import Any, Optional


class TTLCache:
    def __init__(self, max_entries: int = 512, ttl_seconds: int = 300) -> None:
        self._max_entries = max_entries
        self._ttl = ttl_seconds
        self._data: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[Any]:
        now = time.monotonic()
        with self._lock:
            entry = self._data.get(key)
            if entry is None:
                self.misses += 1
                return None
            expires_at, value = entry
            if expires_at <= now:
                self._data.pop(key, None)
                self.misses += 1
                return None
            self._data.move_to_end(key)
            self.hits += 1
            return value

    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> None:
        expires_at = time.monotonic() + (ttl_seconds or self._ttl)
        with self._lock:
            self._data[key] = (expires_at, value)
            self._data.move_to_end(key)
            while len(self._data) > self._max_entries:
                self._data.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def stats(self) -> dict:
        with self._lock:
            return {
                "entries": len(self._data),
                "hits": self.hits,
                "misses": self.misses,
                "max_entries": self._max_entries,
                "ttl_seconds": self._ttl,
            }


retrieval_cache = TTLCache(max_entries=256, ttl_seconds=180)
answer_cache = TTLCache(max_entries=256, ttl_seconds=180)
embedding_cache = TTLCache(max_entries=2048, ttl_seconds=3600)


def _digest(*parts: str) -> str:
    hasher = hashlib.sha256()
    for part in parts:
        hasher.update((part or "").encode("utf-8"))
        hasher.update(b"\0")
    return hasher.hexdigest()


def retrieval_key(
    *,
    query: str,
    fingerprint: str,
    course_id: Optional[int],
    lesson_id: Optional[int],
    domain: Optional[str],
    source_keys: Optional[list[str]],
    top_k: int,
) -> str:
    return _digest(
        "retrieval",
        query.strip().lower(),
        fingerprint,
        str(course_id),
        str(lesson_id),
        domain or "",
        ",".join(sorted(source_keys or [])),
        str(top_k),
    )


def answer_key(
    *,
    question: str,
    fingerprint: str,
    course_id: Optional[int],
    lesson_id: Optional[int],
    mode: str,
    student_context: str,
    user_id: Optional[int] = None,
) -> str:
    return _digest(
        "answer",
        question.strip().lower(),
        fingerprint,
        str(course_id),
        str(lesson_id),
        mode,
        student_context,
        str(user_id) if user_id is not None else "anonymous",
    )


def embedding_key(text: str, model: str) -> str:
    return _digest("embedding", model, text)


def clear_all() -> None:
    retrieval_cache.clear()
    answer_cache.clear()
    embedding_cache.clear()


def cache_stats() -> dict:
    return {
        "retrieval": retrieval_cache.stats(),
        "answer": answer_cache.stats(),
        "embedding": embedding_cache.stats(),
    }
