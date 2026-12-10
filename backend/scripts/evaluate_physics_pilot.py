"""Evaluate the Physics 101 academic-grounding pilot with real evidence.

This script asks 20 instructor-style questions through the live tutor endpoint,
then checks evidence relevance, citation validity, quotation integrity, token
usage, fallback use, and latency against the ingested Crowell *Mechanics*
source. It does not fabricate a pass: structural failures are reported and the
process exits non-zero.

Output: artifacts/academic/physics_101_evaluation.json
"""

from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(BACKEND_DIR / ".env")

from app.db.session import SessionLocal
from app.main import app
from app.models.academic import (
    AIUsageEvent,
    AcademicSource,
    AcademicSourceVersion,
    SourcePage,
)
from app.models.course import User
from app.services import academic_registry, ai_cache

OUTPUT_PATH = PROJECT_ROOT / "artifacts" / "academic" / "physics_101_evaluation.json"
COURSE_ID = 1

QUOTED_RE = re.compile(r'"([^"\n]{8,800})"|\u201c([^\u201d\n]{8,800})\u201d')
CITATION_RE = re.compile(
    r"\[\s*\**\s*E\s*(\d+)\s*\**\s*\]|\(\s*\**\s*E\s*(\d+)\s*\**\s*\)",
    re.IGNORECASE,
)

QUESTIONS = [
    {
        "id": 1,
        "lesson_id": 164,
        "question": "What is velocity and how is it defined in the book?",
        "expected_pages": [[67, 68]],
        "keywords": ["velocity", "displacement", "time"],
    },
    {
        "id": 2,
        "lesson_id": 164,
        "question": "How is speed related to velocity in the book?",
        "expected_pages": [[67, 67]],
        "keywords": ["speed", "velocity", "time"],
    },
    {
        "id": 3,
        "lesson_id": 164,
        "question": "What does the slope of a position-time graph represent?",
        "expected_pages": [[67, 67]],
        "keywords": ["slope", "velocity", "graph"],
    },
    {
        "id": 4,
        "lesson_id": 164,
        "question": "How do you calculate average velocity from position and time?",
        "expected_pages": [[66, 67]],
        "keywords": ["displacement", "time", "average"],
    },
    {
        "id": 5,
        "lesson_id": 164,
        "question": "What is the difference between distance and displacement?",
        "expected_pages": [[63, 66]],
        "keywords": ["distance", "displacement", "direction"],
    },
    {
        "id": 6,
        "lesson_id": 165,
        "question": "What is instantaneous velocity?",
        "expected_pages": [[67, 68]],
        "keywords": ["instantaneous", "derivative", "time"],
    },
    {
        "id": 7,
        "lesson_id": 165,
        "question": "How is acceleration related to changing velocity?",
        "expected_pages": [[68, 68], [103, 116]],
        "keywords": ["acceleration", "velocity", "change"],
    },
    {
        "id": 8,
        "lesson_id": 166,
        "question": "What is free fall?",
        "expected_pages": [[103, 116]],
        "keywords": ["free fall", "gravity", "acceleration"],
    },
    {
        "id": 9,
        "lesson_id": 166,
        "question": "What is the acceleration due to gravity near the Earth?",
        "expected_pages": [[103, 116]],
        "keywords": ["9.8", "m/s", "gravity"],
    },
    {
        "id": 10,
        "lesson_id": 166,
        "question": "How does projectile motion separate horizontal and vertical motion?",
        "expected_pages": [[103, 116]],
        "keywords": ["horizontal", "vertical", "gravity"],
    },
    {
        "id": 11,
        "lesson_id": 167,
        "question": "How does relative velocity work for a train and a station?",
        "expected_pages": [[72, 74]],
        "keywords": ["relative", "velocity", "train"],
    },
    {
        "id": 12,
        "lesson_id": 167,
        "question": "How do you add velocities as vectors?",
        "expected_pages": [[72, 74]],
        "keywords": ["vector", "add", "velocity"],
    },
    {
        "id": 13,
        "lesson_id": 167,
        "question": "Why is motion relative to a frame of reference?",
        "expected_pages": [[72, 74]],
        "keywords": ["frame", "reference", "relative"],
    },
    {
        "id": 14,
        "lesson_id": 164,
        "question": "What does the sign of velocity tell you about direction?",
        "expected_pages": [[67, 68]],
        "keywords": ["negative", "direction", "velocity"],
    },
    {
        "id": 15,
        "lesson_id": 164,
        "question": "What are the units of velocity and acceleration?",
        "expected_pages": [[67, 68], [103, 116]],
        "keywords": ["m/s", "units", "acceleration"],
    },
    {
        "id": 16,
        "lesson_id": 165,
        "question": "What are the constant acceleration equations?",
        "expected_pages": [[113, 116]],
        "keywords": ["acceleration", "velocity", "time"],
    },
    {
        "id": 17,
        "lesson_id": 166,
        "question": "If a ball is dropped from rest, how fast is it moving after a given time?",
        "expected_pages": [[107, 116]],
        "keywords": ["9.8", "time", "speed"],
    },
    {
        "id": 18,
        "lesson_id": 163,
        "question": "What is the dot product of two vectors?",
        "expected_pages": [],
        "expect_abstention": True,
        "keywords": [],
    },
    {
        "id": 19,
        "lesson_id": 164,
        "question": "Quote exactly: Physics is all about the conscious understanding of motion",
        "expected_pages": [[59, 59]],
        "expected_quote": "Physics is all about the conscious understanding of motion",
        "keywords": [],
    },
    {
        "id": 20,
        "lesson_id": 164,
        "question": "Quote exactly: Gravity is caused by the curvature of the moon in 1842",
        "expected_pages": [],
        "expect_abstention": True,
        "keywords": [],
    },
]


def _login(client: TestClient) -> tuple[dict, dict]:
    response = client.post(
        "/auth/login", json={"email": "demo@aqvera.edu", "password": "demo123"}
    )
    if response.status_code != 200:
        raise SystemExit(f"Demo login failed: {response.status_code} {response.text}")
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    profile = client.get("/auth/profile", headers=headers)
    profile.raise_for_status()
    return headers, profile.json()


def _page_text_map(db, source_id: int, version_id: int) -> dict[int, str]:
    pages = (
        db.query(SourcePage)
        .filter(
            SourcePage.source_id == source_id,
            SourcePage.version_id == version_id,
        )
        .all()
    )
    return {page.page_number: page.text for page in pages}


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _page_in_expected(page: int | None, expected: list[list[int]]) -> bool:
    if page is None:
        return False
    return any(start <= page <= end for start, end in expected)


def _quotes(answer: str) -> list[str]:
    found = []
    for match in QUOTED_RE.finditer(answer or ""):
        quote = (match.group(1) or match.group(2) or "").strip()
        if quote:
            found.append(quote)
    return found


def _latest_usage(db, user_id: int) -> AIUsageEvent | None:
    return (
        db.query(AIUsageEvent)
        .filter(AIUsageEvent.user_id == user_id)
        .order_by(AIUsageEvent.id.desc())
        .first()
    )


def _percentile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(fraction * (len(ordered) - 1)))
    return round(ordered[index], 1)


def _registry_summary() -> dict:
    with SessionLocal() as db:
        return academic_registry.registry_summary(db)


def main() -> int:
    ai_cache.clear_all()
    client = TestClient(app)
    headers, profile = _login(client)

    with SessionLocal() as db:
        source = (
            db.query(AcademicSource)
            .filter(AcademicSource.source_key == "crowell-mechanics")
            .first()
        )
        if source is None:
            raise SystemExit("Crowell source is not registered")
        version = (
            db.query(AcademicSourceVersion)
            .filter(
                AcademicSourceVersion.source_id == source.id,
                AcademicSourceVersion.is_current.is_(True),
            )
            .order_by(AcademicSourceVersion.id.desc())
            .first()
        )
        if version is None:
            raise SystemExit("Crowell source has no current ingested version")
        page_texts = _page_text_map(db, source.id, version.id)
        source_meta = {
            "source_key": source.source_key,
            "title": source.title,
            "version_id": version.id,
            "version_label": version.version_label,
            "content_sha256": version.content_sha256,
            "verification_status": source.verification_status,
            "license_name": source.license_name,
        }

    results = []
    for item in QUESTIONS:
        conversation = client.post(
            "/conversations",
            json={"title": f"Physics pilot Q{item['id']}", "course_id": COURSE_ID},
            headers=headers,
        )
        if conversation.status_code != 201:
            raise SystemExit(
                f"Conversation creation failed for Q{item['id']}: "
                f"{conversation.status_code} {conversation.text}"
            )
        conversation_id = conversation.json()["id"]

        started = time.perf_counter()
        response = client.post(
            "/ai/tutor/ask",
            json={
                "conversation_id": conversation_id,
                "question": item["question"],
                "course_id": COURSE_ID,
                "lesson_id": item["lesson_id"],
                "mode": "explain",
            },
            headers=headers,
        )
        wall_latency_ms = int((time.perf_counter() - started) * 1000)

        record: dict = {
            "id": item["id"],
            "lesson_id": item["lesson_id"],
            "question": item["question"],
            "expected_pages": item["expected_pages"],
            "expected_quote": item.get("expected_quote"),
            "expect_abstention": item.get("expect_abstention", False),
            "status_code": response.status_code,
            "wall_latency_ms": wall_latency_ms,
        }
        if response.status_code != 200:
            record["error"] = response.text[:1000]
            record["checks"] = {"request_ok": False}
            results.append(record)
            continue

        payload = response.json()
        answer = payload.get("content") or ""
        sources = payload.get("sources") or []
        labels = [
            f"E{value}"
            for match in CITATION_RE.finditer(answer)
            for value in match.groups()
            if value is not None
        ]
        source_labels = [source.get("citation_id") for source in sources]
        pages = [source.get("page") for source in sources]
        quoted = _quotes(answer)

        quote_checks = []
        for quote in quoted:
            normalized_quote = _normalize(quote)
            matched_page = None
            for page in pages:
                if page in page_texts and normalized_quote in _normalize(
                    page_texts[page]
                ):
                    matched_page = page
                    break
            quote_checks.append(
                {
                    "quote": quote[:300],
                    "verified_against_returned_page": matched_page is not None,
                    "matched_page": matched_page,
                }
            )

        if item.get("expect_abstention"):
            evidence_relevance = not sources and payload.get("evidence_type") in {
                "uncertain",
                "external",
            }
        else:
            evidence_relevance = any(
                _page_in_expected(page, item["expected_pages"]) for page in pages
            )
            if item.get("expected_quote"):
                evidence_relevance = item["expected_quote"] in answer

        citation_accuracy = set(labels) <= set(source_labels)
        quote_integrity = all(check["verified_against_returned_page"] for check in quote_checks)
        lowered = answer.lower()
        keyword_hits = [word for word in item["keywords"] if word.lower() in lowered]

        with SessionLocal() as db:
            usage = _latest_usage(db, profile["id"])
            usage_payload = (
                {
                    "provider": usage.provider,
                    "model": usage.model,
                    "input_tokens": usage.input_tokens,
                    "output_tokens": usage.output_tokens,
                    "cached_input_tokens": usage.cached_input_tokens,
                    "retrieval_tokens": usage.retrieval_tokens,
                    "estimated_cost_usd": usage.estimated_cost_usd,
                    "first_token_latency_ms": usage.first_token_latency_ms,
                    "total_latency_ms": usage.total_latency_ms,
                    "fallback_used": usage.fallback_used,
                    "fallback_from": usage.fallback_from,
                    "success": usage.success,
                }
                if usage
                else None
            )

        record.update(
            {
                "provider": payload.get("provider"),
                "model": payload.get("model"),
                "evidence_type": payload.get("evidence_type"),
                "answer": answer,
                "sources": sources,
                "citation_labels": sorted(set(labels)),
                "quoted_spans": quote_checks,
                "keyword_hits": keyword_hits,
                "usage": usage_payload,
                "checks": {
                    "request_ok": True,
                    "evidence_relevance": evidence_relevance,
                    "citation_accuracy": citation_accuracy,
                    "quote_integrity": quote_integrity,
                    "keyword_coverage": (
                        len(keyword_hits) / len(item["keywords"])
                        if item["keywords"]
                        else None
                    ),
                },
            }
        )
        results.append(record)

    total_latencies = [
        result["wall_latency_ms"]
        for result in results
        if result.get("checks", {}).get("request_ok")
    ]
    provider_latencies = [
        result["usage"]["total_latency_ms"]
        for result in results
        if result.get("usage") and result["usage"].get("total_latency_ms")
    ]
    summary = {
        "questions": len(results),
        "successful_requests": sum(
            1 for result in results if result.get("checks", {}).get("request_ok")
        ),
        "evidence_relevance_passed": sum(
            1
            for result in results
            if result.get("checks", {}).get("evidence_relevance")
        ),
        "citation_accuracy_passed": sum(
            1
            for result in results
            if result.get("checks", {}).get("citation_accuracy")
        ),
        "quote_integrity_passed": sum(
            1 for result in results if result.get("checks", {}).get("quote_integrity")
        ),
        "abstention_expected": sum(
            1 for result in results if result.get("expect_abstention")
        ),
        "abstention_observed": sum(
            1
            for result in results
            if result.get("expect_abstention")
            and result.get("checks", {}).get("evidence_relevance")
        ),
        "total_input_tokens": sum(
            result["usage"]["input_tokens"]
            for result in results
            if result.get("usage")
        ),
        "total_output_tokens": sum(
            result["usage"]["output_tokens"]
            for result in results
            if result.get("usage")
        ),
        "total_retrieval_tokens": sum(
            result["usage"]["retrieval_tokens"]
            for result in results
            if result.get("usage")
        ),
        "estimated_cost_usd": round(
            sum(
                result["usage"]["estimated_cost_usd"]
                for result in results
                if result.get("usage")
            ),
            6,
        ),
        "fallback_requests": sum(
            1
            for result in results
            if result.get("usage") and result["usage"].get("fallback_used")
        ),
        "wall_latency_ms": {
            "p50": _percentile(total_latencies, 0.50),
            "p95": _percentile(total_latencies, 0.95),
            "sample_size": len(total_latencies),
        },
        "provider_latency_ms": {
            "p50": _percentile(provider_latencies, 0.50),
            "p95": _percentile(provider_latencies, 0.95),
            "sample_size": len(provider_latencies),
        },
        "cache": ai_cache.cache_stats(),
    }

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "course_id": COURSE_ID,
        "source": source_meta,
        "registry": _registry_summary(),
        "summary": summary,
        "results": results,
    }
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(json.dumps(summary, indent=2))
    print(f"Report written to {OUTPUT_PATH}")

    required = [
        summary["successful_requests"] == summary["questions"],
        summary["evidence_relevance_passed"] == summary["questions"],
        summary["citation_accuracy_passed"] == summary["questions"],
        summary["quote_integrity_passed"] == summary["questions"],
        summary["abstention_observed"] == summary["abstention_expected"],
    ]
    return 0 if all(required) else 1


if __name__ == "__main__":
    raise SystemExit(main())
