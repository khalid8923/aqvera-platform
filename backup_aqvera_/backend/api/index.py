"""Vercel serverless function entry point for the AQVERA FastAPI backend.

Wraps the FastAPI ASGI application in a handler compatible with Vercel Python
Functions (@vercel/python). All routing is handled by FastAPI; this adapter
translates between Vercel's Request/Response model and the ASGI specification.

No provider credentials or secrets are read here — they are sourced from
Vercel environment variables (server-side only) via app.core.config.settings.
"""

from __future__ import annotations

import asyncio
import os
import sys
import concurrent.futures
from io import BytesIO
from urllib.parse import urlencode, urlparse, parse_qsl

# ---------------------------------------------------------------------------
# Make the backend package importable: `from app.main import app`
# ---------------------------------------------------------------------------
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# ---------------------------------------------------------------------------
# Make the `ai` package importable (needed by app.api.voice).
# When deploying from backend/, ai/ lives at backend/ai/.
# ---------------------------------------------------------------------------
ai_dir = os.path.join(backend_dir, "ai")
if os.path.isdir(ai_dir) and backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.main import app as fastapi_app  # noqa: E402
from vercel import Request, Response  # noqa: E402


def _build_scope(request: Request) -> dict:
    parsed = urlparse(request.url)
    path = parsed.path or "/"
    query_string = urlencode(parse_qsl(parsed.query))

    headers = []
    for key, value in dict(request.headers or {}).items():
        headers.append((key.lower().encode("latin-1"), str(value).encode("latin-1")))

    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": request.method or "GET",
        "scheme": "https",
        "path": path,
        "raw_path": path.encode("latin-1"),
        "query_string": query_string.encode("latin-1"),
        "root_path": "",
        "headers": headers,
        "client": ["127.0.0.1", 0],
        "server": ["vercel", 443],
    }


def _get_body(request: Request) -> bytes:
    try:
        raw = request.body
        if raw is None:
            return b""
        if isinstance(raw, bytes):
            return raw
        if isinstance(raw, str):
            return raw.encode("utf-8")
        return bytes(raw)
    except Exception:
        return b""


def handler(request: Request) -> Response:
    scope = _build_scope(request)
    body = _get_body(request)

    status_code = 200
    response_headers: list = []
    response_body_chunks: list = []

    async def receive():
        return {
            "type": "http.request",
            "body": body,
            "more_body": False,
        }

    async def send(message):
        nonlocal status_code, response_headers, response_body_chunks
        if message["type"] == "http.response.start":
            status_code = message["status"]
            response_headers = [
                (k.decode("latin-1"), v.decode("latin-1"))
                for k, v in message.get("headers", [])
            ]
        elif message["type"] == "http.response.body":
            chunk = message.get("body", b"")
            if chunk:
                response_body_chunks.append(chunk)

    def run_in_thread() -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(
                fastapi_app(scope, receive, send)  # type: ignore[misc]
            )
        finally:
            loop.close()

    try:
        # FastAPI is async; Vercel Python handlers are invoked in a sync
        # context. Run the ASGI app in a dedicated thread with its own loop.
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_in_thread)
            future.result()
    except Exception as exc:  # pragma: no cover - defensive
        return Response(
            body=json_error(str(exc)),
            status_code=500,
            headers={"Content-Type": "application/json"},
        )

    headers = {k: v for k, v in response_headers}
    body_bytes = b"".join(response_body_chunks)

    return Response(
        body=body_bytes.decode("utf-8", errors="replace") if body_bytes else "",
        status_code=status_code,
        headers=headers,
    )


def json_error(message: str) -> str:
    import json as _json

    return _json.dumps({"detail": message})
