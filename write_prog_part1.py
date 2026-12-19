content = '''import ast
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

# ---------------------------------------------------------------------------
# Programmatic language detection
# ---------------------------------------------------------------------------


def detect_language(source_code: str) -> str:
    """Best-effort detection of programming language from source code."""
    code_lower = source_code.lower()

    # Python indicators
    if any(kw in code_lower for kw in ("def ", "import ", "print(", "elif ", "lambda ")):
        return "python"

    # JavaScript indicators
    if any(kw in code_lower for kw in ("function ", "const ", "let ", "var ", "console.log", "=>")):
        return "javascript"

    # TypeScript indicators
    if any(kw in code_lower for kw in ("interface ", "type ", ": string", ": number", ": boolean")):
        return "typescript"

    # Java indicators
    if any(kw in code_lower for kw in ("public class", "private ", "protected ", "static void", "import java.")):
        return "java"

    # C++ indicators
    if any(kw in code_lower for kw in ("#include", "std::", "cout <<", "cin >>", "namespace ")):
        return "cpp"

    # C indicators
    if any(kw in code_lower for kw in ("#include <stdio.h>", "#include <stdlib.h>", "printf(", "scanf(")):
        return "c"

    # Rust indicators
    if any(kw in code_lower for kw in ("fn ", "let mut", "impl ", "trait ", "match ", "unwrap()")):
        return "rust"

    # Go indicators
    if any(kw in code_lower for kw in ("package main", "func ", "import (", "fmt.Println", "var ")):
        return "go"

    return "unknown"


def code_language_from_extension(filename: str) -> str:
    """Detect language from file extension."""
    ext_map = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".java": "java",
        ".cpp": "cpp",
        ".cc": "cpp",
        ".cxx": "cpp",
        ".c": "c",
        "rs": "rust",
        "go": "go",
        "rb": "ruby",
        "php": "php",
        "swift": "swift",
        "kt": "kotlin",
        "scala": "scala",
        "rs": "rust",
    }
    return "unknown"
'''

with open('backend/app/tools/domains/programming.py', 'w') as f:
    f.write(content)

print(f'Part 1 written: {len(content.splitlines())} lines')