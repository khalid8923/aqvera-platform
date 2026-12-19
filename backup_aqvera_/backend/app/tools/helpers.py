"""Validation and formatting helpers shared by all tool domains."""

from __future__ import annotations

import math
import re
from typing import Any, Iterable, Optional

from app.tools.types import ToolInputError


def text_input(
    data: dict[str, Any],
    key: str,
    *,
    default: Optional[str] = None,
    required: bool = False,
    allow_empty: bool = False,
) -> str:
    value = data.get(key, default)
    if value is None:
        if required:
            raise ToolInputError(f"'{key}' is required.")
        return ""
    if not isinstance(value, str):
        value = str(value)
    value = value.strip()
    if required and not value and not allow_empty:
        raise ToolInputError(f"'{key}' is required.")
    return value


def number(
    data: dict[str, Any],
    key: str,
    *,
    default: Optional[float] = None,
    required: bool = False,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> float:
    raw = data.get(key, default)
    if raw is None or raw == "":
        if required:
            raise ToolInputError(f"'{key}' is required.")
        assert default is not None
        raw = default
    try:
        value = float(raw)
    except (TypeError, ValueError) as exc:
        raise ToolInputError(f"'{key}' must be a number.") from exc
    if not math.isfinite(value):
        raise ToolInputError(f"'{key}' must be finite.")
    if min_value is not None and value < min_value:
        raise ToolInputError(f"'{key}' must be at least {min_value}.")
    if max_value is not None and value > max_value:
        raise ToolInputError(f"'{key}' must be at most {max_value}.")
    return value


def integer(
    data: dict[str, Any],
    key: str,
    *,
    default: Optional[int] = None,
    required: bool = False,
    min_value: Optional[int] = None,
    max_value: Optional[int] = None,
) -> int:
    value = number(
        data,
        key,
        default=default,
        required=required,
        min_value=min_value,
        max_value=max_value,
    )
    if abs(value - round(value)) > 1e-9:
        raise ToolInputError(f"'{key}' must be a whole number.")
    return int(round(value))


def boolean(data: dict[str, Any], key: str, *, default: bool = False) -> bool:
    raw = data.get(key, default)
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        return raw.strip().lower() in {"true", "1", "yes", "on"}
    return bool(raw)


def parse_numbers(
    raw: str,
    *,
    label: str = "values",
    allow_empty: bool = False,
    max_items: int = 100_000,
) -> list[float]:
    if raw is None:
        raw = ""
    if isinstance(raw, (list, tuple)):
        items = raw
    else:
        cleaned = re.sub(r"[\[\]{}()]", " ", str(raw))
        items = [part for part in re.split(r"[\s,;]+", cleaned) if part]
    values: list[float] = []
    for item in items:
        if isinstance(item, (int, float)):
            value = float(item)
        else:
            try:
                value = float(str(item))
            except ValueError as exc:
                raise ToolInputError(f"{label} contains a non-numeric value: {item}") from exc
        if not math.isfinite(value):
            raise ToolInputError(f"{label} contains a non-finite value.")
        values.append(value)
    if not values and not allow_empty:
        raise ToolInputError(f"Provide at least one number for {label}.")
    if len(values) > max_items:
        raise ToolInputError(f"{label} is limited to {max_items} values.")
    return values


def numbers_input(
    data: dict[str, Any],
    key: str,
    *,
    label: Optional[str] = None,
    required: bool = True,
    min_items: int = 1,
    max_items: int = 100_000,
) -> list[float]:
    raw = data.get(key)
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        if required:
            raise ToolInputError(f"'{key}' is required.")
        return []
    values = parse_numbers(
        raw,
        label=label or key,
        allow_empty=not required,
        max_items=max_items,
    )
    if len(values) < min_items:
        raise ToolInputError(f"{label or key} needs at least {min_items} values.")
    return values


def parse_matrix(raw: str, *, label: str = "matrix") -> list[list[float]]:
    rows: list[list[float]] = []
    for row_text in str(raw).split(";"):
        row_text = row_text.strip()
        if not row_text:
            continue
        rows.append(parse_numbers(row_text, label=label, max_items=100))
    if not rows:
        raise ToolInputError(f"Provide rows separated by semicolons in {label}.")
    width = len(rows[0])
    if width == 0 or any(len(row) != width for row in rows):
        raise ToolInputError(f"All rows in {label} must have the same number of values.")
    return rows


def choose(value: Any, options: Iterable[str], *, label: str, default: Optional[str] = None) -> str:
    allowed = {str(option) for option in options}
    chosen = str(value if value not in (None, "") else default or "").strip().lower()
    if chosen not in allowed:
        raise ToolInputError(f"{label} must be one of: {', '.join(sorted(allowed))}.")
    return chosen


def result(
    summary: str,
    *,
    formula: Optional[str] = None,
    steps: Optional[list[str]] = None,
    table: Optional[dict[str, Any]] = None,
    data: Optional[dict[str, Any]] = None,
    assumptions: Optional[list[str]] = None,
    warnings: Optional[list[str]] = None,
    visualization: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    return {
        "summary": summary,
        "formula": formula,
        "steps": steps or [],
        "table": table,
        "data": data or {},
        "assumptions": assumptions or [],
        "warnings": warnings or [],
        "visualization": visualization,
    }


def fmt(value: float, digits: int = 6) -> str:
    if value is None:
        return "—"
    if not math.isfinite(value):
        return "∞" if value > 0 else "−∞"
    if value == 0:
        return "0"
    magnitude = abs(value)
    if magnitude >= 1e7 or magnitude < 1e-5:
        return f"{value:.{max(1, digits - 2)}e}"
    rounded = round(value, digits)
    text = f"{rounded:.{digits}f}".rstrip("0").rstrip(".")
    return text or "0"


def pct(value: float | None, digits: int = 2) -> str:
    if value is None:
        return "—"
    return f"{value * 100:.{digits}f}%"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ToolInputError(message)


def text_split(text: str, max_chars: int = 1000) -> list[str]:
    """Split text into chunks of at most ``max_chars`` characters (import-compat stub)."""
    text = text or ""
    if len(text) <= max_chars:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + max_chars])
        start += max_chars
    return chunks


def tool_input(data: dict, key: str, default: Any = None) -> Any:
    """Return the value for ``key`` from ``data`` with a default fallback (import-compat stub)."""
    return data.get(key, default)


def diff_string(original: str, revised: str) -> dict:
    """Produce a simple diff summary between two strings."""
    import difflib

    sm = difflib.SequenceMatcher(None, original or "", revised or "")
    return {
        "ratio": sm.ratio(),
        "added": sum(t[2] - t[1] for t in sm.get_opcodes() if t[0] == "insert"),
        "removed": sum(t[3] - t[2] for t in sm.get_opcodes() if t[0] == "delete"),
        "changed": sum(1 for t in sm.get_opcodes() if t[0] == "replace"),
    }


def extract_first(items: list, default: Any = None) -> Any:
    """Get the first item from a list, or default if empty."""
    if items:
        return items[0]
    return default


def flatten_dict(data: dict, prefix: str = "") -> dict:
    """Flatten a nested dict into a single level with dot-joined keys."""
    flat: dict = {}
    for key, value in (data or {}).items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(flatten_dict(value, full_key))
        else:
            flat[full_key] = value
    return flat


def is_blank(value: Any) -> bool:
    """Return True when ``value`` is None or an empty/whitespace-only string."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    return False


def is_url(value: Any) -> bool:
    """Return True when ``value`` looks like an HTTP/HTTPS URL."""
    if not isinstance(value, str):
        return False
    return value.lower().startswith(("http://", "https://"))


def normalize_text(text: str) -> str:
    """Normalize text: strip, collapse whitespace, lowercase."""
    return " ".join((text or "").strip().lower().split())


def truncate(text: str, max_chars: int = 1000) -> str:
    """Truncate text to at most ``max_chars`` characters."""
    text = text or ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars]
