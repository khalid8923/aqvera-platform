"""Pytest configuration for Programming AI agent tests.

Adds the backend directory to the Python path so that imports like
``app.models.adaptive_learning`` resolve correctly.
"""

import sys
from pathlib import Path

_BACKEND_DIR = str(Path(__file__).resolve().parents[3] / "backend")
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)
