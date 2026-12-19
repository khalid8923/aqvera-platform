"""Programming & Computer Science tools (40).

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

from app.tools import sandbox
from app.tools.helpers import (
    choose,
    fmt,
    integer,
    number,
    numbers_input,
    parse_numbers,
    require,
    result,
    text_input,
    diff_string,
    extract_first,
    flatten_dict,
    is_blank,
    is_url,
    normalize_text,
    truncate,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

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


# ============================================================================
# Tool: PRG-01 — Code Explainer
# ============================================================================


def _code_field(name: str = "code", label: str = "Code", field_type: str = "code", required: bool = True, rows: int = 16, default: Optional[str] = None, description: Optional[str] = None):
    from app.tools.types import ToolField

    return ToolField(
        name,
        label,
        field_type,
        required=required,
        rows=rows,
        default=default,
        description=description,
    )


def _parse_python(code: str):
    import ast

    return ast.parse(code)


def _unused_imports(tree: ast.AST) -> list[str]:
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported.add(node.module.split(".")[0])
    used: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            used.add(node.id)
        elif isinstance(node, ast.Attribute):
            used.add(node.attr)
    return sorted(imported - used)


def _max_nesting(tree: ast.AST, depth: int = 0) -> int:
    best = depth
    for child in ast.iter_child_nodes(tree):
        if isinstance(child, (ast.If, ast.For, ast.While, ast.With, ast.Try, ast.FunctionDef, ast.AsyncFunctionDef)):
            best = max(best, _max_nesting(child, depth + 1))
    return best


def _function_lengths(tree: ast.AST) -> list[tuple[str, int]]:
    lengths: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", node.lineno) or node.lineno
            lengths.append((node.name, end - node.lineno + 1))
    return lengths


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


@register(
    "prog-code-explainer",
    domain=DOMAIN,
    level="core",
    category="code-understanding",
    name="Code Explainer",
    description="Explains a Python program's structure: imports, functions, classes, and control flow.",
    fields=[_code_field()],
)
def code_explainer(data: dict) -> dict:
    tree = _parse_python(text_input(data, "code", required=True))
    functions = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    imports = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    loops = sum(isinstance(n, (ast.For, ast.While)) for n in ast.walk(tree))
    branches = sum(isinstance(n, ast.If) for n in ast.walk(tree))
    steps = []
    for node in functions:
        args = ", ".join(arg.arg for arg in node.args.args)
        steps.append(f"Function `{node.name}({args})` starts at line {node.lineno}.")
    for node in classes:
        methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        steps.append(f"Class `{node.name}` defines: {', '.join(methods) or 'no methods'}.")
    return result(
        f"{len(functions)} function(s), {len(classes)} class(es), {len(imports)} import statement(s), "
        f"{loops} loop(s), {branches} branch(es).",
        steps=steps or ["The program has no top-level functions or classes."],
        data={
            "functions": [n.name for n in functions],
            "classes": [n.name for n in classes],
            "imports": _import_names(imports),
            "loops": loops,
            "branches": branches,
        },
        assumptions=["Structural explanation is derived from Python's AST, not from executing the code."],
    )


def _import_names(nodes: list[ast.AST]) -> list[str]:
    names: list[str] = []
    for node in nodes:
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.append(node.module or "")
    return names


@register(
    "prog-syntax-check",
    domain=DOMAIN,
    level="core",
    category="validation",
    name="Syntax Checker",
    description="Checks Python, JSON, or basic JavaScript syntax and reports the exact location of errors.",
    fields=[
        ToolField(
            "language",
            "Language",
            "select",
            required=True,
            options=[
                {"value": "python", "label": "Python"},
                {"value": "json", "label": "JSON"},
                {"value": "javascript", "label": "JavaScript (basic)"},
            ],
            default="python",
        ),
        ToolField("code", "Code", "code", required=True, rows=16),
    ],
)
def syntax_check(data: dict) -> dict:
    language = choose(data.get("language"), ["python", "json", "javascript"], label="Language", default="python")
    code = text_input(data, "code", required=True)
    if language == "python":
        tree = _parse_python(code)
        return result("Python syntax is valid.", data={"statements": len(tree.body)})
    if language == "json":
        try:
            parsed = json.loads(code)
        except json.JSONDecodeError as exc:
            raise ToolInputError(f"JSON error at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
        return result("JSON is valid.", data={"root_type": type(parsed).__name__})
    issues = _javascript_balance(code)
    if issues:
        return result("JavaScript has delimiter issues.", warnings=issues)
    return result(
        "Basic JavaScript delimiter and string check passed. This is not a full parser.",
        assumptions=["JavaScript validation is a lightweight structural check, not a compiler."],
    )


def _javascript_balance(code: str) -> list[str]:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[tuple[str, int]] = []
    issues: list[str] = []
    in_string: Optional[str] = None
    escaped = False
    line = 1
    i = 0
    while i < len(code):
        char = code[i]
        if char == "\n":
            line += 1
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == in_string:
                in_string = None
            i += 1
            continue
        if char in "'\"`":
            in_string = char
        elif char == "/" and i + 1 < len(code) and code[i + 1] == "/":
            while i < len(code) and code[i] != "\n":
                i += 1
            continue
        elif char in "([{":
            stack.append((char, line))
        elif char in ")]}":
            if not stack or stack[-1][0] != pairs[char]:
                issues.append(f"Unmatched '{char}' on line {line}.")
            else:
                stack.pop()
        i += 1
    if in_string:
        issues.append("Unterminated string literal.")
    for opener, opener_line in stack:
        issues.append(f"Unclosed '{opener}' opened on line {opener_line}.")
    return issues


@register(
    "prog-static-analyzer",
    domain=DOMAIN,
    level="core",
    category="code-quality",
    name="Static Analyzer",
    description="Finds unused imports, bare excepts, mutable defaults, eval/exec, and other Python hazards.",
    fields=[_code_field()],
)
def static_analyzer(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    tree = _parse_python(code)
    issues: list[dict[str, Any]] = []
    for name in _unused_imports(tree):
        issues.append({"severity": "warning", "line": None, "message": f"Unused import: {name}"})
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append({"severity": "warning", "line": node.lineno, "message": "Bare except catches every exception."})
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = node.args.defaults + [d for d in node.args.kw_defaults if d is not None]
            for default in defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    issues.append(
                        {
                            "severity": "error",
                            "line": getattr(default, "lineno", node.lineno),
                            "message": f"Mutable default argument in `{node.name}`.",
                        }
                    )
        if isinstance(node, ast.Call):
            name = _call_name(node.func)
            if name in {"eval", "exec", "compile"}:
                issues.append({"severity": "error", "line": node.lineno, "message": f"Dynamic code execution via `{name}`."})
            if name in {"pickle.loads", "yaml.load"}:
                issues.append({"severity": "warning", "line": node.lineno, "message": f"Potentially unsafe deserialization via `{name}`."})
        if isinstance(node, ast.ImportFrom) and any(alias.name == "*" for alias in node.names):
            issues.append({"severity": "warning", "line": node.lineno, "message": "Star import obscures names."})
    table = {
        "columns": ["Severity", "Line", "Message"],
        "rows": [[i["severity"], i["line"] or "—", i["message"]] for i in issues],
    }
    return result(
        f"{len(issues)} issue(s) found." if issues else "No static-analysis issues found.",
        table=table if issues else None,
        data={"issues": issues},
    )


@register(
    "prog-code-metrics",
    domain=DOMAIN,
    level="core",
    category="code-quality",
    name="Code Metrics",
    description="Computes physical/logical lines, comment ratio, function count, and cyclomatic estimate.",
    fields=[_code_field()],
)
def code_metrics(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    tree = _parse_python(code)
    lines = code.splitlines()
    blank = sum(1 for line in lines if not line.strip())
    comments = sum(1 for line in lines if line.strip().startswith("#"))
    logical = len(lines) - blank - comments
    decisions = sum(
        isinstance(node, (ast.If, ast.For, ast.While, ast.And, ast.Or, ast.ExceptHandler, ast.IfExp))
        for node in ast.walk(tree)
    )
    functions = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    longest = _function_lengths(tree)[:8]
    return result(
        f"{logical} logical line(s), {len(functions)} function(s), estimated cyclomatic complexity {decisions + 1}.",
        table={
            "columns": ["Metric", "Value"],
            "rows": [
                ["Physical lines", len(lines)],
                ["Blank lines", blank],
                ["Comment lines", comments],
                ["Logical lines", logical],
                ["Functions", len(functions)],
                ["Classes", len(classes)],
                ["Estimated cyclomatic complexity", decisions + 1],
                ["Maximum nesting depth", _max_nesting(tree)],
            ],
        },
        data={"longest_functions": [{"name": n, "lines": length} for n, length in longest]},
        assumptions=["Cyclomatic complexity is estimated from decision nodes, not a control-flow graph."],
    )


@register(
    "prog-complexity-estimator",
    domain=DOMAIN,
    level="core",
    category="algorithms",
    name="Complexity Estimator",
    description="Heuristically estimates time complexity from loop nesting and recursion in Python code.",
    fields=[_code_field()],
)
def complexity_estimator(data: dict) -> dict:
    tree = _parse_python(text_input(data, "code", required=True))
    max_loop_depth = 0
    recursive: list[str] = []

    def walk(node: ast.AST, loop_depth: int, func_name: Optional[str]) -> None:
        nonlocal max_loop_depth
        current_func = func_name
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            current_func = node.name
        if isinstance(node, (ast.For, ast.While)):
            loop_depth += 1
            max_loop_depth = max(max_loop_depth, loop_depth)
        if isinstance(node, ast.Call) and current_func and _call_name(node.func) == current_func:
            recursive.append(current_func)
        for child in ast.iter_child_nodes(node):
            walk(child, loop_depth, current_func)

    walk(tree, 0, None)
    if recursive:
        complexity = "O(2^n) or deeper (recursive calls detected)"
    elif max_loop_depth >= 3:
        complexity = f"O(n^{max_loop_depth})"
    elif max_loop_depth == 2:
        complexity = "O(n^2)"
    elif max_loop_depth == 1:
        complexity = "O(n)"
    else:
        complexity = "O(1)"
    halves = any(
        isinstance(node, ast.AugAssign)
        and isinstance(node.op, (ast.FloorDiv, ast.Div))
        and isinstance(node.target, ast.Name)
        and node.target.id in {"n", "size", "length"}
        for node in ast.walk(tree)
    )
    if max_loop_depth == 1 and halves:
        complexity = "O(log n)"
    return result(
        f"Estimated time complexity: {complexity}.",
        data={"complexity": complexity, "max_loop_depth": max_loop_depth, "recursive_functions": sorted(set(recursive))},
        assumptions=["This is a static heuristic; it cannot replace measurement on real input sizes."],
    )


@register(
    "prog-refactor-suggestions",
    domain=DOMAIN,
    level="core",
    category="code-quality",
    name="Refactoring Advisor",
    description="Suggests concrete refactorings based on function length, nesting, naming, and code smells.",
    fields=[_code_field()],
)
def refactor_suggestions(data: dict) -> dict:
    tree = _parse_python(text_input(data, "code", required=True))
    suggestions: list[str] = []
    for name, length in _function_lengths(tree):
        if length > 40:
            suggestions.append(f"Split `{name}` ({length} lines) into smaller functions with one responsibility each.")
    nesting = _max_nesting(tree)
    if nesting >= 4:
        suggestions.append(f"Reduce nesting (depth {nesting}) with early returns or extracted helpers.")
    if _unused_imports(tree):
        suggestions.append(f"Remove unused imports: {', '.join(_unused_imports(tree))}.")
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if len(node.args.args) > 5:
                suggestions.append(f"`{node.name}` takes {len(node.args.args)} parameters; group related values into a dataclass.")
            if not ast.get_docstring(node):
                suggestions.append(f"Add a docstring to `{node.name}` describing inputs and outputs.")
    if not suggestions:
        suggestions.append("No obvious structural refactoring is needed for this snippet.")
    return result(
        f"{len(suggestions)} refactoring suggestion(s).",
        steps=suggestions,
        assumptions=["Suggestions are style and maintainability heuristics, not correctness proofs."],
    )


@register(
    "prog-test-generator",
    domain=DOMAIN,
    level="core",
    category="testing",
    name="Pytest Skeleton Generator",
    description="Generates a runnable pytest skeleton for each top-level function signature.",
    fields=[_code_field(), ToolField("module_name", "Module name", "text", default="module")],
)
def test_generator(data: dict) -> dict:
    tree = _parse_python(text_input(data, "code", required=True))
    module = text_input(data, "module_name", default="module").replace(".py", "") or "module"
    functions = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("_")]
    if not functions:
        raise ToolInputError("No public top-level functions were found to test.")
    lines = [f"from {module} import " + ", ".join(n.name for n in functions), "", ""]
    for node in functions:
        args = [arg.arg for arg in node.args.args]
        literal_args = ", ".join(f"{arg}=None" for arg in args)
        lines.extend(
            [
                f"def test_{node.name}_smoke():",
                f"    result = {node.name}({literal_args})",
                "    assert result is not None",
                "",
                "",
            ]
        )
    code = "\n".join(lines).rstrip() + "\n"
    return result(
        f"Generated a pytest skeleton for {len(functions)} function(s).",
        steps=["Replace the placeholder arguments and assertions with meaningful expected values."],
        data={"test_code": code},
    )


@register(
    "prog-style-lint",
    domain=DOMAIN,
    level="core",
    category="code-quality",
    name="Style Linter",
    description="Checks line length, tabs, trailing whitespace, spacing, and naming conventions.",
    fields=[_code_field(), ToolField("max_line_length", "Maximum line length", "number", default=88, min=40, max=200)],
)
def style_lint(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    max_length = integer(data, "max_line_length", default=88, min_value=40, max_value=200)
    issues = []
    for index, line in enumerate(code.splitlines(), start=1):
        if len(line) > max_length:
            issues.append({"line": index, "message": f"Line is {len(line)} characters (limit {max_length})."})
        if "\t" in line:
            issues.append({"line": index, "message": "Tab indentation found."})
        if line != line.rstrip():
            issues.append({"line": index, "message": "Trailing whitespace."})
        if re.search(r",\S", line) and "http" not in line:
            issues.append({"line": index, "message": "Missing space after comma."})
    tree = _parse_python(code)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not re.match(r"^[a-z_][a-z0-9_]*$", node.name):
            issues.append({"line": node.lineno, "message": f"Function name `{node.name}` is not snake_case."})
        if isinstance(node, ast.ClassDef) and not re.match(r"^[A-Z][A-Za-z0-9]*$", node.name):
            issues.append({"line": node.lineno, "message": f"Class name `{node.name}` is not PascalCase."})
    return result(
        f"{len(issues)} style issue(s)." if issues else "No style issues found.",
        table={"columns": ["Line", "Issue"], "rows": [[i["line"], i["message"]] for i in issues]} if issues else None,
        data={"issues": issues},
    )


@register(
    "prog-import-analyzer",
    domain=DOMAIN,
    level="core",
    category="code-understanding",
    name="Import Analyzer",
    description="Classifies imports as standard library, third-party, or local and flags unused imports.",
    fields=[_code_field()],
)
def import_analyzer(data: dict) -> dict:
    tree = _parse_python(text_input(data, "code", required=True))
    stdlib = set(sys.stdlib_module_names)
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                kind = "standard library" if root in stdlib else "third-party"
                rows.append([alias.name, kind, "—"])
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            root = module.split(".")[0]
            kind = "local/relative" if node.level else ("standard library" if root in stdlib else "third-party")
            for alias in node.names:
                rows.append([f"{module}.{alias.name}", kind, alias.asname or alias.name])
    unused = set(_unused_imports(tree))
    for row in rows:
        if row[2] in unused or row[0].split(".")[0] in unused:
            row[2] = (row[2] + " (unused)").strip()
    return result(
        f"{len(rows)} imported name(s); {len(unused)} unused module name(s).",
        table={"columns": ["Import", "Kind", "Binding"], "rows": rows} if rows else None,
        data={"unused": sorted(unused)},
    )


@register(
    "prog-signature-extractor",
    domain=DOMAIN,
    level="core",
    category="code-understanding",
    name="Signature Extractor",
    description="Extracts function signatures, defaults, return annotations, and docstrings.",
    fields=[_code_field()],
)
def signature_extractor(data: dict) -> dict:
    tree = _parse_python(text_input(data, "code", required=True))
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if isinstance(node, ast.ClassDef):
                rows.append([node.name, "class", "—", "—", (ast.get_docstring(node) or "").split("\n")[0]])
                continue
            signature = f"{node.name}({', '.join(arg.arg for arg in node.args.args)})"
            returns = ast.unparse(node.returns) if node.returns else "—"
            doc = (ast.get_docstring(node) or "").split("\n")[0] or "—"
            rows.append([node.name, "async function" if isinstance(node, ast.AsyncFunctionDef) else "function", signature, returns, doc])
    return result(
        f"Found {len(rows)} definition(s).",
        table={"columns": ["Name", "Kind", "Signature", "Returns", "Docstring"], "rows": rows},
    )


@register(
    "prog-json-validator",
    domain=DOMAIN,
    level="core",
    category="validation",
    name="JSON Inspector",
    description="Validates JSON and reports structure, depth, key counts, and value types.",
    fields=[ToolField("json_text", "JSON", "code", required=True, rows=14, default='{"name": "AQVERA", "items": [1, 2, 3]}')],
)
def json_validator(data: dict) -> dict:
    raw = text_input(data, "json_text", required=True)
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ToolInputError(f"JSON error at line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    stats = {"objects": 0, "arrays": 0, "strings": 0, "numbers": 0, "booleans": 0, "nulls": 0}
    max_depth = 0

    def walk(value: Any, depth: int) -> None:
        nonlocal max_depth
        max_depth = max(max_depth, depth)
        if isinstance(value, dict):
            stats["objects"] += 1
            for item in value.values():
                walk(item, depth + 1)
        elif isinstance(value, list):
            stats["arrays"] += 1
            for item in value:
                walk(item, depth + 1)
        elif isinstance(value, str):
            stats["strings"] += 1
        elif isinstance(value, bool):
            stats["booleans"] += 1
        elif isinstance(value, (int, float)):
            stats["numbers"] += 1
        elif value is None:
            stats["nulls"] += 1

    walk(parsed, 1)
    return result(
        f"Valid JSON with maximum depth {max_depth}.",
        table={"columns": ["Type", "Count"], "rows": [[k, v] for k, v in stats.items()]},
        data={"max_depth": max_depth, "root_type": type(parsed).__name__},
    )


@register(
    "prog-regex-tester",
    domain=DOMAIN,
    level="core",
    category="validation",
    name="Regex Tester",
    description="Tests a regular expression against text, showing matches, groups, and an optional replacement.",
    fields=[
        ToolField("pattern", "Pattern", "text", required=True, default=r"\b\w+@\w+\.\w+\b"),
        ToolField("text", "Text", "text", required=True, rows=8, default="Contact ada@example.com or grace@navy.mil"),
        ToolField("replacement", "Replacement (optional)", "text", placeholder="[email]"),
    ],
)
def regex_tester(data: dict) -> dict:
    pattern = text_input(data, "pattern", required=True)
    text = text_input(data, "text", required=True, allow_empty=True)
    replacement = text_input(data, "replacement", allow_empty=True)
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        raise ToolInputError(f"Invalid regular expression: {exc}") from exc
    matches = list(compiled.finditer(text))
    rows = []
    for index, match in enumerate(matches[:100], start=1):
        rows.append([index, match.group(0), f"{match.start()}–{match.end()}", str(match.groups())])
    replaced = compiled.sub(replacement, text) if replacement else None
    return result(
        f"{len(matches)} match(es) found.",
        table={"columns": ["#", "Match", "Span", "Groups"], "rows": rows} if rows else None,
        data={"matches": [m.group(0) for m in matches[:100]], "replaced": replaced},
    )


@register(
    "prog-sql-playground",
    domain=DOMAIN,
    level="core",
    category="sql",
    name="SQL Playground",
    description="Runs read-only SQL against an in-memory SQLite database with demo academic tables.",
    fields=[
        ToolField("query", "SQL query", "sql", required=True, rows=10, default="SELECT name, gpa FROM students ORDER BY gpa DESC LIMIT 5;"),
        ToolField(
            "setup_sql",
            "Optional schema/data SQL",
            "code",
            rows=8,
            description="CREATE/INSERT statements only. Runs in a disposable in-memory database.",
        ),
    ],
)
def sql_playground(data: dict) -> dict:
    query = text_input(data, "query", required=True).strip().rstrip(";")
    setup = text_input(data, "setup_sql", allow_empty=True)
    forbidden = re.compile(r"\b(ATTACH|DETACH|PRAGMA|VACUUM|REINDEX|LOAD_EXTENSION)\b", re.I)
    write_keywords = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE)\b", re.I)
    if forbidden.search(query):
        raise ToolInputError("Only read-only queries are allowed in the SQL playground.")
    if write_keywords.search(query):
        raise ToolInputError("The query editor is read-only. Use setup SQL for schema and demo data.")
    if not re.match(r"^(SELECT|WITH|EXPLAIN)\b", query, re.I):
        raise ToolInputError("Query must start with SELECT, WITH, or EXPLAIN.")
    if ";" in query:
        raise ToolInputError("Run one read-only statement at a time.")
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(
            """
            CREATE TABLE students (id INTEGER PRIMARY KEY, name TEXT, major TEXT, gpa REAL, year INTEGER);
            CREATE TABLE courses (id INTEGER PRIMARY KEY, title TEXT, credits INTEGER, department TEXT);
            CREATE TABLE enrollments (student_id INTEGER, course_id INTEGER, grade REAL);
            INSERT INTO students VALUES
              (1,'Ada','Computer Science',3.9,3),(2,'Grace','Mathematics',3.7,4),
              (3,'Alan','Computer Science',3.4,2),(4,'Katherine','Physics',3.8,4),
              (5,'Linus','Computer Science',3.1,1);
            INSERT INTO courses VALUES
              (1,'Algorithms',4,'CS'),(2,'Linear Algebra',3,'MATH'),
              (3,'Quantum Mechanics',4,'PHYS'),(4,'Databases',3,'CS');
            INSERT INTO enrollments VALUES
              (1,1,95),(1,2,91),(2,2,88),(3,1,84),(4,3,93),(5,4,79);
            """
        )
        if setup:
            if re.search(r"\b(ATTACH|DETACH|VACUUM|LOAD_EXTENSION)\b", setup, re.I):
                raise ToolInputError("Setup SQL contains a disallowed statement.")
            conn.executescript(setup)
        try:
            cursor = conn.execute(query)
        except sqlite3.Error as exc:
            raise ToolInputError(f"SQL error: {exc}") from exc
        columns = [description[0] for description in cursor.description or []]
        rows = cursor.fetchmany(200)
        return result(
            f"Query returned {len(rows)} row(s).",
            table={"columns": columns, "rows": [list(row) for row in rows]} if columns else None,
            data={"row_count": len(rows), "columns": columns},
            assumptions=["Runs in a temporary in-memory SQLite database; no real application data is accessible."],
        )
    finally:
        conn.close()


class _HTMLAudit(html.parser.HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, int]] = []
        self.errors: list[str] = []
        self.tags: Counter[str] = Counter()
        self.images_without_alt = 0
        self.headings: list[str] = []
        self.links_without_text = 0
        self._in_link = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        self.tags[tag] += 1
        attr_map = dict(attrs)
        if tag == "img" and not attr_map.get("alt"):
            self.images_without_alt += 1
        if tag == "a":
            self._in_link = True
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append(tag)
        if tag not in self.VOID:
            self.stack.append((tag, self.getpos()[0]))

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._in_link = False
        if tag in self.VOID:
            return
        if not self.stack:
            self.errors.append(f"Closing </{tag}> without an open tag.")
            return
        open_tag, line = self.stack.pop()
        if open_tag != tag:
            self.errors.append(f"Expected </{open_tag}> (opened line {line}) but found </{tag}>.")


@register(
    "prog-html-validator",
    domain=DOMAIN,
    level="core",
    category="web",
    name="HTML Auditor",
    description="Checks HTML tag balance, image alt text, heading order, and basic accessibility signals.",
    fields=[ToolField("html_text", "HTML", "code", required=True, rows=14, default='<main><h1>Title</h1><img src="x.png" alt="Diagram"></main>')],
)
def html_validator(data: dict) -> dict:
    parser = _HTMLAudit()
    parser.feed(text_input(data, "html_text", required=True))
    for tag, line in parser.stack:
        parser.errors.append(f"Unclosed <{tag}> opened on line {line}.")
    if parser.images_without_alt:
        parser.errors.append(f"{parser.images_without_alt} image(s) are missing alt text.")
    if parser.headings and parser.headings[0] != "h1":
        parser.errors.append("The first heading is not an h1.")
    if parser.headings.count("h1") > 1:
        parser.errors.append("More than one h1 element found.")
    return result(
        f"{len(parser.errors)} issue(s); {sum(parser.tags.values())} tag(s) inspected." if parser.errors else "HTML structure passed basic checks.",
        table={"columns": ["Issue"], "rows": [[issue] for issue in parser.errors]} if parser.errors else None,
        data={"tag_counts": dict(parser.tags), "issues": parser.errors},
        assumptions=["This is a structural/accessibility audit, not W3C validation."],
    )


@register(
    "prog-css-analyzer",
    domain=DOMAIN,
    level="core",
    category="web",
    name="CSS Analyzer",
    description="Counts CSS rules/declarations, finds duplicate selectors, !important usage, and empty rules.",
    fields=[ToolField("css", "CSS", "code", required=True, rows=14, default=".card { color: #101d2b; padding: 16px; }")],
)
def css_analyzer(data: dict) -> dict:
    css = text_input(data, "css", required=True)
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    selectors = [selector.strip() for selector, _ in rules]
    duplicates = [selector for selector, count in Counter(selectors).items() if count > 1]
    declarations = 0
    empty_rules = 0
    important = 0
    properties: Counter[str] = Counter()
    for _, body in rules:
        declarations_list = [part for part in body.split(";") if part.strip()]
        if not declarations_list:
            empty_rules += 1
        declarations += len(declarations_list)
        for declaration in declarations_list:
            if "!" in declaration and "important" in declaration.lower():
                important += 1
            if ":" in declaration:
                properties[declaration.split(":", 1)[0].strip().lower()] += 1
    issues = []
    if duplicates:
        issues.append(f"Duplicate selectors: {', '.join(duplicates)}")
    if important:
        issues.append(f"{important} declaration(s) use !important.")
    if empty_rules:
        issues.append(f"{empty_rules} empty rule(s).")
    return result(
        f"{len(rules)} rule(s), {declarations} declaration(s).",
        table={"columns": ["Selector", "Declarations"], "rows": [[s, len([d for d in b.split(';') if d.strip()])] for s, b in rules[:100]]},
        data={"issues": issues, "top_properties": properties.most_common(10)},
    )


@register(
    "prog-js-static-check",
    domain=DOMAIN,
    level="core",
    category="web",
    name="JavaScript Static Check",
    description="Runs structural JavaScript checks: delimiters, var usage, loose equality, eval, and debug statements.",
    fields=[ToolField("code", "JavaScript", "code", required=True, rows=14, default="const add = (a, b) => a + b;")],
)
def js_static_check(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    issues = _javascript_balance(code)
    if re.search(r"\bvar\s+", code):
        issues.append("`var` found; prefer `let`/`const`.")
    if re.search(r"[^=!]==[^=]", code):
        issues.append("Loose equality (==) found; prefer ===.")
    if re.search(r"\beval\s*\(", code):
        issues.append("eval() usage is unsafe.")
    if re.search(r"console\.(log|debug)\s*\(", code):
        issues.append("Debug console statement found.")
    if re.search(r"\bdebugger\b", code):
        issues.append("debugger statement found.")
    return result(
        f"{len(issues)} issue(s) found." if issues else "No structural issues found.",
        steps=issues,
        data={"issues": issues},
        assumptions=["This is a static heuristic, not a JavaScript parser or type checker."],
    )


@register(
    "prog-diff-viewer",
    domain=DOMAIN,
    level="core",
    category="code-understanding",
    name="Diff Viewer",
    description="Produces a unified diff with added/removed line statistics between two texts.",
    fields=[
        ToolField("old_text", "Original", "code", required=True, rows=10),
        ToolField("new_text", "Revised", "code", required=True, rows=10),
    ],
)
def diff_viewer(data: dict) -> dict:
    old = text_input(data, "old_text", required=True, allow_empty=True)
    new = text_input(data, "new_text", required=True, allow_empty=True)
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), fromfile="original", tofile="revised", lineterm=""))
    added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
    return result(
        f"{added} line(s) added, {removed} line(s) removed.",
        data={"diff": "\n".join(diff) if diff else "No differences.", "added": added, "removed": removed},
    )


@register(
    "prog-base-converter",
    domain=DOMAIN,
    level="core",
    category="fundamentals",
    name="Base Converter",
    description="Converts an integer between bases 2 and 36 and shows the digit-by-digit expansion.",
    fields=[
        ToolField("value", "Value", "text", required=True, default="255"),
        ToolField("from_base", "From base", "number", required=True, default=10, min=2, max=36),
        ToolField("to_base", "To base", "number", required=True, default=2, min=2, max=36),
    ],
)
def base_converter(data: dict) -> dict:
    raw = text_input(data, "value", required=True).replace("_", "").upper()
    from_base = integer(data, "from_base", default=10, min_value=2, max_value=36)
    to_base = integer(data, "to_base", default=2, min_value=2, max_value=36)
    digits = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    sign = -1 if raw.startswith("-") else 1
    raw = raw.lstrip("+-")
    if not raw:
        raise ToolInputError("Provide a value to convert.")
    number_value = 0
    for char in raw:
        if char not in digits[:from_base]:
            raise ToolInputError(f"Digit '{char}' is invalid in base {from_base}.")
        number_value = number_value * from_base + digits.index(char)
    number_value *= sign
    if number_value == 0:
        converted = "0"
    else:
        n = abs(number_value)
        out_digits = []
        while n:
            n, remainder = divmod(n, to_base)
            out_digits.append(digits[remainder])
        converted = ("-" if number_value < 0 else "") + "".join(reversed(out_digits))
    return result(
        f"{raw} in base {from_base} equals {converted} in base {to_base}.",
        formula="Repeated division by the target base, collecting remainders.",
        data={"decimal": number_value, "converted": converted},
    )


@register(
    "prog-bitwise-calculator",
    domain=DOMAIN,
    level="core",
    category="fundamentals",
    name="Bitwise Calculator",
    description="Performs bitwise AND/OR/XOR/shifts and shows binary/hex representations.",
    fields=[
        ToolField("a", "First integer", "number", required=True, default=12),
        ToolField("b", "Second integer", "number", required=True, default=10),
        ToolField(
            "operation",
            "Operation",
            "select",
            required=True,
            default="and",
            options=[
                {"value": "and", "label": "AND"},
                {"value": "or", "label": "OR"},
                {"value": "xor", "label": "XOR"},
                {"value": "lshift", "label": "Left shift"},
                {"value": "rshift", "label": "Right shift"},
            ],
        ),
    ],
)
def bitwise_calculator(data: dict) -> dict:
    a = integer(data, "a", required=True)
    b = integer(data, "b", required=True, min_value=0)
    operation = choose(data.get("operation"), ["and", "or", "xor", "lshift", "rshift"], label="Operation", default="and")
    if operation == "and":
        value = a & b
    elif operation == "or":
        value = a | b
    elif operation == "xor":
        value = a ^ b
    elif operation == "lshift":
        require(b <= 63, "Shift amount is too large.")
        value = a << b
    else:
        require(b <= 63, "Shift amount is too large.")
        value = a >> b
    return result(
        f"{operation.upper()} result: {value}.",
        table={
            "columns": ["Value", "Decimal", "Binary", "Hex"],
            "rows": [
                ["a", a, format(a & 0xFFFFFFFF, "032b"), hex(a & 0xFFFFFFFF)],
                ["b", b, format(b & 0xFFFFFFFF, "032b"), hex(b & 0xFFFFFFFF)],
                ["result", value, format(value & 0xFFFFFFFF, "032b"), hex(value & 0xFFFFFFFF)],
            ],
        },
        data={"result": value, "bit_length": value.bit_length()},
    )


@register(
    "prog-unicode-inspector",
    domain=DOMAIN,
    level="core",
    category="fundamentals",
    name="Unicode Inspector",
    description="Inspects characters or a code point: name, category, UTF-8 bytes, and HTML entity.",
    fields=[ToolField("text", "Text or code point", "text", required=True, default="A∑🚀", description="Enter text, or U+1F680, or 128640.")],
)
def unicode_inspector(data: dict) -> dict:
    import unicodedata

    raw = text_input(data, "text", required=True)
    characters: list[str]
    match = re.fullmatch(r"(?:U\+|0x)?([0-9A-Fa-f]{2,6})", raw)
    if match and (raw.upper().startswith("U+") or raw.lower().startswith("0x") or raw.isdigit() and int(raw) > 127):
        characters = [chr(int(match.group(1), 16 if not raw.isdigit() else 10))]
    else:
        characters = list(raw)
    rows = []
    for char in characters[:200]:
        rows.append(
            [
                char,
                f"U+{ord(char):04X}",
                unicodedata.name(char, "UNKNOWN"),
                unicodedata.category(char),
                " ".join(f"{byte:02X}" for byte in char.encode("utf-8")),
                f"&#x{ord(char):X};",
            ]
        )
    return result(
        f"Inspected {len(rows)} character(s).",
        table={"columns": ["Char", "Code point", "Name", "Category", "UTF-8", "HTML"], "rows": rows},
        data={"codepoints": [ord(char) for char in characters[:200]]},
    )


# ---------------------------------------------------------------------------
# Advanced algorithms and data structures
# ---------------------------------------------------------------------------


@register(
    "prog-sort-visualizer",
    domain=DOMAIN,
    level="advanced",
    category="algorithms",
    name="Sorting Visualizer",
    description="Produces a step-by-step trace of bubble, insertion, selection, merge, or quick sort.",
    fields=[
        ToolField("values", "Values", "text", required=True, default="5, 2, 9, 1, 5, 6"),
        ToolField(
            "algorithm",
            "Algorithm",
            "select",
            required=True,
            default="quick",
            options=[{"value": v, "label": v.title()} for v in ["bubble", "insertion", "selection", "merge", "quick"]],
        ),
    ],
    has_visualization=True,
)
def sort_visualizer(data: dict) -> dict:
    values = numbers_input(data, "values", max_items=200)
    algorithm = choose(data.get("algorithm"), ["bubble", "insertion", "selection", "merge", "quick"], label="Algorithm", default="quick")
    steps: list[list[float]] = []

    def record(items: list[float]) -> None:
        if len(steps) < 400:
            steps.append(list(items))

    if algorithm == "bubble":
        arr = list(values)
        for i in range(len(arr)):
            for j in range(len(arr) - i - 1):
                if arr[j] > arr[j + 1]:
                    arr[j], arr[j + 1] = arr[j + 1], arr[j]
                    record(arr)
    elif algorithm == "insertion":
        arr = list(values)
        for i in range(1, len(arr)):
            key = arr[i]
            j = i - 1
            while j >= 0 and arr[j] > key:
                arr[j + 1] = arr[j]
                j -= 1
                record(arr)
            arr[j + 1] = key
            record(arr)
    elif algorithm == "selection":
        arr = list(values)
        for i in range(len(arr)):
            minimum = min(range(i, len(arr)), key=lambda index: arr[index])
            if minimum != i:
                arr[i], arr[minimum] = arr[minimum], arr[i]
                record(arr)
    elif algorithm == "merge":
        arr = list(values)

        def merge_sort(items: list[float]) -> list[float]:
            if len(items) <= 1:
                return items
            mid = len(items) // 2
            left = merge_sort(items[:mid])
            right = merge_sort(items[mid:])
            merged = []
            i = j = 0
            while i < len(left) and j < len(right):
                if left[i] <= right[j]:
                    merged.append(left[i])
                    i += 1
                else:
                    merged.append(right[j])
                    j += 1
            merged.extend(left[i:])
            merged.extend(right[j:])
            record(merged + items[len(merged):])
            return merged

        arr = merge_sort(arr)
    else:
        arr = list(values)

        def quick_sort(items: list[float]) -> list[float]:
            if len(items) <= 1:
                return items
            pivot = items[-1]
            left = [x for x in items[:-1] if x <= pivot]
            right = [x for x in items[:-1] if x > pivot]
            partial = quick_sort(left) + [pivot] + quick_sort(right)
            record(partial)
            return partial

        arr = quick_sort(arr)
    record(arr)
    return result(
        f"{algorithm.title()} sort completed in {max(0, len(steps) - 1)} recorded step(s).",
        steps=[f"Step {index + 1}: {', '.join(fmt(v, 4) for v in state)}" for index, state in enumerate(steps[:20])],
        data={"sorted": arr, "step_count": len(steps), "steps": steps[:200]},
        visualization={"type": "bar", "series": [{"name": "Sorted", "values": arr}]},
    )


def _parse_adjacency(raw: str) -> dict[str, list[str]]:
    graph: dict[str, list[str]] = {}
    for entry in re.split(r"[;\n]+", raw):
        entry = entry.strip()
        if not entry:
            continue
        if ":" not in entry:
            raise ToolInputError("Adjacency entries must look like A:B,C.")
        node, neighbors = entry.split(":", 1)
        node = node.strip()
        graph.setdefault(node, [])
        for neighbor in neighbors.split(","):
            neighbor = neighbor.strip()
            if neighbor:
                graph[node].append(neighbor)
                graph.setdefault(neighbor, [])
    if not graph:
        raise ToolInputError("Provide an adjacency list.")
    return graph


@register(
    "prog-graph-traversal",
    domain=DOMAIN,
    level="advanced",
    category="algorithms",
    name="BFS/DFS Visualizer",
    description="Traverses a graph in breadth-first or depth-first order and shows the visit sequence.",
    fields=[
        ToolField("adjacency", "Adjacency list", "text", required=True, default="A:B,C; B:D,E; C:F; D:G", rows=5),
        ToolField("start", "Start node", "text", default="A"),
        ToolField("mode", "Traversal", "select", default="bfs", options=[{"value": "bfs", "label": "BFS"}, {"value": "dfs", "label": "DFS"}]),
    ],
    has_visualization=True,
)
def graph_traversal(data: dict) -> dict:
    graph = _parse_adjacency(text_input(data, "adjacency", required=True))
    start = text_input(data, "start", default="A") or next(iter(graph))
    if start not in graph:
        raise ToolInputError(f"Start node '{start}' is not in the graph.")
    mode = choose(data.get("mode"), ["bfs", "dfs"], label="Traversal", default="bfs")
    order: list[str] = []
    if mode == "bfs":
        queue = deque([start])
        seen = {start}
        while queue:
            node = queue.popleft()
            order.append(node)
            for neighbor in graph[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    queue.append(neighbor)
    else:
        stack = [start]
        seen: set[str] = set()
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            order.append(node)
            for neighbor in reversed(graph[node]):
                if neighbor not in seen:
                    stack.append(neighbor)
    return result(
        f"{mode.upper()} order: {' → '.join(order)}.",
        steps=[f"Visit {node}" for node in order],
        data={"order": order},
        visualization={"type": "sequence", "series": [{"name": mode.upper(), "values": order}]},
    )


@register(
    "prog-dijkstra",
    domain=DOMAIN,
    level="advanced",
    category="algorithms",
    name="Dijkstra Shortest Paths",
    description="Computes shortest-path distances and routes from a source in a weighted graph.",
    fields=[
        ToolField("edges", "Weighted edges", "text", required=True, rows=5, default="A-B:4, A-C:2, C-B:1, B-D:5, C-D:8, D-E:2", description="Format: A-B:weight, C-D:3"),
        ToolField("source", "Source", "text", default="A"),
        ToolField("target", "Target (optional)", "text"),
    ],
)
def dijkstra(data: dict) -> dict:
    import heapq

    raw = text_input(data, "edges", required=True)
    graph: dict[str, list[tuple[str, float]]] = {}
    for part in re.split(r"[,;\n]+", raw):
        part = part.strip()
        if not part:
            continue
        match = re.fullmatch(r"([^\-:\s]+)\s*-\s*([^\-:\s]+)\s*:\s*(-?[\d.]+)", part)
        if not match:
            raise ToolInputError(f"Invalid edge '{part}'. Use A-B:weight.")
        left, right, weight_text = match.groups()
        weight = float(weight_text)
        if weight < 0:
            raise ToolInputError("Dijkstra requires non-negative edge weights.")
        graph.setdefault(left, []).append((right, weight))
        graph.setdefault(right, []).append((left, weight))
    if not graph:
        raise ToolInputError("Provide at least one weighted edge.")
    source = text_input(data, "source", default=next(iter(graph))) or next(iter(graph))
    if source not in graph:
        raise ToolInputError(f"Source '{source}' is not in the graph.")
    distances = {node: float("inf") for node in graph}
    distances[source] = 0.0
    previous: dict[str, str] = {}
    heap = [(0.0, source)]
    visited: set[str] = set()
    while heap:
        distance, node = heapq.heappop(heap)
        if node in visited:
            continue
        visited.add(node)
        for neighbor, weight in graph[node]:
            candidate = distance + weight
            if candidate < distances[neighbor]:
                distances[neighbor] = candidate
                previous[neighbor] = node
                heapq.heappush(heap, (candidate, neighbor))
    rows = []
    for node in sorted(graph):
        path = []
        current: Optional[str] = node
        while current is not None:
            path.append(current)
            current = previous.get(current)
        path.reverse()
        rows.append([node, fmt(distances[node], 4), " → ".join(path) if distances[node] < float("inf") else "unreachable"])
    target = text_input(data, "target", allow_empty=True)
    summary = f"Shortest distances from {source} computed."
    if target:
        if target not in distances:
            raise ToolInputError(f"Target '{target}' is not in the graph.")
        summary = f"Shortest path {source} → {target}: {fmt(distances[target], 4)}."
    return result(
        summary,
        table={"columns": ["Node", "Distance", "Path"], "rows": rows},
        data={"distances": distances, "previous": previous},
    )


@register(
    "prog-binary-search-trace",
    domain=DOMAIN,
    level="advanced",
    category="algorithms",
    name="Binary Search Trace",
    description="Traces binary search over sorted values with low/mid/high indexes.",
    fields=[
        ToolField("values", "Sorted values", "text", required=True, default="1, 3, 5, 7, 9, 11, 13"),
        ToolField("target", "Target", "number", required=True, default=9),
    ],
)
def binary_search_trace(data: dict) -> dict:
    values = sorted(numbers_input(data, "values", max_items=10_000))
    target = number(data, "target", required=True)
    low, high = 0, len(values) - 1
    steps = []
    found = -1
    while low <= high and len(steps) < 100:
        mid = (low + high) // 2
        steps.append(f"low={low}, mid={mid} (value {fmt(values[mid])}), high={high}")
        if values[mid] == target:
            found = mid
            break
        if values[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return result(
        f"Target found at index {found}." if found >= 0 else "Target is not present.",
        steps=steps,
        data={"index": found, "comparisons": len(steps)},
    )


@register(
    "prog-linked-list-ops",
    domain=DOMAIN,
    level="advanced",
    category="data-structures",
    name="Linked List Simulator",
    description="Simulates insert, delete, and reverse operations on a singly linked list.",
    fields=[
        ToolField("values", "Initial values", "text", default="1, 2, 3"),
        ToolField("operations", "Operations", "text", rows=4, default="insert:1:9, delete:2, reverse", description="insert:index:value, delete:index, reverse, append:value, prepend:value"),
    ],
)
def linked_list_ops(data: dict) -> dict:
    values = parse_numbers(text_input(data, "values"), label="values", allow_empty=True)
    nodes: list[float] = list(values)
    steps = [f"Initial: {nodes}"]
    for raw in [op.strip() for op in re.split(r"[,;\n]+", text_input(data, "operations")) if op.strip()]:
        parts = raw.split(":")
        op = parts[0].strip().lower()
        if op == "insert" and len(parts) == 3:
            index = int(parts[1])
            value = float(parts[2])
            if not 0 <= index <= len(nodes):
                raise ToolInputError(f"Insert index {index} is out of range.")
            nodes.insert(index, value)
        elif op == "delete" and len(parts) == 2:
            index = int(parts[1])
            if not 0 <= index < len(nodes):
                raise ToolInputError(f"Delete index {index} is out of range.")
            nodes.pop(index)
        elif op == "reverse":
            nodes.reverse()
        elif op == "append" and len(parts) == 2:
            nodes.append(float(parts[1]))
        elif op == "prepend" and len(parts) == 2:
            nodes.insert(0, float(parts[1]))
        else:
            raise ToolInputError(f"Unknown or malformed operation '{raw}'.")
        steps.append(f"{raw} → {nodes}")
    return result(
        f"Final list: {nodes}",
        steps=steps,
        data={"values": nodes, "length": len(nodes)},
    )


@register(
    "prog-stack-queue",
    domain=DOMAIN,
    level="advanced",
    category="data-structures",
    name="Stack & Queue Simulator",
    description="Evaluates reverse Polish notation with a stack or simulates queue operations.",
    fields=[
        ToolField("mode", "Mode", "select", default="rpn", options=[{"value": "rpn", "label": "RPN stack"}, {"value": "queue", "label": "Queue operations"}]),
        ToolField("input", "Input", "text", required=True, default="3 4 + 2 *", description="RPN tokens, or queue ops like enqueue:5,dequeue"),
    ],
)
def stack_queue(data: dict) -> dict:
    mode = choose(data.get("mode"), ["rpn", "queue"], label="Mode", default="rpn")
    raw = text_input(data, "input", required=True)
    steps = []
    if mode == "rpn":
        stack: list[float] = []
        for token in raw.split():
            if token in {"+", "-", "*", "/", "^"}:
                if len(stack) < 2:
                    raise ToolInputError("Not enough operands for RPN evaluation.")
                b = stack.pop()
                a = stack.pop()
                if token == "+":
                    stack.append(a + b)
                elif token == "-":
                    stack.append(a - b)
                elif token == "*":
                    stack.append(a * b)
                elif token == "/":
                    require(b != 0, "Division by zero.")
                    stack.append(a / b)
                else:
                    stack.append(a ** b)
            else:
                try:
                    stack.append(float(token))
                except ValueError as exc:
                    raise ToolInputError(f"Invalid RPN token '{token}'.") from exc
            steps.append(f"{token} → stack {stack}")
        require(len(stack) == 1, "RPN expression did not reduce to one value.")
        return result(f"RPN result: {fmt(stack[0])}", steps=steps, data={"result": stack[0]})
    queue: deque[float] = deque()
    for op in [part.strip() for part in raw.split(",") if part.strip()]:
        if op.startswith("enqueue:"):
            queue.append(float(op.split(":", 1)[1]))
        elif op == "dequeue":
            require(bool(queue), "Cannot dequeue from an empty queue.")
            queue.popleft()
        else:
            raise ToolInputError(f"Unknown queue operation '{op}'.")
        steps.append(f"{op} → {list(queue)}")
    return result(f"Queue contains {len(queue)} item(s).", steps=steps, data={"queue": list(queue)})


@register(
    "prog-hash-table-sim",
    domain=DOMAIN,
    level="advanced",
    category="data-structures",
    name="Hash Table Simulator",
    description="Hashes string keys into a chained table and reports collisions and load factor.",
    fields=[
        ToolField("keys", "Keys", "text", required=True, default="apple, banana, cherry, date, elderberry"),
        ToolField("size", "Bucket count", "number", default=5, min=1, max=100),
    ],
)
def hash_table_sim(data: dict) -> dict:
    keys = [key.strip() for key in re.split(r"[,\n]+", text_input(data, "keys", required=True)) if key.strip()]
    size = integer(data, "size", default=5, min_value=1, max_value=100)
    buckets: list[list[str]] = [[] for _ in range(size)]

    def hash_key(key: str) -> int:
        return sum(ord(char) for char in key) % size

    collisions = 0
    for key in keys:
        index = hash_key(key)
        if buckets[index]:
            collisions += 1
        buckets[index].append(key)
    rows = [[index, ", ".join(bucket) or "—", len(bucket)] for index, bucket in enumerate(buckets)]
    return result(
        f"{len(keys)} key(s) in {size} bucket(s); {collisions} collision(s); load factor {fmt(len(keys) / size, 4)}.",
        table={"columns": ["Bucket", "Keys", "Count"], "rows": rows},
        data={"load_factor": len(keys) / size, "collisions": collisions, "buckets": buckets},
    )


@register(
    "prog-recursion-trace",
    domain=DOMAIN,
    level="advanced",
    category="algorithms",
    name="Recursion Trace",
    description="Traces factorial or Fibonacci recursion with call counts and maximum depth.",
    fields=[
        ToolField("function", "Function", "select", default="fibonacci", options=[{"value": "factorial", "label": "Factorial"}, {"value": "fibonacci", "label": "Fibonacci"}]),
        ToolField("n", "n", "number", required=True, default=6, min=0, max=20),
    ],
)
def recursion_trace(data: dict) -> dict:
    function = choose(data.get("function"), ["factorial", "fibonacci"], label="Function", default="fibonacci")
    n = integer(data, "n", required=True, min_value=0, max_value=20)
    calls = 0
    depth = 0
    trace: list[str] = []

    def factorial(value: int, level: int) -> int:
        nonlocal calls, depth
        calls += 1
        depth = max(depth, level)
        if len(trace) < 200:
            trace.append(f"{'  ' * level}factorial({value})")
        if value <= 1:
            return 1
        return value * factorial(value - 1, level + 1)

    def fibonacci(value: int, level: int) -> int:
        nonlocal calls, depth
        calls += 1
        depth = max(depth, level)
        if len(trace) < 200:
            trace.append(f"{'  ' * level}fib({value})")
        if value < 2:
            return value
        return fibonacci(value - 1, level + 1) + fibonacci(value - 2, level + 1)

    value = factorial(n, 0) if function == "factorial" else fibonacci(n, 0)
    return result(
        f"{function}({n}) = {value}; {calls} calls; maximum depth {depth}.",
        steps=trace,
        data={"value": value, "calls": calls, "max_depth": depth},
        assumptions=["Naive recursion is shown without memoization."],
    )


@register(
    "prog-knapsack-dp",
    domain=DOMAIN,
    level="advanced",
    category="algorithms",
    name="0/1 Knapsack DP",
    description="Solves the 0/1 knapsack problem with a dynamic-programming table and selected items.",
    fields=[
        ToolField("weights", "Weights", "text", required=True, default="2, 3, 4, 5"),
        ToolField("values", "Values", "text", required=True, default="3, 4, 5, 8"),
        ToolField("capacity", "Capacity", "number", required=True, default=7, min=0, max=10000),
    ],
)
def knapsack_dp(data: dict) -> dict:
    weights = [int(round(w)) for w in numbers_input(data, "weights", max_items=200)]
    values = [int(round(v)) for v in numbers_input(data, "values", max_items=200)]
    capacity = integer(data, "capacity", required=True, min_value=0, max_value=10000)
    require(len(weights) == len(values), "Weights and values must have the same length.")
    require(all(w > 0 for w in weights), "Weights must be positive.")
    n = len(weights)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for cap in range(capacity + 1):
            dp[i][cap] = dp[i - 1][cap]
            if weights[i - 1] <= cap:
                dp[i][cap] = max(dp[i][cap], dp[i - 1][cap - weights[i - 1]] + values[i - 1])
    selected = []
    cap = capacity
    for i in range(n, 0, -1):
        if dp[i][cap] != dp[i - 1][cap]:
            selected.append(i - 1)
            cap -= weights[i - 1]
    selected.reverse()
    table_rows = [[i, weights[i], values[i]] for i in selected]
    return result(
        f"Maximum value {dp[n][capacity]} using items {selected}.",
        table={"columns": ["Item", "Weight", "Value"], "rows": table_rows} if table_rows else None,
        data={"max_value": dp[n][capacity], "selected_items": selected, "table": dp},
        assumptions=["Each item can be selected at most once (0/1 knapsack)."],
    )


@register(
    "prog-graph-analyzer",
    domain=DOMAIN,
    level="advanced",
    category="algorithms",
    name="Graph Analyzer",
    description="Reports degrees, connected components, cycle presence, and bipartiteness of an undirected graph.",
    fields=[ToolField("adjacency", "Adjacency list", "text", required=True, rows=5, default="A:B,C; B:A,D; C:A; D:B; E:F; F:E")],
)
def graph_analyzer(data: dict) -> dict:
    graph = _parse_adjacency(text_input(data, "adjacency", required=True))
    degrees = {node: len(neighbors) for node, neighbors in graph.items()}
    seen: set[str] = set()
    components = []
    for node in graph:
        if node in seen:
            continue
        component = []
        stack = [node]
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            component.append(current)
            stack.extend(graph[current])
        components.append(sorted(component))
    has_cycle = False
    for node in graph:
        for neighbor in graph[node]:
            if node < neighbor and sum(1 for x in graph[node] if x == neighbor) > 1:
                has_cycle = True
    color: dict[str, int] = {}
    bipartite = True
    for start in graph:
        if start in color:
            continue
        color[start] = 0
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in graph[current]:
                if neighbor not in color:
                    color[neighbor] = 1 - color[current]
                    queue.append(neighbor)
                elif color[neighbor] == color[current]:
                    bipartite = False
    return result(
        f"{len(graph)} node(s), {len(components)} component(s), {sum(degrees.values()) // 2} edge(s).",
        table={"columns": ["Node", "Degree"], "rows": [[node, degrees[node]] for node in sorted(degrees)]},
        data={"components": components, "bipartite": bipartite, "has_parallel_edges": has_cycle},
        assumptions=["Edges are treated as undirected and unweighted."],
    )


# ---------------------------------------------------------------------------
# Expert tooling
# ---------------------------------------------------------------------------


@register(
    "prog-tokenizer",
    domain=DOMAIN,
    level="expert",
    category="code-understanding",
    name="Python Tokenizer",
    description="Tokenizes Python source and lists token types, values, lines, and positions.",
    fields=[_code_field()],
)
def tokenizer_tool(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    rows = []
    try:
        for token in tokenize.generate_tokens(StringIO(code).readline):
            if token.type in {tokenize.ENCODING, tokenize.NL, tokenize.NEWLINE, tokenize.ENDMARKER}:
                continue
            rows.append([tokenize.tok_name[token.type], token.string[:60], token.start[0], token.start[1]])
    except tokenize.TokenError as exc:
        raise ToolInputError(f"Tokenization failed: {exc}") from exc
    return result(
        f"{len(rows)} token(s) produced.",
        table={"columns": ["Type", "Value", "Line", "Column"], "rows": rows[:500]},
        data={"token_count": len(rows), "truncated": len(rows) > 500},
    )


@register(
    "prog-ast-explorer",
    domain=DOMAIN,
    level="expert",
    category="code-understanding",
    name="AST Explorer",
    description="Parses Python into an indented AST outline with node types and line numbers.",
    fields=[_code_field(), ToolField("max_nodes", "Maximum nodes", "number", default=120, min=10, max=500)],
)
def ast_explorer(data: dict) -> dict:
    tree = _parse_python(text_input(data, "code", required=True))
    limit = integer(data, "max_nodes", default=120, min_value=10, max_value=500)
    lines: list[str] = []

    def walk(node: ast.AST, depth: int) -> None:
        if len(lines) >= limit:
            return
        label = type(node).__name__
        detail = ""
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            detail = f" {node.name}"
        elif isinstance(node, ast.Name):
            detail = f" {node.id}"
        elif isinstance(node, ast.Constant):
            detail = f" {repr(node.value)[:40]}"
        lines.append(f"{'  ' * depth}{label}{detail} (line {getattr(node, 'lineno', '—')})")
        for child in ast.iter_child_nodes(node):
            walk(child, depth + 1)

    walk(tree, 0)
    return result(
        f"AST outline with {len(lines)} node(s)" + (" (truncated)." if len(lines) >= limit else "."),
        steps=lines,
        data={"node_count": len(lines)},
    )


@register(
    "prog-dockerfile-analyzer",
    domain=DOMAIN,
    level="expert",
    category="devops",
    name="Dockerfile Analyzer",
    description="Lints Dockerfiles for unpinned images, root user, secrets, ADD usage, and missing health checks.",
    fields=[ToolField("dockerfile", "Dockerfile", "code", required=True, rows=14, default="FROM python:3.12-slim\nWORKDIR /app\nCOPY . .\nCMD [\"python\", \"app.py\"]")],
)
def dockerfile_analyzer(data: dict) -> dict:
    content = text_input(data, "dockerfile", required=True)
    issues: list[str] = []
    instructions = []
    has_user = False
    has_healthcheck = False
    for index, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        instruction = stripped.split()[0].upper()
        instructions.append(instruction)
        if instruction == "FROM":
            image = stripped.split()[1] if len(stripped.split()) > 1 else ""
            if image.endswith(":latest") or ":" not in image:
                issues.append(f"Line {index}: base image should be pinned to a specific version.")
        if instruction == "USER":
            has_user = True
        if instruction == "HEALTHCHECK":
            has_healthcheck = True
        if instruction == "ADD":
            issues.append(f"Line {index}: prefer COPY unless ADD-specific behavior is required.")
        if re.search(r"(PASSWORD|SECRET|TOKEN|API_KEY)\s*=", stripped, re.I):
            issues.append(f"Line {index}: possible secret baked into the image.")
    if not has_user:
        issues.append("No USER instruction: the container will run as root.")
    if not has_healthcheck:
        issues.append("No HEALTHCHECK instruction.")
    return result(
        f"{len(instructions)} instruction(s); {len(issues)} issue(s).",
        table={"columns": ["Issue"], "rows": [[issue] for issue in issues]} if issues else None,
        data={"instructions": instructions, "issues": issues},
    )


@register(
    "prog-api-design-checker",
    domain=DOMAIN,
    level="expert",
    category="web",
    name="REST API Design Checker",
    description="Reviews endpoint definitions for REST naming, plural resources, and unsafe GET usage.",
    fields=[ToolField("endpoints", "Endpoints", "code", required=True, rows=10, default="GET /courses\nGET /courses/{id}\nPOST /courses\nDELETE /courses/{id}")],
)
def api_design_checker(data: dict) -> dict:
    lines = [line.strip() for line in text_input(data, "endpoints", required=True).splitlines() if line.strip()]
    if not lines:
        raise ToolInputError("Provide at least one endpoint.")
    issues = []
    rows = []
    for line in lines:
        match = re.fullmatch(r"(GET|POST|PUT|PATCH|DELETE)\s+(\S+)", line, re.I)
        if not match:
            issues.append(f"Malformed endpoint: {line}")
            continue
        method, path = match.group(1).upper(), match.group(2)
        segments = [s for s in path.split("/") if s and not s.startswith("{")]
        if segments and not segments[-1].endswith("s") and not segments[-1].startswith("{"):
            issues.append(f"{method} {path}: resource nouns should usually be plural.")
        if re.search(r"[A-Z]", path):
            issues.append(f"{method} {path}: paths should use lowercase kebab-case.")
        if re.search(r"/[a-z]+_[a-z]+", path):
            issues.append(f"{method} {path}: use hyphens, not underscores.")
        if method == "GET" and re.search(r"/(delete|remove|update|create)\b", path):
            issues.append(f"{method} {path}: GET must not perform mutations.")
        rows.append([method, path, "ok" if not any(line in issue for issue in issues) else "review"])
    return result(
        f"{len(lines)} endpoint(s); {len(issues)} issue(s).",
        table={"columns": ["Method", "Path", "Status"], "rows": rows},
        data={"issues": issues},
    )


@register(
    "prog-data-structure-selector",
    domain=DOMAIN,
    level="expert",
    category="design",
    name="Data Structure Selector",
    description="Recommends a data structure from access, ordering, uniqueness, and priority requirements.",
    fields=[
        ToolField("needs", "Requirements", "multiselect", required=True, options=[
            {"value": "fast-lookup", "label": "Fast key lookup"},
            {"value": "ordered", "label": "Maintain order"},
            {"value": "fifo", "label": "FIFO processing"},
            {"value": "lifo", "label": "LIFO processing"},
            {"value": "priority", "label": "Priority order"},
            {"value": "uniqueness", "label": "Unique values"},
            {"value": "range", "label": "Range queries"},
            {"value": "frequent-insert", "label": "Frequent insert/delete"},
        ], default=["fast-lookup"]),
    ],
)
def data_structure_selector(data: dict) -> dict:
    raw = data.get("needs")
    needs = set(raw if isinstance(raw, list) else re.split(r"[,\s]+", str(raw or "")))
    known = {"fast-lookup", "ordered", "fifo", "lifo", "priority", "uniqueness", "range", "frequent-insert"}
    if not needs & known:
        raise ToolInputError("Choose at least one requirement.")
    recommendations = []
    if "range" in needs:
        recommendations.append(("Balanced BST / B-tree", "Supports ordered range queries and logarithmic updates."))
    if "priority" in needs:
        recommendations.append(("Binary heap", "O(log n) insert and O(log n) extract-min/max."))
    if "fifo" in needs:
        recommendations.append(("Queue (deque)", "O(1) enqueue and dequeue."))
    if "lifo" in needs:
        recommendations.append(("Stack", "O(1) push and pop."))
    if "fast-lookup" in needs or "uniqueness" in needs:
        recommendations.append(("Hash set / hash map", "Average O(1) membership and key lookup."))
    if "ordered" in needs:
        recommendations.append(("Ordered array or tree", "Preserves sequence order; choose a tree if updates are frequent."))
    if "frequent-insert" in needs and "range" not in needs:
        recommendations.append(("Linked list / deque", "O(1) insertion when index access is not required."))
    if not recommendations:
        recommendations.append(("Hash map", "A general default for keyed data."))
    return result(
        f"Top recommendation: {recommendations[0][0]}.",
        table={"columns": ["Structure", "Why"], "rows": [[name, why] for name, why in recommendations]},
        data={"needs": sorted(needs & known)},
    )


@register(
    "prog-algorithm-selector",
    domain=DOMAIN,
    level="expert",
    category="design",
    name="Algorithm Selector",
    description="Suggests algorithms from problem constraints such as sorted input, graph size, and optimization goal.",
    fields=[
        ToolField("goal", "Goal", "select", required=True, default="search", options=[
            {"value": "search", "label": "Search"},
            {"value": "sort", "label": "Sort"},
            {"value": "shortest-path", "label": "Shortest path"},
            {"value": "optimization", "label": "Optimization"},
            {"value": "string-matching", "label": "String matching"},
        ]),
        ToolField("input_size", "Input size", "number", default=10000, min=0),
        ToolField("sorted_input", "Input is already sorted", "boolean", default=False),
        ToolField("weighted", "Graph edges are weighted", "boolean", default=True),
    ],
)
def algorithm_selector(data: dict) -> dict:
    goal = choose(data.get("goal"), ["search", "sort", "shortest-path", "optimization", "string-matching"], label="Goal", default="search")
    size = integer(data, "input_size", default=10000, min_value=0)
    sorted_input = bool(data.get("sorted_input", False))
    weighted = bool(data.get("weighted", True))
    options = []
    if goal == "search":
        options.append(("Binary search", "O(log n), requires sorted input") if sorted_input else ("Hash lookup", "Average O(1) with a hash table"))
        options.append(("Linear scan", "O(n) and requires no preprocessing"))
    elif goal == "sort":
        options.append(("Timsort / Python sorted", "O(n log n), stable and highly optimized"))
        options.append(("Counting sort", "O(n + k) when values are small integers"))
    elif goal == "shortest-path":
        options.append(("Dijkstra", "O((V+E) log V), non-negative weights") if weighted else ("BFS", "O(V+E), unweighted edges"))
        options.append(("Bellman-Ford", "Handles negative weights in O(VE)"))
    elif goal == "optimization":
        options.append(("Dynamic programming", "Use when subproblems overlap and optimal substructure holds"))
        options.append(("Greedy", "Faster but only correct when the greedy-choice property holds"))
    else:
        options.append(("KMP", "O(n+m) exact substring matching"))
        options.append(("Rabin-Karp", "Average O(n+m) with hashing"))
    if size > 10_000_000:
        options.insert(0, ("External/streaming algorithm", "Input is large enough to consider memory-bounded processing"))
    return result(
        f"Recommended: {options[0][0]}.",
        table={"columns": ["Algorithm", "Notes"], "rows": [[name, note] for name, note in options]},
        data={"goal": goal, "input_size": size},
    )


@register(
    "prog-python-execute",
    domain=DOMAIN,
    level="expert",
    category="execution",
    name="Python Sandbox Runner",
    description="Runs Python in a disposable, network-disabled Docker container with CPU, memory, and output limits.",
    fields=[_code_field("code", "Python code"), ToolField("stdin", "Standard input", "text", rows=3)],
    requires_sandbox=True,
)
def python_execute(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    stdin = text_input(data, "stdin", allow_empty=True)
    payload = code if not stdin else f"import sys\nsys.stdin = __import__('io').StringIO({stdin!r})\n{code}"
    outcome = sandbox.run_python(payload)
    base = result(
        "Python execution finished." if outcome.get("status") == "success" else (outcome.get("reason") or "Python execution failed."),
        data={"stdout": outcome.get("stdout", ""), "stderr": outcome.get("stderr", ""), "exit_code": outcome.get("exit_code")},
    )
    base.update(outcome)
    return base


@register(
    "prog-python-unit-test",
    domain=DOMAIN,
    level="expert",
    category="testing",
    name="Python Unit Test Runner",
    description="Runs unittest-based tests against submitted Python code inside the isolated Docker sandbox.",
    fields=[
        _code_field("code", "Implementation"),
        ToolField("tests", "unittest tests", "code", required=True, rows=12, default="import unittest\n\nclass TestAdd(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n\nif __name__ == '__main__':\n    unittest.main(exit=False, argv=['test'])"),
    ],
    requires_sandbox=True,
)
def python_unit_test(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    tests = text_input(data, "tests", required=True)
    script = f"{code}\n\n{tests}\n"
    outcome = sandbox.run_python(script)
    base = result(
        "Tests finished." if outcome.get("status") == "success" else (outcome.get("reason") or "Tests failed."),
        data={"stdout": outcome.get("stdout", ""), "stderr": outcome.get("stderr", ""), "exit_code": outcome.get("exit_code")},
    )
    base.update(outcome)
    return base


@register(
    "prog-javascript-execute",
    domain=DOMAIN,
    level="expert",
    category="execution",
    name="JavaScript Sandbox Runner",
    description="Runs JavaScript in a disposable, network-disabled Node.js Docker container with resource limits.",
    fields=[ToolField("code", "JavaScript code", "code", required=True, rows=14, default="console.log(2 ** 10);")],
    requires_sandbox=True,
)
def javascript_execute(data: dict) -> dict:
    outcome = sandbox.run_javascript(text_input(data, "code", required=True))
    base = result(
        "JavaScript execution finished." if outcome.get("status") == "success" else (outcome.get("reason") or "JavaScript execution failed."),
        data={"stdout": outcome.get("stdout", ""), "stderr": outcome.get("stderr", ""), "exit_code": outcome.get("exit_code")},
    )
    base.update(outcome)
    return base


@register(
    "prog-code-review",
    domain=DOMAIN,
    level="expert",
    category="code-quality",
    name="Comprehensive Code Review",
    description="Combines metrics, static analysis, complexity, and style checks into one prioritized review.",
    fields=[_code_field()],
)
def code_review(data: dict) -> dict:
    code = text_input(data, "code", required=True)
    tree = _parse_python(code)
    metrics = code_metrics({"code": code})
    static = static_analyzer({"code": code})
    complexity = complexity_estimator({"code": code})
    style = style_lint({"code": code})
    issues = []
    issues.extend(static["data"].get("issues", []))
    issues.extend(style["data"].get("issues", []))
    risk = min(100, len(issues) * 8 + max(0, _max_nesting(tree) - 2) * 5)
    grade = "A" if risk < 15 else "B" if risk < 35 else "C" if risk < 60 else "D"
    return result(
        f"Review grade: {grade} (risk score {risk}/100).",
        steps=[
            complexity["summary"],
            metrics["summary"],
            static["summary"],
            style["summary"],
        ],
        table={"columns": ["Area", "Finding"], "rows": [[item.get("severity", "info"), item.get("message", "")] for item in issues[:50]]} if issues else None,
        data={"grade": grade, "risk_score": risk, "issues": issues},
        assumptions=["The grade is a maintainability heuristic, not a security certification."],
    )