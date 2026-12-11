"""Core types for the deterministic tool registry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional


class ToolInputError(ValueError):
    """Raised when a tool receives invalid or incomplete input."""


@dataclass(frozen=True)
class ToolField:
    name: str
    label: str
    type: str = "text"
    required: bool = False
    placeholder: Optional[str] = None
    options: Optional[list[dict]] = None
    default: Any = None
    min: Optional[float] = None
    max: Optional[float] = None
    step: Optional[float] = None
    rows: Optional[int] = None
    description: Optional[str] = None

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "name": self.name,
            "label": self.label,
            "type": self.type,
            "required": self.required,
        }
        for key in (
            "placeholder",
            "options",
            "default",
            "min",
            "max",
            "step",
            "rows",
            "description",
        ):
            value = getattr(self, key)
            if value is not None:
                data[key] = value
        return data


Executor = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass
class ToolDefinition:
    id: str
    domain: str
    level: str
    category: str
    name: str
    description: str
    fields: list[ToolField]
    executor: Executor
    has_visualization: bool = False
    supports_save: bool = True
    requires_sandbox: bool = False

    def to_dict(self, *, available: bool, unavailable_reason: Optional[str]) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "domain": self.domain,
            "category": self.category,
            "difficulty": self.level,
            "fields": [f.to_dict() for f in self.fields],
            "available": available,
            "unavailable_reason": unavailable_reason,
            "has_visualization": self.has_visualization,
            "supports_save": self.supports_save,
            "requires_sandbox": self.requires_sandbox,
        }
