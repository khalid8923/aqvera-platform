"""Contextual visual and multimodal selection engine (TASK 12).

Determines when a visual or multimodal representation would genuinely improve
a Programming explanation, selects an appropriate supported representation, and
produces deterministic SVG markup plus an accessible textual fallback.

IMPORTANT: This module does NOT generate images, audio, video, or simulations
that require an external AI provider. AQVERA has no configured multimodal
provider (see FEATURE_REGISTRY AI-29, AI-31, AI-33..AI-40 — all NOT IMPLEMENTED,
blocker: no provider). However, deterministic SVG rendering (flowcharts,
diagrams, tables, charts, mind maps, step-based visuals) does NOT require an
AI provider and is implemented locally here. Provider-dependent
image/audio/video processing remains BLOCKED and is reported honestly.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Supported representation types
# ---------------------------------------------------------------------------

REPRESENTATION_FLOWCHART = "flowchart"       # control flow, program logic
REPRESENTATION_DIAGRAM = "diagram"           # architecture, relationships
REPRESENTATION_TABLE = "table"               # comparisons, structured info
REPRESENTATION_CHART = "chart"               # numerical/performance data
REPRESENTATION_MIND_MAP = "mind_map"         # connected concepts
REPRESENTATION_STEP_BASED = "step_based"     # processes, algorithms

SUPPORTED_REPRESENTATIONS = {
    REPRESENTATION_FLOWCHART,
    REPRESENTATION_DIAGRAM,
    REPRESENTATION_TABLE,
    REPRESENTATION_CHART,
    REPRESENTATION_MIND_MAP,
    REPRESENTATION_STEP_BASED,
}


# ---------------------------------------------------------------------------
# Topic categories that benefit from visuals
# ---------------------------------------------------------------------------

# Topics where control flow is central — flowchart is appropriate.
FLOWCHART_TOPICS = {
    "control_flow",
    "loops",
    "conditionals",
    "recursion",
    "exception_handling",
    "algorithm_design",
    "function_execution",
}

# Topics where structure/relationships matter — diagram is appropriate.
DIAGRAM_TOPICS = {
    "data_structures",
    "linked_list",
    "stack",
    "queue",
    "tree",
    "graph",
    "object_oriented_design",
    "class_hierarchy",
    "system_architecture",
    "database_schema",
}

# Topics where comparison matters — table is appropriate.
TABLE_TOPICS = {
    "sorting_algorithms",
    "searching_algorithms",
    "time_complexity",
    "space_complexity",
    "data_type_comparison",
    "language_comparison",
    "algorithm_comparison",
}

# Topics with numerical/performance data — chart is appropriate.
CHART_TOPICS = {
    "time_complexity",
    "space_complexity",
    "performance_analysis",
    "algorithm_efficiency",
    "benchmarking",
}

# Topics with connected concepts — mind map is appropriate.
MIND_MAP_TOPICS = {
    "programming_fundamentals",
    "computer_science_overview",
    "data_structures_overview",
    "algorithm_families",
    "software_design_patterns",
}

# Topics that are processes — step-based is appropriate.
STEP_BASED_TOPICS = {
    "debugging_process",
    "testing_process",
    "deployment_process",
    "code_review_process",
    "algorithm_implementation",
}


# ---------------------------------------------------------------------------
# SVG rendering (deterministic, no external AI provider required)
# ---------------------------------------------------------------------------

_SVG_NS = "http://www.w3.org/2000/svg"


def _svg_escape(text: str) -> str:
    """Escape text for safe inclusion in SVG."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _svg_rect(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str = "#ffffff",
    stroke: str = "#333333",
    stroke_width: float = 1.5,
    rx: float = 6.0,
) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}" '
        f'rx="{rx}" ry="{rx}" />'
    )


def _svg_text(
    x: float,
    y: float,
    text: str,
    fill: str = "#000000",
    font_size: float = 12.0,
    font_weight: str = "normal",
    text_anchor: str = "start",
) -> str:
    return (
        f'<text x="{x}" y="{y}" fill="{fill}" font-size="{font_size}" '
        f'font-weight="{font_weight}" text-anchor="{text_anchor}" '
        f'font-family="Arial, sans-serif">{_svg_escape(text)}</text>'
    )


def _svg_line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    stroke: str = "#333333",
    stroke_width: float = 1.5,
    marker_end: bool = False,
) -> str:
    marker = ' marker-end="url(#arrowhead)"' if marker_end else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{stroke}" stroke-width="{stroke_width}"{marker} />'
    )


_ARROWHEAD_DEF = (
    '<defs><marker id="arrowhead" markerWidth="10" markerHeight="7" '
    'refX="0" refY="3.5" orient="auto">'
    '<polygon points="0 0, 10 3.5, 0 7" fill="#333333" /></marker></defs>'
)


def render_flowchart_svg(
    steps: list[str],
    width: float = 500,
    height: float = 300,
) -> str:
    """Render a deterministic flowchart SVG for control-flow logic.

    Args:
        steps: Ordered list of step descriptions.
        width: SVG canvas width in pixels.
        height: SVG canvas height in pixels.

    Returns:
        An SVG document string.
    """
    if not steps:
        steps = ["Start", "End"]

    n = len(steps)
    box_w = 140.0
    box_h = 50.0
    start_x = (width - box_w) / 2
    start_y = 40.0
    gap_y = 70.0

    parts: list[str] = ['<svg xmlns="{}" width="{}" height="{}" viewBox="0 0 {} {}">'.format(
        _SVG_NS, width, height, width, height)]
    parts.append(_ARROWHEAD_DEF)

    for i, step in enumerate(steps):
        y = start_y + i * gap_y
        parts.append(_svg_rect(start_x, y, box_w, box_h))
        parts.append(
            _svg_text(
                start_x + box_w / 2,
                y + box_h / 2 + 4,
                _svg_escape(step),
                font_size=11,
                font_weight="bold",
                text_anchor="middle",
            )
        )
        if i < n - 1:
            parts.append(
                _svg_line(
                    start_x + box_w / 2,
                    y + box_h,
                    start_x + box_w / 2,
                    y + gap_y,
                    marker_end=True,
                )
            )

    parts.append("</svg>")
    return "\n".join(parts)


def render_diagram_svg(
    nodes: list[dict],
    edges: list[dict],
    width: float = 500,
    height: float = 300,
) -> str:
    """Render a deterministic structure diagram SVG.

    Args:
        nodes: List of {"id", "label", "x", "y"} dicts.
        edges: List of {"from", "to"} dicts.
        width: SVG canvas width in pixels.
        height: SVG canvas height in pixels.

    Returns:
        An SVG document string.
    """
    parts: list[str] = ['<svg xmlns="{}" width="{}" height="{}" viewBox="0 0 {} {}">'.format(
        _SVG_NS, width, height, width, height)]
    parts.append(_ARROWHEAD_DEF)

    node_pos = {n["id"]: (n.get("x", 0), n.get("y", 0)) for n in nodes}

    for edge in edges:
        x1, y1 = node_pos.get(edge["from"], (0, 0))
        x2, y2 = node_pos.get(edge["to"], (0, 0))
        parts.append(_svg_line(x1, y1, x2, y2, marker_end=True))

    for node in nodes:
        x, y = node.get("x", 0), node.get("y", 0)
        w, h = 80, 40
        parts.append(_svg_rect(x - w / 2, y - h / 2, w, h))
        parts.append(
            _svg_text(
                x,
                y + 4,
                _svg_escape(node.get("label", node["id"])),
                font_size=11,
                font_weight="bold",
                text_anchor="middle",
            )
        )

    parts.append("</svg>")
    return "\n".join(parts)


def render_table_svg(
    headers: list[str],
    rows: list[list[str]],
    width: float = 500,
    height: float = 300,
) -> str:
    """Render a deterministic comparison table SVG.

    Args:
        headers: Column header strings.
        rows: List of row string lists.
        width: SVG canvas width in pixels.
        height: SVG canvas height in pixels.

    Returns:
        An SVG document string.
    """
    if not headers:
        headers = ["Item", "Detail"]
    if not rows:
        rows = [["—", "—"]]

    n_cols = len(headers)
    n_rows = len(rows) + 1  # header row
    col_w = width / n_cols
    header_h = 40.0
    row_h = (height - header_h) / n_rows

    parts: list[str] = ['<svg xmlns="{}" width="{}" height="{}" viewBox="0 0 {} {}">'.format(
        _SVG_NS, width, height, width, height)]

    # Header row
    for c, h in enumerate(headers):
        x = c * col_w
        parts.append(_svg_rect(x, 0, col_w, header_h, fill="#e8e8e8"))
        parts.append(
            _svg_text(
                x + 8,
                header_h / 2 + 4,
                _svg_escape(h),
                font_size=11,
                font_weight="bold",
            )
        )

    # Data rows
    for r, row in enumerate(rows):
        y = header_h + r * row_h
        for c in range(n_cols):
            x = c * col_w
            cell_text = row[c] if c < len(row) else ""
            parts.append(_svg_rect(x, y, col_w, row_h))
            parts.append(
                _svg_text(
                    x + 8,
                    y + row_h / 2 + 4,
                    _svg_escape(cell_text),
                    font_size=10,
                )
            )

    parts.append("</svg>")
    return "\n".join(parts)


def render_chart_svg(
    labels: list[str],
    values: list[float],
    width: float = 500,
    height: float = 300,
) -> str:
    """Render a deterministic bar chart SVG for numerical/performance data.

    Args:
        labels: Category labels for the x-axis.
        values: Numerical values for each category.
        width: SVG canvas width in pixels.
        height: SVG canvas height in pixels.

    Returns:
        An SVG document string.
    """
    if not labels:
        labels = ["—"]
    if not values:
        values = [0.0]

    n = len(labels)
    max_val = max(values) if values else 1.0
    if max_val <= 0:
        max_val = 1.0

    chart_top = 50.0
    chart_bottom = height - 40.0
    chart_height = chart_bottom - chart_top
    bar_w = (width - 60) / n * 0.6
    gap = (width - 60 - n * bar_w) / (n + 1)

    parts: list[str] = ['<svg xmlns="{}" width="{}" height="{}" viewBox="0 0 {} {}">'.format(
        _SVG_NS, width, height, width, height)]

    # Bars
    for i, (label, val) in enumerate(zip(labels, values)):
        bar_height = (val / max_val) * chart_height
        x = 40 + gap + i * (bar_w + gap)
        y = chart_bottom - bar_height
        parts.append(
            _svg_rect(x, y, bar_w, bar_height, fill="#4a90e2", stroke="#2c5aa0")
        )
        parts.append(
            _svg_text(
                x + bar_w / 2,
                chart_bottom + 18,
                _svg_escape(str(label)),
                font_size=10,
                text_anchor="middle",
            )
        )
        parts.append(
            _svg_text(
                x + bar_w / 2,
                y - 4,
                f"{val:g}",
                font_size=10,
                text_anchor="middle",
            )
        )

    # Axis labels
    parts.append(
        _svg_text(40, chart_bottom + 30, "Value", font_size=10, font_weight="bold")
    )

    parts.append("</svg>")
    return "\n".join(parts)


def render_mind_map_svg(
    central: str,
    branches: list[str],
    width: float = 500,
    height: float = 300,
) -> str:
    """Render a deterministic mind map SVG for connected concepts.

    Args:
        central: Central concept label.
        branches: List of connected sub-concept labels.
        width: SVG canvas width in pixels.
        height: SVG canvas height in pixels.

    Returns:
        An SVG document string.
    """
    import math

    cx, cy = width / 2, height / 2
    parts: list[str] = ['<svg xmlns="{}" width="{}" height="{}" viewBox="0 0 {} {}">'.format(
        _SVG_NS, width, height, width, height)]
    parts.append(_ARROWHEAD_DEF)

    # Central node
    parts.append(_svg_rect(cx - 70, cy - 30, 140, 60, fill="#e8e8e8"))
    parts.append(
        _svg_text(
            cx,
            cy + 4,
            _svg_escape(central),
            font_size=13,
            font_weight="bold",
            text_anchor="middle",
        )
    )

    # Branches
    n = len(branches)
    for i, branch in enumerate(branches):
        angle = math.pi / 2 + (i * 2 * math.pi / n)
        bx = cx + 160 * math.cos(angle)
        by = cy + 100 * math.sin(angle)
        parts.append(_svg_line(cx, cy, bx, by, marker_end=True))
        parts.append(_svg_rect(bx - 60, by - 20, 120, 40))
        parts.append(
            _svg_text(
                bx,
                by + 4,
                _svg_escape(branch),
                font_size=10,
                text_anchor="middle",
            )
        )

    parts.append("</svg>")
    return "\n".join(parts)


def render_step_based_svg(
    steps: list[str],
    width: float = 500,
    height: float = 300,
) -> str:
    """Render a deterministic step-based process SVG.

    Args:
        steps: Ordered list of step descriptions.
        width: SVG canvas width in pixels.
        height: SVG canvas height in pixels.

    Returns:
        An SVG document string.
    """
    if not steps:
        steps = ["Start", "End"]

    n = len(steps)
    box_w = width - 100
    box_h = 50.0
    start_y = 40.0
    gap_y = 70.0

    parts: list[str] = ['<svg xmlns="{}" width="{}" height="{}" viewBox="0 0 {} {}">'.format(
        _SVG_NS, width, height, width, height)]
    parts.append(_ARROWHEAD_DEF)

    for i, step in enumerate(steps):
        y = start_y + i * gap_y
        x = (width - box_w) / 2
        parts.append(_svg_rect(x, y, box_w, box_h))
        parts.append(
            _svg_text(
                x + box_w / 2,
                y + box_h / 2 + 4,
                f"{i + 1}. {_svg_escape(step)}",
                font_size=11,
                font_weight="bold",
                text_anchor="middle",
            )
        )
        if i < n - 1:
            parts.append(
                _svg_line(
                    width / 2,
                    y + box_h,
                    width / 2,
                    y + gap_y,
                    marker_end=True,
                )
            )

    parts.append("</svg>")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------


@dataclass
class VisualSelectionResult:
    """Result of contextual visual selection.

    ``representation`` is one of the SUPPORTED_REPRESENTATIONS strings, or
    ``None`` when no visual is appropriate. ``description`` is a textual
    description of what the visual would show (for frontend rendering or
    accessible fallback). ``svg_markup`` is deterministic SVG markup that can
    be rendered directly without an AI provider. ``fallback`` is the text to
    show when no visual can be presented. ``reason`` explains why this
    representation was (or was not) selected.
    """

    representation: Optional[str] = None
    description: Optional[str] = None
    svg_markup: Optional[str] = None
    fallback: Optional[str] = None
    reason: str = ""
    applicable: bool = False


@dataclass
class MultimodalCapability:
    """Describes what multimodal capabilities are actually available.

    Provider-dependent capabilities (image/audio/video understanding and
    generation) are all False because AQVERA has no configured multimodal
    provider. Deterministic SVG rendering IS available for flowcharts,
    diagrams, tables, charts, mind maps, and step-based visuals.
    """

    image_understanding: bool = False
    image_generation: bool = False
    audio_transcription: bool = False
    audio_synthesis: bool = False
    video_processing: bool = False
    diagram_generation: bool = True   # deterministic SVG, no provider needed
    flowchart_generation: bool = True # deterministic SVG, no provider needed
    chart_generation: bool = True     # deterministic SVG, no provider needed

    @property
    def any_available(self) -> bool:
        return any(
            [
                self.image_understanding,
                self.image_generation,
                self.audio_transcription,
                self.audio_synthesis,
                self.video_processing,
                self.diagram_generation,
                self.flowchart_generation,
                self.chart_generation,
            ]
        )


# ---------------------------------------------------------------------------
# Selection engine
# ---------------------------------------------------------------------------


def get_multimodal_capabilities() -> MultimodalCapability:
    """Return the multimodal capabilities actually available.

    Provider-dependent capabilities are all False (no multimodal provider).
    Deterministic SVG rendering is available for flowchart, diagram, and chart
    generation.
    """
    return MultimodalCapability()


def select_representation(
    *,
    topic: Optional[str] = None,
    topic_key: Optional[str] = None,
    learning_objective: Optional[str] = None,
    student_level: str = "beginner",
    question: Optional[str] = None,
    explanation_mode: str = "explain",
) -> VisualSelectionResult:
    """Select an appropriate visual representation for a Programming topic.

    Determines whether a visual representation would genuinely improve the
    explanation based on the topic category and explanation context. Returns a
    ``VisualSelectionResult`` that includes deterministic SVG markup for the
    selected representation type.

    Args:
        topic: Human-readable topic name.
        topic_key: Normalized topic key for matching against known categories.
        learning_objective: Current learning objective, if any.
        student_level: Student proficiency level ("beginner" | "intermediate" | "advanced").
        question: Student's question, if any.
        explanation_mode: Current explanation mode.

    Returns:
        VisualSelectionResult with the selected representation (or None),
        a textual description, SVG markup, fallback text, and a reason.
    """
    # Normalize lookup keys
    key = (topic_key or topic or "").strip().lower()
    combined = " ".join(
        filter(None, [topic or "", topic_key or "", question or "", ""])
    ).lower()

    # Start with "not applicable" — honest default
    result = VisualSelectionResult(
        applicable=False,
        reason="No visual representation determined to be useful for this context.",
        fallback="Continue with text-based explanation.",
    )

    # --- Flowchart: control flow, program logic ---
    if (
        key in FLOWCHART_TOPICS
        or any(term in combined for term in ("loop", "if ", "conditional", "recursion", "flow", "branch"))
    ):
        steps = [
            "Start",
            "Evaluate condition",
            "True? → Execute body",
            "False? → Skip body",
            "Loop back / Continue",
            "End",
        ]
        return VisualSelectionResult(
            representation=REPRESENTATION_FLOWCHART,
            applicable=True,
            description=(
                "Flowchart showing program control flow: start → decision points "
                "→ process steps → loops → end. Each decision node branches on "
                "true/false; loops show iteration back to a condition check."
            ),
            svg_markup=render_flowchart_svg(steps),
            fallback=(
                "Text description: The program starts, checks a condition, and "
                "branches based on true/false. Loops repeat a block while the "
                "condition holds, then continue after the loop ends."
            ),
            reason="Topic involves control flow or program logic; a flowchart clarifies decision points and iteration.",
        )

    # --- Diagram: structure, relationships, architecture ---
    if (
        key in DIAGRAM_TOPICS
        or any(term in combined for term in ("linked list", "stack", "queue", "tree", "graph", "class", "architecture", "schema"))
    ):
        nodes = [
            {"id": "n1", "label": "Root", "x": 250, "y": 60},
            {"id": "n2", "label": "Left", "x": 120, "y": 180},
            {"id": "n3", "label": "Right", "x": 380, "y": 180},
        ]
        edges = [
            {"from": "n1", "to": "n2"},
            {"from": "n1", "to": "n3"},
        ]
        return VisualSelectionResult(
            representation=REPRESENTATION_DIAGRAM,
            applicable=True,
            description=(
                "Structure diagram showing nodes and connections: each node "
                "represents an element; arrows show relationships (next, parent, "
                "child, references). Labels indicate data stored in each node."
            ),
            svg_markup=render_diagram_svg(nodes, edges),
            fallback=(
                "Text description: Nodes represent elements connected by arrows "
                "showing relationships. Each node stores data and points to the "
                "next related element."
            ),
            reason="Topic involves data structure or architectural relationships; a diagram clarifies node connections.",
        )

    # --- Table: comparisons, structured information ---
    if (
        key in TABLE_TOPICS
        or any(term in combined for term in ("compare", "comparison", "versus", "vs ", "complexity", "big o", "difference between"))
    ):
        headers = ["Algorithm", "Best Case", "Average Case", "Worst Case", "Space"]
        rows = [
            ["Bubble Sort", "O(n)", "O(n²)", "O(n²)", "O(1)"],
            ["Merge Sort", "O(n log n)", "O(n log n)", "O(n log n)", "O(n)"],
            ["Quick Sort", "O(n log n)", "O(n log n)", "O(n²)", "O(log n)"],
        ]
        return VisualSelectionResult(
            representation=REPRESENTATION_TABLE,
            applicable=True,
            description=(
                "Comparison table with rows for each item and columns for "
                "attributes: name, best case, average case, worst case, space, "
                "notes. Cells contain concise comparative values."
            ),
            svg_markup=render_table_svg(headers, rows),
            fallback=(
                "Text description: A table lists each item with its attributes "
                "in rows and columns, showing best/average/worst case, space "
                "usage, and notes for direct comparison."
            ),
            reason="Topic involves comparison or structured data; a table enables side-by-side comparison.",
        )

    # --- Chart: numerical/performance data ---
    if (
        key in CHART_TOPICS
        or any(term in combined for term in ("performance", "benchmark", "execution time", "millisecond", "efficiency"))
    ):
        labels = ["n=100", "n=1,000", "n=10,000", "n=100,000"]
        values = [0.1, 1.5, 15.2, 150.3]
        return VisualSelectionResult(
            representation=REPRESENTATION_CHART,
            applicable=True,
            description=(
                "Performance chart with input size on the x-axis and time or "
                "operations on the y-axis. Lines or bars show growth rates for "
                "different approaches."
            ),
            svg_markup=render_chart_svg(labels, values),
            fallback=(
                "Text description: A chart plots input size against time or "
                "operations, showing how different approaches grow as input "
                "increases."
            ),
            reason="Topic involves numerical or performance data; a chart visualizes growth trends.",
        )

    # --- Mind map: connected concepts ---
    if (
        key in MIND_MAP_TOPICS
        or any(term in combined for term in ("overview", "fundamentals", "concepts", "patterns", "families"))
    ):
        branches = ["Algorithms", "Data Structures", "Languages", "Systems", "Theory"]
        return VisualSelectionResult(
            representation=REPRESENTATION_MIND_MAP,
            applicable=True,
            description=(
                "Mind map with a central concept node and branches to related "
                "sub-concepts. Each branch shows a connected idea; leaf nodes "
                "are specific terms or techniques."
            ),
            svg_markup=render_mind_map_svg("Programming", branches),
            fallback=(
                "Text description: A central concept branches into related "
                "sub-concepts, each showing a connected idea with specific "
                "terms or techniques as leaves."
            ),
            reason="Topic involves connected concepts; a mind map shows relationships between ideas.",
        )

    # --- Step-based: processes ---
    if (
        key in STEP_BASED_TOPICS
        or any(term in combined for term in ("process", "steps", "debug", "test", "deploy", "review"))
    ):
        steps = [
            "Understand the problem",
            "Break into smaller steps",
            "Implement each step",
            "Test and verify",
            "Refine and optimize",
        ]
        return VisualSelectionResult(
            representation=REPRESENTATION_STEP_BASED,
            applicable=True,
            description=(
                "Numbered step list showing the process in order: step 1 → "
                "step 2 → step 3 → ... → final step. Each step has a brief "
                "description and expected outcome."
            ),
            svg_markup=render_step_based_svg(steps),
            fallback=(
                "Text description: A numbered list shows the process step by "
                "step, with each step describing what to do and the expected "
                "outcome."
            ),
            reason="Topic involves a process; step-based visualization shows the ordered sequence.",
        )

    return result


def build_visual_context(
    *,
    topic: Optional[str] = None,
    topic_key: Optional[str] = None,
    learning_objective: Optional[str] = None,
    student_level: str = "beginner",
    question: Optional[str] = None,
    explanation_mode: str = "explain",
) -> dict:
    """Build a visual context dict for frontend consumption.

    Returns a dict with:
      - ``capabilities``: MultimodalCapability (provider-dependent=False, SVG=True)
      - ``selection``: VisualSelectionResult (representation, SVG markup, fallback)
      - ``has_visual``: bool — whether a visual is applicable
      - ``generation_available``: bool — True for SVG rendering (no provider needed)

    Provider-dependent image/audio/video generation is NOT available.
    Deterministic SVG rendering IS available for all six representation types.
    """
    capabilities = get_multimodal_capabilities()
    selection = select_representation(
        topic=topic,
        topic_key=topic_key,
        learning_objective=learning_objective,
        student_level=student_level,
        question=question,
        explanation_mode=explanation_mode,
    )

    return {
        "capabilities": {
            "image_understanding": capabilities.image_understanding,
            "image_generation": capabilities.image_generation,
            "audio_transcription": capabilities.audio_transcription,
            "audio_synthesis": capabilities.audio_synthesis,
            "video_processing": capabilities.video_processing,
            "diagram_generation": capabilities.diagram_generation,
            "flowchart_generation": capabilities.flowchart_generation,
            "chart_generation": capabilities.chart_generation,
            "any_available": capabilities.any_available,
        },
        "selection": {
            "representation": selection.representation,
            "description": selection.description,
            "svg_markup": selection.svg_markup,
            "fallback": selection.fallback,
            "reason": selection.reason,
            "applicable": selection.applicable,
        },
        "has_visual": selection.applicable,
        "generation_available": selection.applicable,
    }


__all__ = [
    "REPRESENTATION_FLOWCHART",
    "REPRESENTATION_DIAGRAM",
    "REPRESENTATION_TABLE",
    "REPRESENTATION_CHART",
    "REPRESENTATION_MIND_MAP",
    "REPRESENTATION_STEP_BASED",
    "SUPPORTED_REPRESENTATIONS",
    "VisualSelectionResult",
    "MultimodalCapability",
    "get_multimodal_capabilities",
    "select_representation",
    "build_visual_context",
    "render_flowchart_svg",
    "render_diagram_svg",
    "render_table_svg",
    "render_chart_svg",
    "render_mind_map_svg",
    "render_step_based_svg",
]
