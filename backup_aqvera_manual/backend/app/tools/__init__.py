"""Deterministic academic tool framework.

Every tool performs a real, testable computation. Tools never use an LLM as
their numerical source of truth. Code execution is only offered through an
isolated Docker sandbox and is reported unavailable when no sandbox image or
daemon is present.
"""

from app.tools.registry import execute_tool, get_tool, list_tools, tool_catalog
from app.tools.types import ToolDefinition, ToolField, ToolInputError

__all__ = [
    "ToolDefinition",
    "ToolField",
    "ToolInputError",
    "execute_tool",
    "get_tool",
    "list_tools",
    "tool_catalog",
]
