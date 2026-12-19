"""Registry for all deterministic academic tools."""

from __future__ import annotations

import time
from typing import Any, Callable, Optional

from app.tools.sandbox import sandbox_status
from app.tools.types import ToolDefinition, ToolField, ToolInputError

_TOOLS: dict[str, ToolDefinition] = {}

DOMAINS = [
    {"id": "programming", "label": "Programming"},
    {"id": "statistics", "label": "Probability & Statistics"},
    {"id": "mathematics", "label": "Mathematics"},
    {"id": "physics", "label": "Physics"},
    {"id": "chemistry", "label": "Chemistry"},
    {"id": "biology", "label": "Biology"},
    {"id": "engineering", "label": "Engineering & Applied Technology"},
    {"id": "economics", "label": "Economics, Business & Finance"},
    {"id": "earth_sciences", "label": "Earth & Environmental Sciences"},
    {"id": "linguistics", "label": "Linguistics & Language Sciences"},
    {"id": "ai_systems", "label": "AI Systems"},
]

LEVELS = ["core", "advanced", "expert"]


def register(
    tool_id: str,
    *,
    domain: str,
    level: str,
    category: str,
    name: str,
    description: str,
    fields: list[ToolField],
    has_visualization: bool = False,
    requires_sandbox: bool = False,
) -> Callable[[Callable[[dict], dict]], Callable[[dict], dict]]:
    if level not in LEVELS:
        raise ValueError(f"Invalid level for {tool_id}: {level}")
    if tool_id in _TOOLS:
        # Already registered (e.g., module loaded twice due to package/module shadowing).
        # Return a decorator that passes the function through unchanged.
        def decorator(func: Callable[[dict], dict]) -> Callable[[dict], dict]:
            return func

        return decorator

    def decorator(func: Callable[[dict], dict]) -> Callable[[dict], dict]:
        _TOOLS[tool_id] = ToolDefinition(
            id=tool_id,
            domain=domain,
            level=level,
            category=category,
            name=name,
            description=description,
            fields=fields,
            executor=func,
            has_visualization=has_visualization,
            requires_sandbox=requires_sandbox,
        )
        return func

    return decorator


def _availability(tool: ToolDefinition) -> tuple[bool, Optional[str]]:
    if not tool.requires_sandbox:
        return True, None
    status = sandbox_status()
    if status.available:
        return True, None
    return False, status.reason or "Sandbox execution is unavailable."


def get_tool(tool_id: str) -> Optional[ToolDefinition]:
    return _TOOLS.get(tool_id)


def list_tools(
    *,
    domain: Optional[str] = None,
    level: Optional[str] = None,
    query: Optional[str] = None,
) -> list[ToolDefinition]:
    tools = list(_TOOLS.values())
    if domain:
        tools = [tool for tool in tools if tool.domain == domain]
    if level:
        tools = [tool for tool in tools if tool.level == level]
    if query:
        needle = query.strip().lower()
        tools = [
            tool
            for tool in tools
            if needle in tool.name.lower()
            or needle in tool.description.lower()
            or needle in tool.category.lower()
            or needle in tool.id.lower()
        ]
    domain_order = {item["id"]: index for index, item in enumerate(DOMAINS)}
    level_order = {level_name: index for index, level_name in enumerate(LEVELS)}
    tools.sort(key=lambda t: (domain_order.get(t.domain, 99), level_order.get(t.level, 9), t.name))
    return tools


def tool_catalog(
    *,
    domain: Optional[str] = None,
    level: Optional[str] = None,
    query: Optional[str] = None,
) -> dict:
    tools = []
    categories: dict[tuple[str, str], int] = {}
    for tool in list_tools(domain=domain, level=level, query=query):
        available, reason = _availability(tool)
        tools.append(tool.to_dict(available=available, unavailable_reason=reason))
        key = (tool.domain, tool.category)
        categories[key] = categories.get(key, 0) + 1
    return {
        "tools": tools,
        "domains": DOMAINS,
        "levels": LEVELS,
        "categories": [
            {
                "domain": domain,
                "category": category,
                "label": category.replace("-", " ").title(),
                "count": count,
            }
            for (domain, category), count in sorted(categories.items())
        ],
    }


def execute_tool(tool_id: str, data: Optional[dict[str, Any]]) -> dict:
    tool = get_tool(tool_id)
    if not tool:
        raise ToolInputError(f"Unknown tool: {tool_id}")
    available, reason = _availability(tool)
    if not available:
        return {
            "tool_id": tool.id,
            "status": "unavailable",
            "output": {},
            "error_message": reason,
            "visualization_data": None,
            "available": False,
            "unavailable_reason": reason,
            "execution_time_ms": 0.0,
        }

    started = time.perf_counter()
    try:
        output = tool.executor(data or {})
        if not isinstance(output, dict):
            raise ToolInputError("The tool returned an invalid result.")
        status = "success"
        error_message = None
        # Sandbox executors return an explicit status; surface it honestly.
        if output.get("status") == "unavailable":
            status = "unavailable"
            error_message = output.get("reason") or "Execution is unavailable."
        elif output.get("status") == "error":
            status = "error"
            error_message = output.get("reason") or "Execution failed."
    except ToolInputError as exc:
        status = "error"
        output = {}
        error_message = str(exc)
    except (ValueError, TypeError, ZeroDivisionError, OverflowError) as exc:
        status = "error"
        output = {}
        error_message = str(exc) or "The tool could not process the input."
    elapsed = (time.perf_counter() - started) * 1000.0
    return {
        "tool_id": tool.id,
        "status": status,
        "output": output,
        "error_message": error_message,
        "visualization_data": output.get("visualization") if isinstance(output, dict) else None,
        "available": True,
        "unavailable_reason": None,
        "execution_time_ms": round(elapsed, 2),
    }


# Import domain modules for their registration side effects. This must remain
# at the bottom so `register` is fully defined before modules import it.
from app.tools import domains  # noqa: E402,F401
