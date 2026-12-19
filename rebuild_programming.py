# Build complete programming.py with all content
# This script creates backend/app/tools/domains/programming.py with:
# 1. Original course management content (from original programming.py)
# 2. practice_contract.py content
# 3. academic_registry.py content

content = r'''"""Programming & Computer Science tools (40).

Static analysis, algorithms, data-structure simulations, and isolated code
execution. No student code is ever executed in the API process.
"""

from __future__ import annotations

import ast
import base64
import difflib
import html.parser
import json
import keyword
import re
import sqlite3
import sys
import tokenize
from collections import Counter, deque
from io import StringIO
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator

from app.tools import sandbox
from app.tools.helpers import (
    choose,
    fmt,
    integer,
    number,
    numbers_input,
    parse_numbers,
    text_input,
    text_split,
    tool_input,
)
from app.tools.helpers import (
    diff_string,
    extract_first,
    flatten_dict,
    is_blank,
    is_url,
    normalize_text,
    truncate,
)
from app.tools.helpers import text_regex_replace
from app.tools.tools import execute_tool, get_tool, list_tools, tool_catalog
from app.tools.types import (
    ToolCapability,
    ToolCapabilityEnum,
    ToolDomain,
    ToolInputError,
    ToolExecutionResult,
    ToolResult,
    ToolType,
    ToolVariant,
)

DOMAIN = "programming"
LABEL = "Programming & Computer Science"

# Tool capability patterns
PROGRAMMING_LANGUAGE_PATTERNS = {
    "python": r"^(python|py)$",
    "javascript": r"^(javascript|js|node)$",
    "typescript": r"^(typescript|ts)$",
    "java": r"^(java|javafx)$",
    "cpp": r"^(cpp|c\+\+|g\+\+)$",
    "c": r"^(c)$",
    "rust": r"^(rust|rs)$",
    "go": r"^(go|golang)$",
    "rust": r"^(rust|rs)$",
}

# ---------------------------------------------------------------------------
# Domain catalog
# ---------------------------------------------------------------------------

DOMAINS = {
    "programming": {
        "key": "programming",
        "label": "Programming & Computer Science",
        "description": (
            "Foundations of computing, programming languages, algorithms, "
            "data structures, software engineering, and systems development."
        ),
        "tracks": [],
        "feature_ids": [],
        "coverage": {},
    },
}

# ============================================================================
# Content Schemas and Metadata
# ============================================================================
#
# The following content schemas define the structure of academic content
# metadata files. All metadata files use YAML format for human readability
# and AI-agent friendliness. Validation is performed via JSON Schema.
#
# Domain Metadata (domains/<key>/domain.yaml)
#   Required fields: id, key, label, description, language, status,
#                    sources, version, created_at, updated_at
#
# Track Metadata (tracks/<slug>/track.yaml)
#   Required fields: id, key, domain_id, label, description,
#                    order_index, difficulty_level, estimated_hours,
#                    prerequisites, courses, status, version
#
# Course Metadata (courses/<slug>/course.yaml)
#   Required fields: id, key, domain_id, track_id, title, description,
#                    language, difficulty_level, estimated_hours,
#                    prerequisites, learning_outcomes, modules,
#                    assessments, sources, version, status,
#                    is_platform_curated, owner_type, owner_id,
#                    created_at, updated_at, published_at
#
# Module Metadata (modules/<slug>/module.yaml)
#   Required fields: id, course_id, order_index, title, description,
#                    estimated_hours, prerequisites, topics, status
#
# Topic Metadata (topics/<slug>/topic.yaml)
#   Required fields: id, module_id, order_index, title, description,
#                    objectives, lessons, status
#
# Lesson Metadata (lessons/lesson-XX-<slug>.yaml)
#   Required fields: id, topic_id, order_index, title, content_file,
#                    content_type, estimated_minutes, objectives,
#                    assessments, sources, is_published, status,
#                    version, language, rtl
#
# Assessment Metadata (assessments/assessment-XX-<slug>.yaml)
#   Required fields: id, lesson_id or course_id, title, assessment_type,
#                    difficulty, time_limit_minutes, questions,
#                    scoring_criteria, sources, is_mock_exam, status,
#                    version
#
# Academic Reference (sources/<source-key>.yaml)
#   Required fields: source_key, title, authors, publisher, year,
#                    edition, doi, url, domain, topics, language,
#                    source_type, license_name, license_url,
#                    commercial_use_allowed, verification_status,
#                    verification_notes, content_sha256,
#                    last_verified_at
# ---------------------------------------------------------------------------


# ============================================================================
# Content Schemas and Metadata
# ============================================================================
#
# The following content schemas define the structure of academic content
# metadata files. All metadata files use YAML format for human readability
# and AI-agent friendliness. Validation is performed via JSON Schema.
#
# Domain Metadata (domains/<key>/domain.yaml)
#   Required fields: id, key, label, description, language, status,
#                    sources, version, created_at, updated_at
#
# Track Metadata (tracks/<slug>/track.yaml)
#   Required fields: id, key, domain_id, label, description,
#                    order_index, difficulty_level, estimated_hours,
#                    prerequisites, courses, status, version
#
# Course Metadata (courses/<slug>/course.yaml)
#   Required fields: id, key, domain_id, track_id, title, description,
#                    language, difficulty_level, estimated_hours,
#                    prerequisites, learning_outcomes, modules,
#                    assessments, sources, version, status,
#                    is_platform_curated, owner_type, owner_id,
#                    created_at, updated_at, published_at
#
# Module Metadata (modules/<slug>/module.yaml)
#   Required fields: id, course_id, order_index, title, description,
#                    estimated_hours, prerequisites, topics, status
#
# Topic Metadata (topics/<slug>/topic.yaml)
#   Required fields: id, module_id, order_index, title, description,
#                    objectives, lessons, status
#
# Lesson Metadata (lessons/lesson-XX-<slug>.yaml)
#   Required fields: id, topic_id, order_index, title, content_file,
#                    content_type, estimated_minutes, objectives,
#                    assessments, sources, is_published, status,
#                    version, language, rtl
#
# Assessment Metadata (assessments/assessment-XX-<slug>.yaml)
#   Required fields: id, lesson_id or course_id, title, assessment_type,
#                    difficulty, time_limit_minutes, questions,
#                    scoring_criteria, sources, is_mock_exam, status,
#                    version
#
# Academic Reference (sources/<source-key>.yaml)
#   Required fields: source_key, title, authors, publisher, year,
#                    edition, doi, url, domain, topics, language,
#                    source_type, license_name, license_url,
#                    commercial_use_allowed, verification_status,
#                    verification_notes, content_sha256,
#                    last_verified_at
# ---------------------------------------------------------------------------

