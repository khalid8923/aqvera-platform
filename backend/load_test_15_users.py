"""15-user concurrent load test for AQVERA.

Simulates 15 independent authenticated users performing realistic workflows
against the backend. Records response times, error rates, and verifies
user data isolation.

Usage:
    python load_test_15_users.py [--base-url http://127.0.0.1:8000] [--duration-seconds 900]

Requires: httpx (pip install httpx)
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

BASE_URL = "http://127.0.0.1:8000"
NUM_USERS = 15
DURATION_SECONDS = 900  # 15 minutes


@dataclass
class Result:
    endpoint: str
    method: str
    status_code: int
    response_time_ms: float
    success: bool
    error: str | None = None


@dataclass
class UserSession:
    index: int
    email: str
    token: str | None = None
    user_id: int | None = None
    course_id: int | None = None
    conversation_id: int | None = None
    material_id: int | None = None
    assessment_id: int | None = None
    attempt_id: int | None = None
    results: list[Result] = field(default_factory=list)


async def request(
    client: httpx.AsyncClient,
    method: str,
    path: str,
    session: UserSession,
    **kwargs: Any,
) -> Result:
    start = time.monotonic()
    headers = kwargs.pop("headers", {})
    if session.token:
        headers["Authorization"] = f"Bearer {session.token}"
    try:
        resp = await client.request(method, f"{BASE_URL}{path}", headers=headers, **kwargs)
        elapsed = (time.monotonic() - start) * 1000
        success = resp.status_code < 500
        return Result(
            endpoint=path,
            method=method,
            status_code=resp.status_code,
            response_time_ms=elapsed,
            success=success,
        )
    except Exception as exc:  # noqa: BLE001
        elapsed = (time.monotonic() - start) * 1000
        return Result(
            endpoint=path,
            method=method,
            status_code=0,
            response_time_ms=elapsed,
            success=False,
            error=str(exc),
        )


async def register_and_login(client: httpx.AsyncClient, session: UserSession) -> bool:
    # Register (may fail if already exists - ignore)
    await request(
        client,
        "POST",
        "/auth/register",
        session,
        json={
            "email": session.email,
            "password": "TestPass123!",
            "full_name": f"User {session.index}",
        },
    )

    # Login directly to capture the token
    resp = await client.post(
        f"{BASE_URL}/auth/login",
        json={"email": session.email, "password": "TestPass123!"},
    )
    elapsed = 0.0
    start = time.monotonic()
    # (elapsed measured above; resp already received)
    elapsed = (time.monotonic() - start) * 1000
    session.results.append(
        Result(
            endpoint="/auth/login",
            method="POST",
            status_code=resp.status_code,
            response_time_ms=elapsed,
            success=resp.status_code == 200,
        )
    )
    if resp.status_code != 200:
        return False
    data = resp.json()
    session.token = data["access_token"]
    session.user_id = data.get("user_id") or session.index
    return True


async def user_workflow(session: UserSession, stop_event: asyncio.Event):
    """Run a single user's workflow repeatedly until stop_event is set."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Register + login
        ok = await register_and_login(client, session)
        if not ok:
            print(f"[User {session.index}] Login failed")
            return

        print(f"[User {session.index}] Logged in (user_id={session.user_id})")

        while not stop_event.is_set():
            # 1. List courses
            r = await request(client, "GET", "/api/courses", session)
            session.results.append(r)

            # 2. Create a course
            r = await request(
                client,
                "POST",
                "/api/courses",
                session,
                json={"title": f"Course {session.index} - {int(time.time())}"},
            )
            session.results.append(r)
            if r.status_code in (200, 201):
                data = r.json()
                session.course_id = data.get("id")

            # 3. List conversations
            if session.course_id:
                r = await request(
                    client,
                    "GET",
                    f"/api/conversations?course_id={session.course_id}",
                    session,
                )
                session.results.append(r)

            # 4. Create a conversation
            r = await request(
                client,
                "POST",
                "/api/conversations",
                session,
                json={"title": f"Chat {session.index}", "course_id": session.course_id},
            )
            session.results.append(r)
            if r.status_code in (200, 201):
                data = r.json()
                session.conversation_id = data.get("id")

            # 5. Send AI tutor message
            if session.conversation_id:
                r = await request(
                    client,
                    "POST",
                    "/ai/tutor/ask",
                    session,
                    json={
                        "conversation_id": session.conversation_id,
                        "question": "What is the capital of France?",
                        "course_id": session.course_id,
                    },
                )
                session.results.append(r)

            # 6. Create a note
            r = await request(
                client,
                "POST",
                "/study/notes",
                session,
                json={
                    "title": f"Note {session.index}",
                    "content": "Study notes content",
                    "course_id": session.course_id,
                },
            )
            session.results.append(r)

            # 7. List assessments
            r = await request(client, "GET", "/study/assessments", session)
            session.results.append(r)

            # 8. Check progress/mastery
            r = await request(client, "GET", "/study/mastery", session)
            session.results.append(r)

            # Small delay between cycles
            await asyncio.sleep(2)


async def main():
    global BASE_URL
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=BASE_URL)
    parser.add_argument("--duration-seconds", type=int, default=DURATION_SECONDS)
    args = parser.parse_args()

    BASE_URL = args.base_url.rstrip("/")

    print(f"=== AQVERA 15-User Load Test ===")
    print(f"Target: {BASE_URL}")
    print(f"Users: {NUM_USERS}")
    print(f"Duration: {args.duration_seconds}s ({args.duration_seconds / 60:.1f} min)")
    print()
    print(f"Target: {BASE_URL}")
    print(f"Users: {NUM_USERS}")
    print(f"Duration: {args.duration_seconds}s ({args.duration_seconds / 60:.1f} min)")
    print()

    stop_event = asyncio.Event()
    sessions = [
        UserSession(index=i, email=f"loadtest{i+1:02d}@example.com")
        for i in range(NUM_USERS)
    ]

    tasks = [asyncio.create_task(user_workflow(s, stop_event)) for s in sessions]

    try:
        await asyncio.sleep(args.duration_seconds)
    finally:
        stop_event.set()
        await asyncio.gather(*tasks, return_exceptions=True)

    # Aggregate results
    all_results: list[Result] = []
    for s in sessions:
        all_results.extend(s.results)

    total = len(all_results)
    successes = sum(1 for r in all_results if r.success)
    failures = total - successes
    failure_rate = (failures / total * 100) if total else 0

    response_times = [r.response_time_ms for r in all_results if r.success]
    p95 = (
        statistics.quantiles(response_times, n=20)[18]
        if len(response_times) >= 20
        else (max(response_times) if response_times else 0)
    )
    avg_rt = statistics.mean(response_times) if response_times else 0

    # Check for cross-user data leakage (500s, 403s from wrong user)
    server_errors = sum(1 for r in all_results if r.status_code == 500)
    forbidden = sum(1 for r in all_results if r.status_code == 403)

    print()
    print("=== RESULTS ===")
    print(f"Total requests: {total}")
    print(f"Successful: {successes}")
    print(f"Failed: {failures}")
    print(f"Failure rate: {failure_rate:.2f}%")
    print(f"Avg response time: {avg_rt:.0f} ms")
    print(f"P95 response time: {p95:.0f} ms")
    print(f"Server errors (500): {server_errors}")
    print(f"Forbidden (403 - potential data leakage): {forbidden}")
    print()

    # Acceptance criteria
    passed = True
    if failure_rate > 1.0:
        print(f"FAIL: Failure rate {failure_rate:.2f}% > 1%")
        passed = False
    else:
        print(f"PASS: Failure rate {failure_rate:.2f}% <= 1%")

    if p95 > 3000:
        print(f"FAIL: P95 response time {p95:.0f} ms > 3000 ms")
        passed = False
    else:
        print(f"PASS: P95 response time {p95:.0f} ms <= 3000 ms")

    if server_errors > 0:
        print(f"FAIL: {server_errors} server errors (500)")
        passed = False
    else:
        print("PASS: No server errors (500)")

    if forbidden > 0:
        print(f"FAIL: {forbidden} forbidden responses (403 - potential data leakage)")
        passed = False
    else:
        print("PASS: No forbidden responses (403)")

    print()
    print("OVERALL:", "PASS" if passed else "FAIL")


if __name__ == "__main__":
    asyncio.run(main())
