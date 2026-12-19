"""Programming domain package.

Provides the Programming domain manifest (domain-specific metadata and
configuration) and contracts (Pydantic models and resolution dataclasses) for
the Programming academic domain.

Submodules:
- :mod:`manifest`: ``ProgrammingDomainManifest``, ``PROGRAMMING_TRACKS``,
  ``get_manifest``.
- :mod:`contracts`: ``ProgrammingAIContext``, ``ContextProvenance``,
  ``ContextResolutionResult``.

This package shadows the legacy ``backend/app/tools/domains/programming.py``
module. The legacy file's ``@register`` tool decorators are loaded below so
that all Programming deterministic tools are registered on import.
"""

from __future__ import annotations

from .contracts import (  # noqa: F401
    ContextProvenance,
    ContextResolutionResult,
    ProgrammingAIContext,
)
from .manifest import (  # noqa: F401
    ProgrammingDomainManifest,
    PROGRAMMING_TRACKS,
    get_manifest,
    track_keys,
)

# Load the legacy programming.py module so its @register tool decorators
# execute and register all Programming deterministic tools (PRG-01 through PRG-44).
import importlib.util as _importlib_util

_legacy_spec = _importlib_util.spec_from_file_location(
    "app.tools.domains.programming_legacy",
    "app/tools/domains/programming.py",
)
_legacy_module = _importlib_util.module_from_spec(_legacy_spec)
_legacy_spec.loader.exec_module(_legacy_module)  # noqa: F401

# Re-export all public names from the legacy programming.py module so that
# `from app.tools.domains.programming import <tool_function>` works.
globals().update(
    {
        name: getattr(_legacy_module, name)
        for name in dir(_legacy_module)
        if not name.startswith("_")
    }
)

__all__ = [
    "ProgrammingAIContext",
    "ContextProvenance",
    "ContextResolutionResult",
    "ProgrammingDomainManifest",
    "PROGRAMMING_TRACKS",
    "get_manifest",
    "track_keys",
]
