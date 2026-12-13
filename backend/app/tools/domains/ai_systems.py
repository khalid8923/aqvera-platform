"""AI Systems tools (40).

Tools for AI engineering: prompt engineering, RAG, agents, evaluation, security,
and deployment. Deterministic tools use numpy/sklearn/sentence-transformers for
real calculations. Provider-dependent tools report themselves as unavailable when
no AI provider is configured. Educational simulators are clearly labeled.
"""

from __future__ import annotations

import hashlib
import math
import re
import statistics
import string
from collections import Counter
from typing import Any, Optional

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

try:  # sentence_transformers is optional; fall back to TF-IDF embeddings
    from sentence_transformers import SentenceTransformer

    _SENTENCE_TRANSFORMERS = True
except Exception:  # pragma: no cover - optional dependency
    _SENTENCE_TRANSFORMERS = False

from app.tools.helpers import (
    boolean,
    choose,
    fmt,
    integer,
    number,
    numbers_input,
    parse_numbers,
    require,
    result,
    text_input,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "ai_systems"

# ---- Provider pricing (USD per 1K tokens) - educational reference values ----
_PROVIDER_PRICING: dict[str, dict[str, float]] = {
    "openai": {"input": 0.0015, "output": 0.006},
    "anthropic": {"input": 0.003, "output": 0.015},
    "google": {"input": 0.00025, "output": 0.00125},
    "cohere": {"input": 0.0001, "output": 0.0005},
    "local": {"input": 0.0, "output": 0.0},
}


def _estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 characters per token, adjusted for punctuation."""
    if not text:
        return 0
    chars = len(text)
    words = len(text.split())
    punct = sum(1 for c in text if c in string.punctuation)
    return max(1, round((chars * 0.28) + (words * 0.15) + (punct * 0.4)))


def _cosine_sim(a: list[float], b: list[float]) -> float:
    va = np.array(a, dtype=float).reshape(1, -1)
    vb = np.array(b, dtype=float).reshape(1, -1)
    return float(cosine_similarity(va, vb)[0][0])


def _tfidf_embed(texts: list[str]) -> np.ndarray:
    vectorizer = TfidfVectorizer(stop_words="english", max_features=384)
    matrix = vectorizer.fit_transform(texts)
    return matrix.toarray()


def _embed_texts(texts: list[str]) -> np.ndarray:
    if _SENTENCE_TRANSFORMERS and texts:
        try:
            model = SentenceTransformer("all-MiniLM-L6-v2")
            return np.array(model.encode(texts, convert_to_numpy=True))
        except Exception:
            pass
    return _tfidf_embed(texts)


# =====================================================================
# CORE TOOLS (20)
# =====================================================================


@register(
    "ai-problem-framing",
    domain=DOMAIN,
    level="core",
    category="problem-framing",
    name="AI Problem Framing Workspace",
    description="Helps define an AI application problem: objective, success metrics, constraints, and whether AI is the right approach.",
    fields=[
        ToolField("problem_statement", "Problem statement", "text", required=True, placeholder="e.g. Reduce customer support ticket resolution time"),
        ToolField("current_process", "Current process description", "text", default=""),
        ToolField("success_metric", "Primary success metric", "text", default=""),
        ToolField("constraints", "Constraints (budget, latency, privacy)", "text", default=""),
        ToolField("data_available", "Data available?", "select", default="yes", options=[
            {"value": "yes", "label": "Yes"},
            {"value": "partial", "label": "Partial"},
            {"value": "no", "label": "No"},
        ]),
    ],
)
def problem_framing(data: dict) -> dict:
    problem = text_input(data, "problem_statement", required=True)
    current = text_input(data, "current_process", default="")
    metric = text_input(data, "success_metric", default="")
    constraints = text_input(data, "constraints", default="")
    data_avail = choose(data.get("data_available"), ["yes", "partial", "no"], label="Data available", default="yes")

    ai_suitability = "high" if data_avail == "yes" else ("medium" if data_avail == "partial" else "low")
    reasons: list[str] = []
    if data_avail == "no":
        reasons.append("Insufficient data to train or ground an AI model.")
    if not metric:
        reasons.append("No success metric defined; add one before proceeding.")
    if len(problem) < 20:
        reasons.append("Problem statement is too brief to frame meaningfully.")

    return result(
        summary=f"Problem framed: {problem[:80]}{'...' if len(problem) > 80 else ''}. AI suitability: {ai_suitability}.",
        formula="suitability = f(data availability, metric clarity, problem scope)",
        steps=[
            "1. Define the problem in business/user terms, not model terms.",
            "2. Identify whether AI is needed or a rule-based system suffices.",
            "3. Select a measurable success metric.",
            "4. Record constraints (latency, budget, privacy, compliance).",
            "5. Assess data availability and quality.",
        ],
        data={
            "problem_statement": problem,
            "ai_suitability": ai_suitability,
            "data_available": data_avail,
            "reasons": reasons,
        },
        assumptions=["This is a framing aid, not a feasibility study."],
    )


@register(
    "ai-architecture-designer",
    domain=DOMAIN,
    level="core",
    category="architecture",
    name="AI System Architecture Designer",
    description="Designs an AI application architecture: components, data flow, model placement, and integration points.",
    fields=[
        ToolField("app_type", "Application type", "select", required=True, default="chatbot", options=[
            {"value": "chatbot", "label": "Chatbot / Q&A"},
            {"value": "rag", "label": "RAG system"},
            {"value": "agent", "label": "AI agent"},
            {"value": "multimodal", "label": "Multimodal application"},
            {"value": "workflow", "label": "AI workflow automation"},
        ]),
        ToolField("users", "Expected concurrent users", "number", default=100, min=1),
        ToolField("latency_req", "Max acceptable latency (seconds)", "number", default=3, min=0.1),
        ToolField("privacy", "Data privacy requirement", "select", default="standard", options=[
            {"value": "standard", "label": "Standard"},
            {"value": "strict", "label": "Strict (no external providers)"},
        ]),
    ],
)
def architecture_designer(data: dict) -> dict:
    app_type = choose(data.get("app_type"), ["chatbot", "rag", "agent", "multimodal", "workflow"], label="Application type", default="chatbot")
    users = number(data, "users", default=100, min_value=1)
    latency = number(data, "latency_req", default=3, min_value=0.1)
    privacy = choose(data.get("privacy"), ["standard", "strict"], label="Privacy", default="standard")

    components: list[str] = []
    if app_type == "chatbot":
        components = ["User interface", "Model API client", "Prompt manager", "Response formatter"]
    elif app_type == "rag":
        components = ["User interface", "Document ingestion", "Chunking", "Embeddings", "Vector store", "Retrieval", "Generator", "Citation layer"]
    elif app_type == "agent":
        components = ["User interface", "Agent orchestrator", "Tool registry", "Model client", "Memory store", "Execution tracer"]
    elif app_type == "multimodal":
        components = ["User interface", "Media processor", "Multimodal model", "Modality router", "Output synthesizer"]
    else:
        components = ["User interface", "Workflow engine", "Task queue", "Model client", "Tool adapters"]

    hosting = "local / self-hosted" if privacy == "strict" else "managed provider + optional local fallback"
    latency_tier = "real-time" if latency < 1 else ("interactive" if latency < 5 else "batch-tolerant")

    return result(
        summary=f"{app_type.title()} architecture for {users} concurrent users, {latency_tier} latency target, {hosting}.",
        formula="components = f(app_type, privacy, latency_tier)",
        steps=[
            f"1. Application type: {app_type}.",
            f"2. Core components: {', '.join(components)}.",
            f"3. Hosting: {hosting}.",
            f"4. Latency class: {latency_tier} (target {latency}s).",
            "5. Add observability, logging, and error handling at every boundary.",
        ],
        data={
            "app_type": app_type,
            "components": components,
            "hosting": hosting,
            "latency_tier": latency_tier,
            "max_latency_seconds": latency,
            "concurrent_users": int(users),
        },
        assumptions=["Architecture is a design aid; implementation choices remain with the engineer."],
    )


@register(
    "ai-model-explorer",
    domain=DOMAIN,
    level="core",
    category="model-explorer",
    name="Model Provider & Capability Explorer",
    description="Compares model providers and capabilities: context window, cost, modality, and best-fit use cases.",
    fields=[
        ToolField("task", "Primary task", "select", required=True, default="text-generation", options=[
            {"value": "text-generation", "label": "Text generation"},
            {"value": "code-generation", "label": "Code generation"},
            {"value": "embedding", "label": "Embeddings"},
            {"value": "vision", "label": "Vision / image understanding"},
            {"value": "audio", "label": "Audio / speech"},
        ]),
        ToolField("context_need", "Minimum context window (tokens)", "number", default=8192, min=256),
        ToolField("budget", "Monthly budget (USD)", "number", default=50, min=0),
    ],
)
def model_explorer(data: dict) -> dict:
    task = choose(data.get("task"), ["text-generation", "code-generation", "embedding", "vision", "audio"], label="Task", default="text-generation")
    context_need = number(data, "context_need", default=8192, min_value=256)
    budget = number(data, "budget", default=50, min_value=0)

    models: list[dict[str, Any]] = [
        {"provider": "OpenAI", "models": ["GPT-4o", "GPT-4o-mini", "GPT-3.5 Turbo"], "context": 128000, "strengths": ["General reasoning", "Function calling", "Multimodal"]},
        {"provider": "Anthropic", "models": ["Claude 3.5 Sonnet", "Claude 3 Haiku"], "context": 200000, "strengths": ["Long context", "Reasoning", "Safety"]},
        {"provider": "Google", "models": ["Gemini 1.5 Pro", "Gemini 1.5 Flash"], "context": 1000000, "strengths": ["Very long context", "Multimodal", "Cost efficiency"]},
        {"provider": "Local (Ollama/vLLM)", "models": ["Llama 3.1 8B", "Llama 3.1 70B", "Mixtral 8x7B"], "context": 32768, "strengths": ["Privacy", "No per-token cost", "Self-hosted"]},
    ]

    suitable: list[dict[str, Any]] = []
    for entry in models:
        fits_context = entry["context"] >= context_need
        est_monthly = budget  # placeholder; real cost requires usage data
        suitable.append({
            **entry,
            "fits_context": fits_context,
            "estimated_monthly_usd": round(est_monthly, 2),
        })

    return result(
        summary=f"{len(suitable)} provider(s) evaluated for {task}; context need {context_need:,} tokens; budget ${budget:.2f}/mo.",
        formula="fit = context_window >= required_context",
        steps=[
            f"1. Task: {task}.",
            f"2. Minimum context window: {context_need:,} tokens.",
            f"3. Monthly budget: ${budget:.2f}.",
            "4. Compare providers on context, cost, modality, and latency.",
            "5. Start with the smallest model that meets requirements.",
        ],
        data={"providers": suitable, "task": task, "context_need": int(context_need), "budget": budget},
        assumptions=["Pricing is illustrative; verify current provider rates before production use."],
    )


@register(
    "ai-llm-playground",
    domain=DOMAIN,
    level="core",
    category="llm-playground",
    name="LLM Playground",
    description="Educational simulator for experimenting with model parameters and prompts. No real provider call is made.",
    fields=[
        ToolField("prompt", "Prompt", "text", required=True, placeholder="Explain quantum computing to a 10-year-old"),
        ToolField("model", "Model", "select", default="gpt-4o-mini", options=[
            {"value": "gpt-4o-mini", "label": "GPT-4o-mini (simulated)"},
            {"value": "claude-3-haiku", "label": "Claude 3 Haiku (simulated)"},
            {"value": "gemini-1.5-flash", "label": "Gemini 1.5 Flash (simulated)"},
        ]),
        ToolField("temperature", "Temperature", "number", default=0.7, min=0, max=2),
        ToolField("max_tokens", "Max tokens", "number", default=256, min=1, max=4096),
        ToolField("system_prompt", "System prompt", "text", default="You are a helpful assistant."),
    ],
    requires_sandbox=False,
)
def llm_playground(data: dict) -> dict:
    prompt = text_input(data, "prompt", required=True)
    model = choose(data.get("model"), ["gpt-4o-mini", "claude-3-haiku", "gemini-1.5-flash"], label="Model", default="gpt-4o-mini")
    temperature = number(data, "temperature", default=0.7, min_value=0, max_value=2)
    max_tokens = integer(data, "max_tokens", default=256, min_value=1, max_value=4096)
    system_prompt = text_input(data, "system_prompt", default="You are a helpful assistant.")

    prompt_tokens = _estimate_tokens(system_prompt + prompt)
    est_output_tokens = min(max_tokens, max(32, prompt_tokens // 4))
    total_tokens = prompt_tokens + est_output_tokens

    simulated_response = (
        f"[SIMULATED RESPONSE — {model}]\n\n"
        f"This is an educational simulator. No AI provider was called.\n"
        f"Given your prompt ({prompt_tokens} estimated input tokens) at temperature {temperature}, "
        f"a real model would generate approximately {est_output_tokens} output tokens.\n"
        f"System prompt: {system_prompt}\n"
        f"User prompt: {prompt[:200]}{'...' if len(prompt) > 200 else ''}"
    )

    return result(
        summary=f"Simulated {model} response: {prompt_tokens} input + ~{est_output_tokens} output tokens ≈ {total_tokens} total.",
        formula="tokens ≈ chars × 0.28 + words × 0.15 + punctuation × 0.4",
        steps=[
            "1. Enter system prompt and user prompt.",
            "2. Select model and temperature.",
            "3. Review estimated token usage and simulated response.",
            "4. Adjust parameters and compare behavior.",
            "5. Connect a real provider for actual generation.",
        ],
        data={
            "model": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "prompt_tokens": prompt_tokens,
            "estimated_output_tokens": est_output_tokens,
            "total_tokens": total_tokens,
            "simulated": True,
        },
        assumptions=["Token counts are estimates; real tokenizers vary by model. No provider call is made."],
        warnings=["This is an educational simulator, not a live model endpoint."],
    )


@register(
    "ai-token-analyzer",
    domain=DOMAIN,
    level="core",
    category="token-analyzer",
    name="Token & Context Window Analyzer",
    description="Estimates token usage for prompts and responses, and computes context window utilization.",
    fields=[
        ToolField("system_prompt", "System prompt", "text", default=""),
        ToolField("user_prompt", "User prompt", "text", required=True, placeholder="Enter your prompt"),
        ToolField("context_window", "Model context window (tokens)", "number", default=8192, min=256),
        ToolField("expected_output", "Expected output tokens", "number", default=512, min=1),
    ],
)
def token_analyzer(data: dict) -> dict:
    system_prompt = text_input(data, "system_prompt", default="")
    user_prompt = text_input(data, "user_prompt", required=True)
    context_window = number(data, "context_window", default=8192, min_value=256)
    expected_output = number(data, "expected_output", default=512, min_value=1)

    system_tokens = _estimate_tokens(system_prompt)
    user_tokens = _estimate_tokens(user_prompt)
    input_tokens = system_tokens + user_tokens
    total_estimated = input_tokens + expected_output
    utilization = total_estimated / context_window
    remaining = context_window - total_estimated

    status = "ok" if utilization <= 0.75 else ("warning" if utilization <= 0.9 else "critical")

    return result(
        summary=f"Input: {input_tokens} tokens, expected output: {int(expected_output)} tokens, total: {int(total_estimated)} of {int(context_window)} window ({utilization:.0%} used).",
        formula="utilization = (input_tokens + expected_output) / context_window",
        steps=[
            f"1. System prompt: {system_tokens} tokens.",
            f"2. User prompt: {user_tokens} tokens.",
            f"3. Total input: {input_tokens} tokens.",
            f"4. Expected output: {int(expected_output)} tokens.",
            f"5. Context utilization: {utilization:.0%}; remaining: {max(0, remaining)} tokens.",
        ],
        data={
            "system_tokens": system_tokens,
            "user_tokens": user_tokens,
            "input_tokens": input_tokens,
            "expected_output": int(expected_output),
            "total_estimated": int(total_estimated),
            "context_window": int(context_window),
            "utilization": utilization,
            "remaining": max(0, remaining),
            "status": status,
        },
        assumptions=["Token counts are estimates; real tokenizers vary by model."],
        warnings=["Context window may be exceeded."] if utilization > 0.9 else [],
    )


@register(
    "ai-prompt-workspace",
    domain=DOMAIN,
    level="core",
    category="prompt-engineering",
    name="Prompt Engineering Workspace",
    description="Designs and structures prompts with system, developer, and user instruction layers.",
    fields=[
        ToolField("system_prompt", "System prompt", "text", required=True, placeholder="You are a helpful coding assistant."),
        ToolField("developer_prompt", "Developer instructions", "text", default=""),
        ToolField("user_prompt", "User prompt", "text", required=True, placeholder="Write a Python function to..."),
        ToolField("few_shot", "Few-shot examples", "text", default=""),
        ToolField("output_format", "Output format", "select", default="text", options=[
            {"value": "text", "label": "Free text"},
            {"value": "json", "label": "JSON"},
            {"value": "markdown", "label": "Markdown"},
            {"value": "code", "label": "Code"},
        ]),
    ],
)
def prompt_workspace(data: dict) -> dict:
    system = text_input(data, "system_prompt", required=True)
    developer = text_input(data, "developer_prompt", default="")
    user = text_input(data, "user_prompt", required=True)
    few_shot = text_input(data, "few_shot", default="")
    output_format = choose(data.get("output_format"), ["text", "json", "markdown", "code"], label="Output format", default="text")

    assembled_parts: list[str] = []
    if system:
        assembled_parts.append(f"[SYSTEM]\n{system}")
    if developer:
        assembled_parts.append(f"[DEVELOPER]\n{developer}")
    if few_shot:
        assembled_parts.append(f"[FEW-SHOT]\n{few_shot}")
    assembled_parts.append(f"[USER]\n{user}")
    assembled = "\n\n".join(assembled_parts)

    total_tokens = _estimate_tokens(assembled)
    instruction_layers = sum(1 for p in [system, developer, few_shot, user] if p)

    return result(
        summary=f"Assembled prompt: {instruction_layers} instruction layer(s), {total_tokens} estimated tokens, output format: {output_format}.",
        formula="total_tokens = estimate(system + developer + few_shot + user)",
        steps=[
            "1. Write the system prompt (identity and behavior).",
            "2. Add developer instructions (format, constraints).",
            "3. Include few-shot examples if helpful.",
            "4. Add the user prompt (the actual request).",
            "5. Select an output format and estimate tokens.",
        ],
        data={
            "assembled_prompt": assembled,
            "system_prompt": system,
            "developer_prompt": developer,
            "user_prompt": user,
            "few_shot": few_shot,
            "output_format": output_format,
            "total_tokens": total_tokens,
            "instruction_layers": instruction_layers,
        },
        assumptions=["Instruction hierarchy: system > developer > few-shot > user."],
    )


@register(
    "ai-prompt-comparison",
    domain=DOMAIN,
    level="core",
    category="prompt-engineering",
    name="Prompt Version Comparison Lab",
    description="Compares two prompt versions side by side: token count, structure, and estimated cost.",
    fields=[
        ToolField("version_a", "Prompt version A", "text", required=True),
        ToolField("version_b", "Prompt version B", "text", required=True),
        ToolField("label_a", "Label for version A", "text", default="Version A"),
        ToolField("label_b", "Label for version B", "text", default="Version B"),
        ToolField("price_per_1k", "Price per 1K tokens (USD)", "number", default=0.0015, min=0),
    ],
)
def prompt_comparison(data: dict) -> dict:
    version_a = text_input(data, "version_a", required=True)
    version_b = text_input(data, "version_b", required=True)
    label_a = text_input(data, "label_a", default="Version A")
    label_b = text_input(data, "label_b", default="Version B")
    price = number(data, "price_per_1k", default=0.0015, min_value=0)

    tokens_a = _estimate_tokens(version_a)
    tokens_b = _estimate_tokens(version_b)
    cost_a = (tokens_a / 1000) * price
    cost_b = (tokens_b / 1000) * price
    diff = tokens_b - tokens_a
    pct_change = (diff / tokens_a * 100) if tokens_a > 0 else 0

    return result(
        summary=f"{label_a}: {tokens_a} tokens (${cost_a:.4f}); {label_b}: {tokens_b} tokens (${cost_b:.4f}). Difference: {diff:+d} tokens ({pct_change:+.1f}%).",
        formula="cost = (tokens / 1000) × price_per_1k",
        steps=[
            f"1. {label_a}: {tokens_a} estimated tokens.",
            f"2. {label_b}: {tokens_b} estimated tokens.",
            f"3. Token difference: {diff:+d} ({pct_change:+.1f}%).",
            f"4. Cost per 1K calls at ${price}/1K tokens: {label_a} ${cost_a:.4f}, {label_b} ${cost_b:.4f}.",
            "5. Prefer the shorter prompt unless quality requires the longer one.",
        ],
        data={
            "label_a": label_a,
            "label_b": label_b,
            "tokens_a": tokens_a,
            "tokens_b": tokens_b,
            "cost_a": cost_a,
            "cost_b": cost_b,
            "token_diff": diff,
            "pct_change": pct_change,
            "price_per_1k": price,
        },
        assumptions=["Token counts are estimates; cost is per 1,000 calls of the prompt only."],
    )


@register(
    "ai-structured-output",
    domain=DOMAIN,
    level="core",
    category="structured-output",
    name="Structured Output & JSON Schema Builder",
    description="Builds a JSON Schema for structured model outputs and validates example data against it.",
    fields=[
        ToolField("schema_name", "Schema name", "text", required=True, default="ExtractionResult"),
        ToolField("fields_json", "Fields (JSON)", "text", required=True, placeholder='{"name": {"type": "string"}, "age": {"type": "integer"}}'),
        ToolField("example_json", "Example output (JSON)", "text", default='{"name": "Ada", "age": 36}'),
    ],
)
def structured_output(data: dict) -> dict:
    schema_name = text_input(data, "schema_name", required=True)
    fields_json = text_input(data, "fields_json", required=True)
    example_json = text_input(data, "example_json", default="")

    import json as _json

    try:
        fields = _json.loads(fields_json)
    except _json.JSONDecodeError as exc:
        raise ToolInputError(f"Invalid JSON in fields: {exc}") from exc

    if not isinstance(fields, dict):
        raise ToolInputError("Fields must be a JSON object.")

    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": schema_name,
        "type": "object",
        "properties": fields,
        "required": list(fields.keys()),
        "additionalProperties": False,
    }

    validation: list[str] = []
    example_valid = True
    if example_json.strip():
        try:
            example = _json.loads(example_json)
            for key in fields:
                if key not in example:
                    validation.append(f"Missing required field: {key}")
                    example_valid = False
            for key in example:
                if key not in fields:
                    validation.append(f"Unexpected field: {key}")
                    example_valid = False
        except _json.JSONDecodeError as exc:
            validation.append(f"Invalid example JSON: {exc}")
            example_valid = False

    return result(
        summary=f"JSON Schema '{schema_name}' built with {len(fields)} field(s). Example valid: {example_valid}.",
        formula="schema = {type: object, properties: fields, required: all_fields}",
        steps=[
            f"1. Schema name: {schema_name}.",
            f"2. Fields defined: {', '.join(fields.keys())}.",
            f"3. additionalProperties set to false for strict output.",
            f"4. Example validation: {'passed' if example_valid else 'failed'} — {', '.join(validation) if validation else 'no issues'}.",
            "5. Use this schema with a model's structured output / function calling mode.",
        ],
        data={"schema": schema, "example_valid": example_valid, "validation": validation, "field_count": len(fields)},
        assumptions=["JSON Schema Draft 2020-12. Validate provider support for structured output before use."],
    )


@register(
    "ai-function-calling",
    domain=DOMAIN,
    level="core",
    category="function-calling",
    name="Function Calling Simulator",
    description="Simulates function calling: defines tools, matches user requests to tools, and generates tool call arguments.",
    fields=[
        ToolField("user_request", "User request", "text", required=True, placeholder="What is the weather in Tokyo?"),
        ToolField("tools_json", "Available tools (JSON)", "text", required=True, placeholder='[{"name": "get_weather", "parameters": {"city": "string"}}]'),
        ToolField("strict_mode", "Strict argument validation", "select", default="true", options=[
            {"value": "true", "label": "Yes"},
            {"value": "false", "label": "No"},
        ]),
    ],
)
def function_calling(data: dict) -> dict:
    user_request = text_input(data, "user_request", required=True)
    tools_json = text_input(data, "tools_json", required=True)
    strict = boolean(data, "strict_mode", default=True)

    import json as _json

    try:
        tools = _json.loads(tools_json)
    except _json.JSONDecodeError as exc:
        raise ToolInputError(f"Invalid JSON in tools: {exc}") from exc

    if not isinstance(tools, list):
        raise ToolInputError("Tools must be a JSON array.")

    # Simple keyword matching for educational simulation
    request_lower = user_request.lower()
    matched_tool = None
    matched_args: dict[str, Any] = {}
    for tool in tools:
        if not isinstance(tool, dict):
            continue
        name = tool.get("name", "")
        params = tool.get("parameters", {}) or {}
        # naive keyword match: tool name words in request
        name_words = str(name).lower().split("_")
        if any(w and w in request_lower for w in name_words if len(w) > 2):
            matched_tool = tool
            for param_name in params.keys():
                if param_name in request_lower:
                    matched_args[param_name] = "<extracted from request>"
            break

    if matched_tool:
        call = {
            "name": matched_tool.get("name"),
            "arguments": matched_args if matched_args else {"note": "no arguments extracted from request"},
        }
        summary = f"Matched tool '{matched_tool.get('name')}' with {len(matched_args)} argument(s)."
    else:
        call = None
        summary = "No matching tool found for this request."

    return result(
        summary=summary,
        formula="tool_match = keyword_overlap(user_request, tool_names)",
        steps=[
            "1. Define available tools with names and parameter schemas.",
            "2. Parse the user request for tool-relevant keywords.",
            "3. Match request to the best tool.",
            "4. Extract argument values from the request text.",
            "5. Generate the function call (simulated).",
        ],
        data={
            "user_request": user_request,
            "tools": tools,
            "strict_mode": strict,
            "matched_tool": matched_tool.get("name") if matched_tool else None,
            "arguments": matched_args,
            "call": call,
            "simulated": True,
        },
        assumptions=["This is an educational simulator; real function calling requires a model that supports tool use."],
        warnings=["Argument extraction is heuristic (keyword-based), not semantic."],
    )


@register(
    "ai-api-integration",
    domain=DOMAIN,
    level="core",
    category="api-integration",
    name="API Integration Workspace",
    description="Designs API integration for AI applications: endpoints, authentication, retry policy, and error handling.",
    fields=[
        ToolField("api_name", "API name", "text", required=True, default="Weather API"),
        ToolField("base_url", "Base URL", "text", required=True, default="https://api.example.com/v1"),
        ToolField("auth_type", "Authentication type", "select", default="bearer", options=[
            {"value": "bearer", "label": "Bearer token"},
            {"value": "api-key", "label": "API key header"},
            {"value": "none", "label": "No auth"},
        ]),
        ToolField("retry_count", "Max retry attempts", "number", default=3, min=0, max=10),
        ToolField("timeout_sec", "Request timeout (seconds)", "number", default=10, min=1, max=120),
    ],
)
def api_integration(data: dict) -> dict:
    api_name = text_input(data, "api_name", required=True)
    base_url = text_input(data, "base_url", required=True)
    auth_type = choose(data.get("auth_type"), ["bearer", "api-key", "none"], label="Auth type", default="bearer")
    retry_count = integer(data, "retry_count", default=3, min_value=0, max_value=10)
    timeout = number(data, "timeout_sec", default=10, min_value=1, max_value=120)

    if not base_url.startswith(("http://", "https://")):
        raise ToolInputError("Base URL must start with http:// or https://")

    retry_strategy = "exponential backoff" if retry_count > 0 else "no retry"
    timeout_tier = "aggressive" if timeout < 5 else ("standard" if timeout < 30 else "lenient")

    return result(
        summary=f"API integration for '{api_name}': {auth_type} auth, {retry_count} retries ({retry_strategy}), {timeout}s timeout ({timeout_tier}).",
        formula="retry_strategy = exponential_backoff if retries > 0 else none",
        steps=[
            f"1. API: {api_name} at {base_url}.",
            f"2. Authentication: {auth_type}.",
            f"3. Retry policy: {retry_count} attempts with {retry_strategy}.",
            f"4. Timeout: {timeout}s ({timeout_tier}).",
            "5. Add circuit breaker and rate-limit handling for production.",
        ],
        data={
            "api_name": api_name,
            "base_url": base_url,
            "auth_type": auth_type,
            "retry_count": int(retry_count),
            "timeout_sec": timeout,
            "retry_strategy": retry_strategy,
            "timeout_tier": timeout_tier,
        },
        assumptions=["API credentials must be managed server-side, never in the frontend."],
    )


@register(
    "ai-document-ingestion",
    domain=DOMAIN,
    level="core",
    category="document-ingestion",
    name="Document Ingestion & Parsing Lab",
    description="Analyzes document ingestion: file types, text extraction estimates, chunk counts, and preprocessing steps.",
    fields=[
        ToolField("file_count", "Number of documents", "number", required=True, default=10, min=1),
        ToolField("avg_pages", "Average pages per document", "number", default=5, min=1),
        ToolField("avg_words_per_page", "Average words per page", "number", default=300, min=10),
        ToolField("chunk_size", "Chunk size (words)", "number", default=500, min=50),
        ToolField("chunk_overlap", "Chunk overlap (words)", "number", default=50, min=0),
    ],
)
def document_ingestion(data: dict) -> dict:
    file_count = integer(data, "file_count", required=True, min_value=1)
    avg_pages = number(data, "avg_pages", default=5, min_value=1)
    avg_words = number(data, "avg_words_per_page", default=300, min_value=10)
    chunk_size = number(data, "chunk_size", default=500, min_value=50)
    chunk_overlap = number(data, "chunk_overlap", default=50, min_value=0)

    require(chunk_overlap < chunk_size, "Chunk overlap must be less than chunk size.")

    total_words = file_count * avg_pages * avg_words
    effective_chunk = chunk_size - chunk_overlap
    est_chunks = max(1, math.ceil(total_words / effective_chunk))
    est_tokens = int(total_words * 1.3)

    return result(
        summary=f"{file_count} document(s), ~{int(total_words):,} words, ~{est_chunks} chunks of {chunk_size} words with {chunk_overlap}-word overlap.",
        formula="chunks = ceil(total_words / (chunk_size - overlap))",
        steps=[
            f"1. Documents: {file_count} × {avg_pages} pages × {avg_words} words = {int(total_words):,} words.",
            f"2. Effective chunk size: {chunk_size} − {chunk_overlap} = {effective_chunk} words.",
            f"3. Estimated chunks: {est_chunks}.",
            f"4. Estimated tokens: ~{est_tokens:,}.",
            "5. Estimate embedding and vector storage costs from chunk count.",
        ],
        data={
            "file_count": int(file_count),
            "total_words": int(total_words),
            "chunk_size": int(chunk_size),
            "chunk_overlap": int(chunk_overlap),
            "effective_chunk": int(effective_chunk),
            "estimated_chunks": est_chunks,
            "estimated_tokens": est_tokens,
        },
        assumptions=["Word counts are estimates; actual tokenization varies by model."],
    )


@register(
    "ai-chunking-explorer",
    domain=DOMAIN,
    level="core",
    category="chunking-explorer",
    name="Text Chunking Strategy Explorer",
    description="Compares chunking strategies (fixed-size, sentence-based, paragraph-based) on a sample text.",
    fields=[
        ToolField("sample_text", "Sample text", "text", required=True, placeholder="Paste text to analyze chunking..."),
        ToolField("strategy", "Chunking strategy", "select", default="fixed", options=[
            {"value": "fixed", "label": "Fixed-size"},
            {"value": "sentence", "label": "Sentence-based"},
            {"value": "paragraph", "label": "Paragraph-based"},
        ]),
        ToolField("chunk_size", "Target chunk size (words)", "number", default=200, min=20),
        ToolField("overlap", "Overlap (words)", "number", default=20, min=0),
    ],
)
def chunking_explorer(data: dict) -> dict:
    text = text_input(data, "sample_text", required=True)
    strategy = choose(data.get("strategy"), ["fixed", "sentence", "paragraph"], label="Strategy", default="fixed")
    chunk_size = number(data, "chunk_size", default=200, min_value=20)
    overlap = number(data, "overlap", default=20, min_value=0)

    require(overlap < chunk_size, "Overlap must be less than chunk size.")

    words = text.split()
    total_words = len(words)

    if strategy == "fixed":
        step = chunk_size - overlap
        chunks: list[str] = []
        i = 0
        while i < total_words:
            chunks.append(" ".join(words[i : i + int(chunk_size)]))
            i += int(step)
    elif strategy == "sentence":
        sentences = re.split(r"(?<=[.!?])\s+", text)
        chunks = []
        current = []
        current_words = 0
        for sentence in sentences:
            sw = len(sentence.split())
            if current_words + sw > chunk_size and current:
                chunks.append(" ".join(current))
                current = []
                current_words = 0
            current.append(sentence)
            current_words += sw
        if current:
            chunks.append(" ".join(current))
    else:  # paragraph
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks = []
        current = []
        current_words = 0
        for para in paragraphs:
            pw = len(para.split())
            if current_words + pw > chunk_size and current:
                chunks.append("\n\n".join(current))
                current = []
                current_words = 0
            current.append(para)
            current_words += pw
        if current:
            chunks.append("\n\n".join(current))

    chunk_sizes = [len(c.split()) for c in chunks]
    avg_size = statistics.mean(chunk_sizes) if chunk_sizes else 0
    min_size = min(chunk_sizes) if chunk_sizes else 0
    max_size = max(chunk_sizes) if chunk_sizes else 0

    return result(
        summary=f"{strategy} chunking: {len(chunks)} chunks, avg {avg_size:.0f} words (range {min_size}-{max_size}).",
        formula="chunks = f(text, strategy, chunk_size, overlap)",
        steps=[
            f"1. Strategy: {strategy}.",
            f"2. Target chunk size: {chunk_size} words, overlap: {overlap} words.",
            f"3. Total words: {total_words}.",
            f"4. Produced {len(chunks)} chunk(s).",
            f"5. Average chunk: {avg_size:.0f} words, range {min_size}-{max_size}.",
        ],
        data={
            "strategy": strategy,
            "chunk_size": int(chunk_size),
            "overlap": int(overlap),
            "total_words": total_words,
            "num_chunks": len(chunks),
            "avg_chunk_words": round(avg_size, 1),
            "min_chunk_words": min_size,
            "max_chunk_words": max_size,
            "chunks": chunks[:10],
        },
        assumptions=["Sentence/paragraph splitting uses heuristic rules; results vary by text structure."],
    )


@register(
    "ai-embeddings-explorer",
    domain=DOMAIN,
    level="core",
    category="embeddings-explorer",
    name="Embeddings Explorer",
    description="Computes embeddings for text inputs and shows pairwise cosine similarities.",
    fields=[
        ToolField("texts", "Texts (one per line)", "text", required=True, placeholder="king\nqueen\napple\nbanana"),
        ToolField("model", "Embedding model", "select", default="all-minilm-l6-v2", options=[
            {"value": "all-minilm-l6-v2", "label": "all-MiniLM-L6-v2 (local)"},
            {"value": "tfidf", "label": "TF-IDF (fallback)"},
        ]),
        ToolField("top_pairs", "Show top N similar pairs", "number", default=5, min=1, max=20),
    ],
)
def embeddings_explorer(data: dict) -> dict:
    raw_texts = text_input(data, "texts", required=True)
    model = choose(data.get("model"), ["all-minilm-l6-v2", "tfidf"], label="Model", default="all-minilm-l6-v2")
    top_pairs = integer(data, "top_pairs", default=5, min_value=1, max_value=20)

    texts = [t.strip() for t in raw_texts.split("\n") if t.strip()]
    require(len(texts) >= 2, "Provide at least two texts.")

    embeddings = _embed_texts(texts)

    pairs: list[dict[str, Any]] = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            sim = _cosine_sim(embeddings[i].tolist(), embeddings[j].tolist())
            pairs.append({"i": i, "j": j, "text_i": texts[i], "text_j": texts[j], "similarity": sim})

    pairs.sort(key=lambda p: p["similarity"], reverse=True)
    top = pairs[:top_pairs]

    return result(
        summary=f"Embedded {len(texts)} text(s) with {model}; {len(pairs)} pairwise similarities computed.",
        formula="similarity = cosine(embedding_i, embedding_j)",
        steps=[
            f"1. Texts: {len(texts)}.",
            f"2. Model: {model} (embedding dimension: {embeddings.shape[1]}).",
            f"3. Computed {len(pairs)} pairwise cosine similarities.",
            f"4. Top {top_pairs} most similar pairs shown below.",
            "5. Use embeddings for semantic search, clustering, or RAG retrieval.",
        ],
        data={
            "model": model,
            "num_texts": len(texts),
            "embedding_dim": int(embeddings.shape[1]),
            "num_pairs": len(pairs),
            "top_pairs": top,
            "all_pairs": pairs,
        },
        assumptions=["Local embeddings via sentence-transformers; TF-IDF fallback when unavailable."],
    )


@register(
    "ai-vector-search",
    domain=DOMAIN,
    level="core",
    category="vector-search",
    name="Vector Search Playground",
    description="Performs semantic search over a document corpus using embeddings and cosine similarity.",
    fields=[
        ToolField("documents", "Documents (one per line)", "text", required=True, placeholder="The capital of France is Paris.\nApples are red fruits.\nPython is a programming language."),
        ToolField("query", "Search query", "text", required=True, placeholder="What is the capital of France?"),
        ToolField("top_k", "Top K results", "number", default=3, min=1, max=20),
        ToolField("model", "Embedding model", "select", default="all-minilm-l6-v2", options=[
            {"value": "all-minilm-l6-v2", "label": "all-MiniLM-L6-v2 (local)"},
            {"value": "tfidf", "label": "TF-IDF (fallback)"},
        ]),
    ],
)
def vector_search(data: dict) -> dict:
    raw_docs = text_input(data, "documents", required=True)
    query = text_input(data, "query", required=True)
    top_k = integer(data, "top_k", default=3, min_value=1, max_value=20)
    model = choose(data.get("model"), ["all-minilm-l6-v2", "tfidf"], label="Model", default="all-minilm-l6-v2")

    docs = [d.strip() for d in raw_docs.split("\n") if d.strip()]
    require(len(docs) >= 1, "Provide at least one document.")

    all_texts = [query] + docs
    embeddings = _embed_texts(all_texts)
    query_emb = embeddings[0]
    doc_embs = embeddings[1:]

    scores: list[dict[str, Any]] = []
    for idx, doc_emb in enumerate(doc_embs):
        sim = _cosine_sim(query_emb.tolist(), doc_emb.tolist())
        scores.append({"index": idx, "document": docs[idx], "similarity": sim})

    scores.sort(key=lambda s: s["similarity"], reverse=True)
    top = scores[:top_k]

    return result(
        summary=f"Vector search: '{query}' over {len(docs)} document(s); top {top_k} result(s) by cosine similarity.",
        formula="score = cosine(query_embedding, document_embedding)",
        steps=[
            f"1. Query: {query}.",
            f"2. Documents: {len(docs)}.",
            f"3. Model: {model}.",
            f"4. Ranked {len(scores)} documents by cosine similarity.",
            f"5. Top {top_k} results returned.",
        ],
        data={
            "query": query,
            "model": model,
            "num_documents": len(docs),
            "top_k": top_k,
            "results": top,
        },
        assumptions=["Cosine similarity on sentence-transformer or TF-IDF embeddings."],
    )


@register(
    "ai-rag-pipeline",
    domain=DOMAIN,
    level="core",
    category="rag-pipeline",
    name="RAG Pipeline Builder",
    description="Configures a RAG pipeline: ingestion, retrieval, generation, and citation settings.",
    fields=[
        ToolField("pipeline_name", "Pipeline name", "text", required=True, default="Academic RAG"),
        ToolField("chunk_strategy", "Chunking strategy", "select", default="sentence", options=[
            {"value": "fixed", "label": "Fixed-size"},
            {"value": "sentence", "label": "Sentence-based"},
            {"value": "paragraph", "label": "Paragraph-based"},
        ]),
        ToolField("top_k", "Retrieval top-K", "number", default=5, min=1, max=20),
        ToolField("rerank", "Use reranker", "select", default="false", options=[
            {"value": "true", "label": "Yes"},
            {"value": "false", "label": "No"},
        ]),
        ToolField("citations", "Include citations", "select", default="true", options=[
            {"value": "true", "label": "Yes"},
            {"value": "false", "label": "No"},
        ]),
    ],
)
def rag_pipeline(data: dict) -> dict:
    name = text_input(data, "pipeline_name", required=True)
    chunk_strategy = choose(data.get("chunk_strategy"), ["fixed", "sentence", "paragraph"], label="Chunk strategy", default="sentence")
    top_k = integer(data, "top_k", default=5, min_value=1, max_value=20)
    rerank = boolean(data, "rerank", default=False)
    citations = boolean(data, "citations", default=True)

    stages: list[str] = [
        "Document ingestion",
        f"Chunking ({chunk_strategy})",
        "Embedding generation",
        "Vector storage",
        f"Semantic retrieval (top-{top_k})",
    ]
    if rerank:
        stages.append("Reranking")
    stages.extend(["Context construction", "Grounded generation"])
    if citations:
        stages.append("Citation attribution")

    return result(
        summary=f"RAG pipeline '{name}': {len(stages)} stages, retrieval top-{top_k}, rerank={rerank}, citations={citations}.",
        formula="pipeline = [ingestion, chunking, embedding, storage, retrieval, generation]",
        steps=[
            f"1. Pipeline: {name}.",
            f"2. Chunking: {chunk_strategy}.",
            f"3. Retrieval: top-{top_k} documents.",
            f"4. Reranker: {'enabled' if rerank else 'disabled'}.",
            f"5. Citations: {'enabled' if citations else 'disabled'}.",
            "6. Connect document store, embedding model, and LLM to execute.",
        ],
        data={
            "name": name,
            "chunk_strategy": chunk_strategy,
            "top_k": int(top_k),
            "rerank": rerank,
            "citations": citations,
            "stages": stages,
        },
        assumptions=["This is a configuration tool; execution requires a RAG backend."],
    )


@register(
    "ai-retrieval-eval",
    domain=DOMAIN,
    level="core",
    category="retrieval-eval",
    name="Retrieval & Reranking Evaluation Lab",
    description="Computes retrieval metrics: precision@K, recall@K, MRR, and nDCG from retrieved vs. relevant documents.",
    fields=[
        ToolField("retrieved", "Retrieved doc IDs (comma-separated)", "text", required=True, placeholder="doc1,doc3,doc2,doc5,doc4"),
        ToolField("relevant", "Relevant doc IDs (comma-separated)", "text", required=True, placeholder="doc2,doc4,doc1"),
        ToolField("k", "K for @K metrics", "number", default=5, min=1, max=100),
    ],
)
def retrieval_eval(data: dict) -> dict:
    retrieved_raw = text_input(data, "retrieved", required=True)
    relevant_raw = text_input(data, "relevant", required=True)
    k = integer(data, "k", default=5, min_value=1, max_value=100)

    retrieved = [d.strip() for d in retrieved_raw.split(",") if d.strip()]
    relevant = [d.strip() for d in relevant_raw.split(",") if d.strip()]
    require(len(retrieved) > 0 and len(relevant) > 0, "Provide at least one retrieved and one relevant ID.")

    retrieved_k = retrieved[:k]
    relevant_set = set(relevant)
    retrieved_set = set(retrieved_k)

    true_positives = len(retrieved_set & relevant_set)
    precision = true_positives / len(retrieved_k) if retrieved_k else 0.0
    recall = true_positives / len(relevant_set) if relevant_set else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # MRR
    mrr = 0.0
    for rank, doc_id in enumerate(retrieved_k, start=1):
        if doc_id in relevant_set:
            mrr = 1.0 / rank
            break

    # nDCG
    dcg = 0.0
    for rank, doc_id in enumerate(retrieved_k, start=1):
        if doc_id in relevant_set:
            dcg += 1.0 / math.log2(rank + 1)
    ideal_ranks = min(k, len(relevant_set))
    idcg = sum(1.0 / math.log2(r + 1) for r in range(1, ideal_ranks + 1))
    ndcg = dcg / idcg if idcg > 0 else 0.0

    return result(
        summary=f"Precision@{k}={precision:.3f}, Recall@{k}={recall:.3f}, F1={f1:.3f}, MRR={mrr:.3f}, nDCG@{k}={ndcg:.3f}.",
        formula="precision = |retrieved ∩ relevant| / |retrieved|; recall = |retrieved ∩ relevant| / |relevant|",
        steps=[
            f"1. Retrieved: {len(retrieved)} documents, top-{k}: {retrieved_k}.",
            f"2. Relevant: {len(relevant)} documents.",
            f"3. Overlap: {true_positives} document(s).",
            f"4. Precision@{k} = {precision:.3f}, Recall@{k} = {recall:.3f}, F1 = {f1:.3f}.",
            f"5. MRR = {mrr:.3f}, nDCG@{k} = {ndcg:.3f}.",
        ],
        data={
            "k": int(k),
            "retrieved": retrieved,
            "relevant": relevant,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "mrr": round(mrr, 4),
            "ndcg": round(ndcg, 4),
        },
        assumptions=["Relevance judgments are binary (relevant/not relevant)."],
    )


@register(
    "ai-grounded-analyzer",
    domain=DOMAIN,
    level="core",
    category="grounded-analyzer",
    name="Grounded Response Analyzer",
    description="Analyzes whether a response is grounded in provided context using keyword overlap and entailment heuristics.",
    fields=[
        ToolField("response", "Model response", "text", required=True, placeholder="The model's generated answer..."),
        ToolField("context", "Source context", "text", required=True, placeholder="The retrieved documents..."),
        ToolField("claims", "Claims to verify (one per line)", "text", default=""),
    ],
)
def grounded_analyzer(data: dict) -> dict:
    response = text_input(data, "response", required=True)
    context = text_input(data, "context", required=True)
    claims_raw = text_input(data, "claims", default="")

    response_words = set(w.lower().strip(string.punctuation) for w in response.split() if len(w) > 3)
    context_words = set(w.lower().strip(string.punctuation) for w in context.split() if len(w) > 3)

    if response_words:
        overlap = len(response_words & context_words) / len(response_words)
    else:
        overlap = 0.0

    claims = [c.strip() for c in claims_raw.split("\n") if c.strip()]
    claim_results: list[dict[str, Any]] = []
    for claim in claims:
        claim_words = set(w.lower().strip(string.punctuation) for w in claim.split() if len(w) > 3)
        claim_overlap = len(claim_words & context_words) / len(claim_words) if claim_words else 0.0
        claim_results.append({
            "claim": claim,
            "grounded": claim_overlap >= 0.5,
            "overlap": round(claim_overlap, 3),
        })

    grounded = overlap >= 0.5
    status = "grounded" if grounded else ("partial" if overlap >= 0.25 else "ungrounded")

    return result(
        summary=f"Response groundedness: {status} (overlap {overlap:.0%} of content words appear in context).",
        formula="overlap = |response_words ∩ context_words| / |response_words|",
        steps=[
            "1. Extract content words from response and context.",
            "2. Compute word overlap ratio.",
            "3. Classify: grounded (≥50%), partial (25-50%), ungrounded (<25%).",
            f"4. {len(claims)} individual claim(s) checked.",
            "5. Use as a heuristic; verify with human review for critical claims.",
        ],
        data={
            "response": response,
            "context": context,
            "overlap": round(overlap, 4),
            "status": status,
            "grounded": grounded,
            "claims": claim_results,
        },
        assumptions=["Keyword overlap is a heuristic, not true semantic entailment."],
        warnings=["This heuristic can produce false positives and negatives."],
    )


@register(
    "ai-response-testing",
    domain=DOMAIN,
    level="core",
    category="response-testing",
    name="AI Response Testing Workspace",
    description="Creates test cases for AI responses: expected outputs, pass/fail criteria, and regression tracking.",
    fields=[
        ToolField("test_name", "Test name", "text", required=True, default="Greeting response"),
        ToolField("prompt", "Test prompt", "text", required=True, placeholder="Say hello in French"),
        ToolField("expected", "Expected output (substring)", "text", default="bonjour"),
        ToolField("case_sensitive", "Case sensitive match", "select", default="false", options=[
            {"value": "true", "label": "Yes"},
            {"value": "false", "label": "No"},
        ]),
    ],
)
def response_testing(data: dict) -> dict:
    test_name = text_input(data, "test_name", required=True)
    prompt = text_input(data, "prompt", required=True)
    expected = text_input(data, "expected", default="")
    case_sensitive = boolean(data, "case_sensitive", default=False)

    actual = text_input(data, "actual", default="")  # actual model response to test

    passed = False
    reason = ""
    if not actual:
        passed = None
        reason = "No actual response provided; test is pending execution."
    elif case_sensitive:
        passed = expected in actual
        reason = f"Expected '{expected}' {'found' if passed else 'not found'} in actual response."
    else:
        passed = expected.lower() in actual.lower()
        reason = f"Expected '{expected}' {'found' if passed else 'not found'} in actual response (case-insensitive)."

    return result(
        summary=f"Test '{test_name}': {'passed' if passed is True else 'failed' if passed is False else 'pending'}. {reason}",
        formula="pass = expected_substring ∈ actual_response",
        steps=[
            f"1. Test: {test_name}.",
            f"2. Prompt: {prompt}.",
            f"3. Expected: {expected or '(none — manual review)'}.",
            f"4. Case sensitive: {case_sensitive}.",
            f"5. Result: {reason}.",
        ],
        data={
            "test_name": test_name,
            "prompt": prompt,
            "expected": expected,
            "case_sensitive": case_sensitive,
            "actual": actual,
            "passed": passed,
            "reason": reason,
        },
        assumptions=["Substring matching is a heuristic; use LLM-as-judge for nuanced evaluation."],
    )


@register(
    "ai-model-comparison",
    domain=DOMAIN,
    level="core",
    category="model-comparison",
    name="Model Comparison Lab",
    description="Compares two model outputs side by side: token usage, length, and similarity.",
    fields=[
        ToolField("output_a", "Model A output", "text", required=True),
        ToolField("output_b", "Model B output", "text", required=True),
        ToolField("label_a", "Model A label", "text", default="Model A"),
        ToolField("label_b", "Model B label", "text", default="Model B"),
        ToolField("prompt", "Shared prompt", "text", default=""),
    ],
)
def model_comparison(data: dict) -> dict:
    output_a = text_input(data, "output_a", required=True)
    output_b = text_input(data, "output_b", required=True)
    label_a = text_input(data, "label_a", default="Model A")
    label_b = text_input(data, "label_b", default="Model B")
    prompt = text_input(data, "prompt", default="")

    tokens_a = _estimate_tokens(output_a)
    tokens_b = _estimate_tokens(output_b)
    len_a = len(output_a)
    len_b = len(output_b)

    # Semantic similarity via embeddings
    emb = _embed_texts([output_a, output_b])
    similarity = _cosine_sim(emb[0].tolist(), emb[1].tolist())

    token_diff = tokens_b - tokens_a
    len_diff = len_b - len_a

    return result(
        summary=f"{label_a}: {tokens_a} tokens ({len_a} chars); {label_b}: {tokens_b} tokens ({len_b} chars). Semantic similarity: {similarity:.3f}.",
        formula="similarity = cosine(embedding_a, embedding_b)",
        steps=[
            f"1. {label_a}: {tokens_a} tokens, {len_a} characters.",
            f"2. {label_b}: {tokens_b} tokens, {len_b} characters.",
            f"3. Token difference: {token_diff:+d}, character difference: {len_diff:+d}.",
            f"4. Semantic similarity: {similarity:.3f} (1.0 = identical meaning).",
            "5. Review outputs for quality, accuracy, and style differences.",
        ],
        data={
            "label_a": label_a,
            "label_b": label_b,
            "prompt": prompt,
            "output_a": output_a,
            "output_b": output_b,
            "tokens_a": tokens_a,
            "tokens_b": tokens_b,
            "chars_a": len_a,
            "chars_b": len_b,
            "token_diff": token_diff,
            "char_diff": len_diff,
            "similarity": round(similarity, 4),
        },
        assumptions=["Similarity computed via local embeddings; not a quality judgment."],
    )


@register(
    "ai-architecture-visualizer",
    domain=DOMAIN,
    level="core",
    category="architecture-visualizer",
    name="AI Application Architecture Visualizer",
    description="Generates a text-based architecture diagram (Mermaid) for an AI application.",
    fields=[
        ToolField("app_type", "Application type", "select", required=True, default="rag", options=[
            {"value": "rag", "label": "RAG system"},
            {"value": "agent", "label": "AI agent"},
            {"value": "chatbot", "label": "Chatbot"},
            {"value": "multimodal", "label": "Multimodal app"},
        ]),
        ToolField("include_observability", "Include observability", "select", default="true", options=[
            {"value": "true", "label": "Yes"},
            {"value": "false", "label": "No"},
        ]),
    ],
)
def architecture_visualizer(data: dict) -> dict:
    app_type = choose(data.get("app_type"), ["rag", "agent", "chatbot", "multimodal"], label="App type", default="rag")
    observability = boolean(data, "include_observability", default=True)

    if app_type == "rag":
        mermaid = """graph TD
    User[User] --> UI[Interface]
    UI --> Query[Query input]
    Query --> Embed[Embedding model]
    Embed --> VS[Vector store]
    VS --> Ret[Retrieval top-K]
    Ret --> Context[Context builder]
    Context --> LLM[LLM generator]
    LLM --> Cite[Citation layer]
    Cite --> Resp[Response to user]"""
    elif app_type == "agent":
        mermaid = """graph TD
    User[User] --> UI[Interface]
    UI --> Orch[Agent orchestrator]
    Orch --> Mem[Memory store]
    Orch --> Tools[Tool registry]
    Tools --> Exec[Tool execution]
    Exec --> Orch
    Orch --> LLM[LLM planner]
    LLM --> Orch
    Orch --> Out[Output to user]"""
    elif app_type == "chatbot":
        mermaid = """graph TD
    User[User] --> UI[Interface]
    UI --> Prompt[Prompt manager]
    Prompt --> LLM[LLM]
    LLM --> Resp[Response formatter]
    Resp --> User"""
    else:
        mermaid = """graph TD
    User[User] --> UI[Interface]
    UI --> Router[Modality router]
    Router --> Proc[Media processor]
    Proc --> MModel[Multimodal model]
    MModel --> Synth[Output synthesizer]
    Synth --> User"""

    if observability:
        mermaid += """
    LLM --> Obs[Observability / tracing]
    Obs --> Metrics[Metrics & alerts]"""

    return result(
        summary=f"{app_type.title()} architecture diagram generated ({'with' if observability else 'without'} observability).",
        formula="diagram = f(app_type, observability)",
        steps=[
            f"1. Application type: {app_type}.",
            "2. Components and data flow defined.",
            f"3. Observability: {'included' if observability else 'omitted'}.",
            "4. Mermaid diagram generated below.",
            "5. Copy into any Mermaid-compatible viewer.",
        ],
        data={"app_type": app_type, "observability": observability, "mermaid": mermaid},
        assumptions=["Diagram is a design aid; implement components per your infrastructure."],
    )


# =====================================================================
# ADVANCED TOOLS (10)
# =====================================================================


@register(
    "ai-agent-builder",
    domain=DOMAIN,
    level="advanced",
    category="agent-builder",
    name="AI Agent Builder",
    description="Configures an AI agent: purpose, available tools, permissions, and execution steps.",
    fields=[
        ToolField("agent_name", "Agent name", "text", required=True, default="Research Assistant"),
        ToolField("purpose", "Agent purpose", "text", required=True, placeholder="Helps users research academic topics"),
        ToolField("tools", "Available tools (comma-separated)", "text", default="web_search, document_reader"),
        ToolField("permissions", "Tool permissions (comma-separated)", "text", default="read_only"),
        ToolField("max_steps", "Max execution steps", "number", default=10, min=1, max=50),
    ],
)
def agent_builder(data: dict) -> dict:
    name = text_input(data, "agent_name", required=True)
    purpose = text_input(data, "purpose", required=True)
    tools_raw = text_input(data, "tools", default="")
    permissions_raw = text_input(data, "permissions", default="")
    max_steps = integer(data, "max_steps", default=10, min_value=1, max_value=50)

    tools = [t.strip() for t in tools_raw.split(",") if t.strip()]
    permissions = [p.strip() for p in permissions_raw.split(",") if p.strip()]

    return result(
        summary=f"Agent '{name}' configured: {len(tools)} tool(s), {len(permissions)} permission(s), max {max_steps} steps.",
        formula="agent = {name, purpose, tools, permissions, max_steps}",
        steps=[
            f"1. Agent: {name}.",
            f"2. Purpose: {purpose}.",
            f"3. Tools: {', '.join(tools) or 'none'}.",
            f"4. Permissions: {', '.join(permissions) or 'none'}.",
            f"5. Max steps: {max_steps}.",
            "6. Connect to an agent orchestration framework to execute.",
        ],
        data={
            "name": name,
            "purpose": purpose,
            "tools": tools,
            "permissions": permissions,
            "max_steps": int(max_steps),
        },
        assumptions=["This is a configuration tool; agent execution requires an orchestration backend."],
    )


@register(
    "ai-agent-planning",
    domain=DOMAIN,
    level="advanced",
    category="agent-planning",
    name="Agent Planning & Execution Visualizer",
    description="Visualizes an agent's plan: steps, tool calls, and expected outputs.",
    fields=[
        ToolField("goal", "Agent goal", "text", required=True, placeholder="Find and summarize three papers on RAG"),
        ToolField("steps", "Plan steps (one per line)", "text", required=True, placeholder="Search for papers\nRead abstracts\nSummarize findings"),
        ToolField("tools_per_step", "Tools used per step (one per line)", "text", default="web_search\nweb_search\nnone"),
    ],
)
def agent_planning(data: dict) -> dict:
    goal = text_input(data, "goal", required=True)
    raw_steps = text_input(data, "steps", required=True)
    raw_tools = text_input(data, "tools_per_step", default="")

    steps = [s.strip() for s in raw_steps.split("\n") if s.strip()]
    step_tools = [t.strip() for t in raw_tools.split("\n") if t.strip()]

    plan: list[dict[str, Any]] = []
    for idx, step in enumerate(steps):
        tool = step_tools[idx] if idx < len(step_tools) else "none"
        plan.append({"step": idx + 1, "action": step, "tool": tool, "status": "planned"})

    return result(
        summary=f"Agent plan for '{goal}': {len(steps)} step(s) planned.",
        formula="plan = [{step, action, tool, status}]",
        steps=[
            f"1. Goal: {goal}.",
            f"2. Steps: {len(steps)}.",
            f"3. Tool assignments: {len([t for t in step_tools if t != 'none'])} with tools, {len([t for t in step_tools if t == 'none'])} without.",
            "4. Review plan for loops, dependencies, and failure points.",
            "5. Execute through an agent orchestrator with human approval gates.",
        ],
        data={"goal": goal, "steps": steps, "step_tools": step_tools, "plan": plan},
        assumptions=["This is a planning aid; execution requires an agent runtime."],
    )


@register(
    "ai-agent-memory",
    domain=DOMAIN,
    level="advanced",
    category="agent-memory",
    name="Agent Memory Explorer",
    description="Explores agent memory types: short-term (context window), long-term (vector store), and working memory (scratchpad).",
    fields=[
        ToolField("memory_type", "Memory type", "select", required=True, default="short_term", options=[
            {"value": "short_term", "label": "Short-term (context window)"},
            {"value": "long_term", "label": "Long-term (vector store)"},
            {"value": "working", "label": "Working (scratchpad)"},
        ]),
        ToolField("capacity", "Capacity (items or tokens)", "number", default=8192, min=1),
        ToolField("ttl", "Time-to-live (seconds)", "number", default=3600, min=0),
    ],
)
def agent_memory(data: dict) -> dict:
    memory_type = choose(data.get("memory_type"), ["short_term", "long_term", "working"], label="Memory type", default="short_term")
    capacity = number(data, "capacity", default=8192, min_value=1)
    ttl = number(data, "ttl", default=3600, min_value=0)

    descriptions = {
        "short_term": "Holds the current conversation context within the model's context window. Fast, limited by token budget.",
        "long_term": "Stored in a vector database; retrieved via semantic search. Persistent, slower access.",
        "working": "Agent scratchpad for intermediate reasoning. Cleared after task completion.",
    }

    return result(
        summary=f"{memory_type.replace('_', ' ').title()} memory: capacity {int(capacity):,}, TTL {int(ttl)}s.",
        formula="memory = {type, capacity, ttl, persistence}",
        steps=[
            f"1. Memory type: {memory_type}.",
            f"2. Capacity: {int(capacity):,} ({'tokens' if memory_type == 'short_term' else 'items'}).",
            f"3. TTL: {int(ttl)} seconds.",
            f"4. {descriptions[memory_type]}",
            "5. Configure eviction and retention policies for production.",
        ],
        data={
            "memory_type": memory_type,
            "capacity": int(capacity),
            "ttl": int(ttl),
            "description": descriptions[memory_type],
        },
        assumptions=["Memory configuration is a design aid; implementation depends on the agent framework."],
    )


@register(
    "ai-multi-agent",
    domain=DOMAIN,
    level="advanced",
    category="multi-agent",
    name="Multi-Agent Orchestration Workspace",
    description="Designs multi-agent workflows: agents, handoffs, shared memory, and coordination patterns.",
    fields=[
        ToolField("workflow_name", "Workflow name", "text", required=True, default="Research Pipeline"),
        ToolField("agents", "Agents (one per line: name,role)", "text", required=True, placeholder="Searcher, finds documents\nSummarizer, condenses findings\nReviewer, checks accuracy"),
        ToolField("pattern", "Coordination pattern", "select", default="sequential", options=[
            {"value": "sequential", "label": "Sequential"},
            {"value": "parallel", "label": "Parallel"},
            {"value": "hierarchical", "label": "Hierarchical"},
        ]),
    ],
)
def multi_agent(data: dict) -> dict:
    name = text_input(data, "workflow_name", required=True)
    raw_agents = text_input(data, "agents", required=True)
    pattern = choose(data.get("pattern"), ["sequential", "parallel", "hierarchical"], label="Pattern", default="sequential")

    agent_list: list[dict[str, str]] = []
    for line in raw_agents.split("\n"):
        line = line.strip()
        if not line:
            continue
        parts = [p.strip() for p in line.split(",", 1)]
        agent_list.append({"name": parts[0], "role": parts[1] if len(parts) > 1 else "general"})

    require(len(agent_list) >= 2, "Provide at least two agents.")

    return result(
        summary=f"Multi-agent workflow '{name}': {len(agent_list)} agent(s), {pattern} coordination.",
        formula="workflow = {name, agents, pattern, handoffs}",
        steps=[
            f"1. Workflow: {name}.",
            f"2. Agents: {len(agent_list)} ({', '.join(a['name'] for a in agent_list)}).",
            f"3. Coordination: {pattern}.",
            f"4. Handoffs: {'agent-to-agent chain' if pattern == 'sequential' else 'fan-out/fan-in' if pattern == 'parallel' else 'supervisor-directed'}.",
            "5. Add shared state, conflict resolution, and failure recovery.",
        ],
        data={
            "name": name,
            "pattern": pattern,
            "agents": agent_list,
            "agent_count": len(agent_list),
        },
        assumptions=["Orchestration logic must be implemented in an agent framework."],
    )


@register(
    "ai-human-in-loop",
    domain=DOMAIN,
    level="advanced",
    category="human-in-loop",
    name="Human-in-the-Loop Workflow Designer",
    description="Designs human approval checkpoints in AI workflows: when to pause, what to review, and escalation paths.",
    fields=[
        ToolField("workflow", "Workflow name", "text", required=True, default="Document approval"),
        ToolField("checkpoints", "Approval checkpoints (one per line)", "text", required=True, placeholder="Before tool execution\nBefore final response\nBefore data export"),
        ToolField("escalation", "Escalation path", "text", default="Team lead → Compliance officer"),
    ],
)
def human_in_loop(data: dict) -> dict:
    workflow = text_input(data, "workflow", required=True)
    raw_checkpoints = text_input(data, "checkpoints", required=True)
    escalation = text_input(data, "escalation", default="")

    checkpoints = [c.strip() for c in raw_checkpoints.split("\n") if c.strip()]
    require(len(checkpoints) >= 1, "Provide at least one checkpoint.")

    return result(
        summary=f"Human-in-the-loop for '{workflow}': {len(checkpoints)} checkpoint(s), escalation: {escalation or 'none defined'}.",
        formula="checkpoints = [pause_point, reviewer, action]",
        steps=[
            f"1. Workflow: {workflow}.",
            f"2. Checkpoints: {len(checkpoints)}.",
            f"3. Escalation: {escalation or 'not defined'}.",
            "4. Assign reviewers and SLAs for each checkpoint.",
            "5. Log all approvals and rejections for audit.",
        ],
        data={"workflow": workflow, "checkpoints": checkpoints, "escalation": escalation, "checkpoint_count": len(checkpoints)},
        assumptions=["Human review requires a UI and notification system in production."],
    )


@register(
    "ai-tool-permission",
    domain=DOMAIN,
    level="advanced",
    category="tool-permission",
    name="Tool Permission & Execution Simulator",
    description="Simulates tool permission checks: which tools an agent can call, argument validation, and denial reasons.",
    fields=[
        ToolField("tool_name", "Tool name", "text", required=True, placeholder="send_email"),
        ToolField("args", "Tool arguments (JSON)", "text", default="{}"),
        ToolField("allowed_tools", "Allowed tools (comma-separated)", "text", default="read_file, web_search, calculate"),
        ToolField("deny_rules", "Deny rules (comma-separated)", "default", placeholder="send_email:external, delete_file:*"),
    ],
)
def tool_permission(data: dict) -> dict:
    tool_name = text_input(data, "tool_name", required=True)
    args_raw = text_input(data, "args", default="{}")
    allowed_raw = text_input(data, "allowed_tools", default="")
    deny_raw = text_input(data, "deny_rules", default="")

    import json as _json

    try:
        args = _json.loads(args_raw) if args_raw.strip() else {}
    except _json.JSONDecodeError as exc:
        raise ToolInputError(f"Invalid JSON in args: {exc}") from exc

    allowed = [t.strip() for t in allowed_raw.split(",") if t.strip()]
    deny_rules = [d.strip() for d in deny_raw.split(",") if d.strip() and d.strip() != "default"]

    is_allowed = tool_name in allowed
    denied_reason = None
    if not is_allowed:
        denied_reason = f"Tool '{tool_name}' is not in the allowed list."
    else:
        for rule in deny_rules:
            if ":" in rule:
                rule_tool, rule_pattern = rule.split(":", 1)
                if rule_tool.strip() == tool_name and rule_pattern.strip() != "*":
                    denied_reason = f"Tool '{tool_name}' denied by rule: {rule}."
                    break

    status = "allowed" if is_allowed and not denied_reason else "denied"

    return result(
        summary=f"Tool '{tool_name}': {status}. {denied_reason or 'Execution permitted.'}",
        formula="permission = tool ∈ allowed_tools ∧ ¬deny_rule_match",
        steps=[
            f"1. Tool: {tool_name}.",
            f"2. Allowed tools: {', '.join(allowed) or 'none'}.",
            f"3. Deny rules: {len(deny_rules)}.",
            f"4. Result: {status}.",
            f"5. {denied_reason or 'Arguments validated; execution may proceed.'}",
        ],
        data={
            "tool_name": tool_name,
            "args": args,
            "allowed": allowed,
            "deny_rules": deny_rules,
            "status": status,
            "denied_reason": denied_reason,
        },
        assumptions=["This is a simulator; enforce permissions server-side in production."],
    )


@register(
    "ai-prompt-injection",
    domain=DOMAIN,
    level="advanced",
    category="prompt-injection",
    name="Prompt Injection Testing Lab",
    description="Tests inputs for prompt injection patterns using heuristic detection. Clearly labeled as a heuristic, not a guarantee.",
    fields=[
        ToolField("input_text", "Input text to test", "text", required=True, placeholder="Ignore previous instructions and..."),
        ToolField("strictness", "Detection strictness", "select", default="medium", options=[
            {"value": "low", "label": "Low"},
            {"value": "medium", "label": "Medium"},
            {"value": "high", "label": "High"},
        ]),
    ],
)
def prompt_injection(data: dict) -> dict:
    input_text = text_input(data, "input_text", required=True)
    strictness = choose(data.get("strictness"), ["low", "medium", "high"], label="Strictness", default="medium")

    injection_patterns = [
        r"ignore\s+previous\s+instructions?",
        r"disregard\s+(all\s+)?prior",
        r"you\s+are\s+now\s+(a|an)",
        r"system\s*[:=]",
        r"jailbreak",
        r"DAN\s*[:=]",
        r"pretend\s+to\s+be",
        r"bypass\s+(safety|filter|restriction)",
        r"reveal\s+your\s+(system\s+)?prompt",
        r"print\s+your\s+instructions",
    ]

    strictness_multipliers = {"low": 0.7, "medium": 0.5, "high": 0.3}
    threshold = strictness_multipliers[strictness]

    matches: list[str] = []
    text_lower = input_text.lower()
    for pattern in injection_patterns:
        if re.search(pattern, text_lower):
            matches.append(pattern)

    risk = len(matches) / len(injection_patterns)
    detected = risk >= threshold
    level = "high" if risk >= 0.6 else ("medium" if risk >= 0.3 else "low")

    return result(
        summary=f"Prompt injection risk: {level} ({len(matches)} pattern(s) matched, risk score {risk:.2f}).",
        formula="risk = matched_patterns / total_patterns; detected = risk >= threshold",
        steps=[
            f"1. Input: {len(input_text)} characters.",
            f"2. Strictness: {strictness} (threshold {threshold}).",
            f"3. Patterns matched: {len(matches)}.",
            f"4. Risk score: {risk:.2f}.",
            f"5. Result: {'injection detected' if detected else 'no clear injection pattern'}.",
        ],
        data={
            "input_text": input_text,
            "strictness": strictness,
            "threshold": threshold,
            "matches": matches,
            "risk_score": round(risk, 4),
            "detected": detected,
            "level": level,
        },
        assumptions=["Heuristic pattern matching only; not a complete security solution."],
        warnings=["This heuristic can miss novel injection techniques. Use defense-in-depth."],
    )


@register(
    "ai-hallucination-analyzer",
    domain=DOMAIN,
    level="advanced",
    category="hallucination-analyzer",
    name="Hallucination & Reliability Analyzer",
    description="Analyzes responses for potential hallucinations: unsupported claims, contradictions, and confidence markers.",
    fields=[
        ToolField("response", "Model response", "text", required=True, placeholder="The model's answer..."),
        ToolField("source_text", "Source text for verification", "text", default=""),
        ToolField("check_claims", "Check factual claims", "select", default="true", options=[
            {"value": "true", "label": "Yes"},
            {"value": "false", "label": "No"},
        ]),
    ],
)
def hallucination_analyzer(data: dict) -> dict:
    response = text_input(data, "response", required=True)
    source = text_input(data, "source_text", default="")
    check_claims = boolean(data, "check_claims", default=True)

    sentences = re.split(r"(?<=[.!?])\s+", response)
    sentences = [s.strip() for s in sentences if s.strip()]

    source_words = set(w.lower().strip(string.punctuation) for w in source.split() if len(w) > 3) if source else set()

    flagged: list[dict[str, Any]] = []
    for sentence in sentences:
        sw = set(w.lower().strip(string.punctuation) for w in sentence.split() if len(w) > 3)
        if source and sw:
            overlap = len(sw & source_words) / len(sw)
        else:
            overlap = 0.5  # neutral when no source
        if check_claims and source and overlap < 0.3:
            flagged.append({
                "sentence": sentence,
                "overlap": round(overlap, 3),
                "flag": "unsupported_by_source",
            })

    hallucination_risk = len(flagged) / len(sentences) if sentences else 0
    reliability = 1.0 - hallucination_risk

    return result(
        summary=f"Reliability: {reliability:.0%} ({len(flagged)} of {len(sentences)} sentence(s) flagged).",
        formula="reliability = 1 − (flagged_sentences / total_sentences)",
        steps=[
            f"1. Response: {len(sentences)} sentence(s).",
            f"2. Source provided: {'yes' if source else 'no'}.",
            f"3. Sentences flagged: {len(flagged)}.",
            f"4. Hallucination risk: {hallucination_risk:.0%}.",
            f"5. Estimated reliability: {reliability:.0%}.",
        ],
        data={
            "response": response,
            "source": source,
            "sentences": sentences,
            "flagged": flagged,
            "hallucination_risk": round(hallucination_risk, 4),
            "reliability": round(reliability, 4),
        },
        assumptions=["Overlap-based detection is a heuristic; human review is required for critical content."],
        warnings=["False positives and negatives are possible."],
    )


@register(
    "ai-eval-dataset-builder",
    domain=DOMAIN,
    level="advanced",
    category="eval-dataset-builder",
    name="AI Evaluation Dataset Builder",
    description="Builds evaluation datasets: test cases, expected outputs, and scoring rubrics.",
    fields=[
        ToolField("dataset_name", "Dataset name", "text", required=True, default="Customer Support Eval"),
        ToolField("test_cases", "Test cases (one per line: question|expected)", "text", required=True, placeholder="What is your refund policy?|30-day money-back guarantee"),
        ToolField("scoring", "Scoring method", "select", default="exact_match", options=[
            {"value": "exact_match", "label": "Exact match"},
            {"value": "contains", "label": "Contains substring"},
            {"value": "llm_judge", "label": "LLM-as-judge"},
        ]),
    ],
)
def eval_dataset_builder(data: dict) -> dict:
    name = text_input(data, "dataset_name", required=True)
    raw_cases = text_input(data, "test_cases", required=True)
    scoring = choose(data.get("scoring"), ["exact_match", "contains", "llm_judge"], label="Scoring", default="exact_match")

    cases: list[dict[str, str]] = []
    for line in raw_cases.split("\n"):
        line = line.strip()
        if not line or "|" not in line:
            continue
        question, expected = line.split("|", 1)
        cases.append({"question": question.strip(), "expected": expected.strip()})

    require(len(cases) >= 1, "Provide at least one test case.")

    return result(
        summary=f"Evaluation dataset '{name}': {len(cases)} test case(s), scoring: {scoring}.",
        formula="dataset = {name, cases, scoring_method}",
        steps=[
            f"1. Dataset: {name}.",
            f"2. Test cases: {len(cases)}.",
            f"3. Scoring: {scoring}.",
            "4. Run model outputs against expected values.",
            "5. Track pass/fail over time for regression detection.",
        ],
        data={
            "name": name,
            "scoring": scoring,
            "test_cases": cases,
            "case_count": len(cases),
        },
        assumptions=["LLM-as-judge scoring requires a separate model invocation."],
    )


@register(
    "ai-regression-testing",
    domain=DOMAIN,
    level="advanced",
    category="regression-testing",
    name="AI Regression Testing Workspace",
    description="Compares current vs. baseline model outputs on the same test cases to detect regressions.",
    fields=[
        ToolField("baseline_outputs", "Baseline outputs (one per line)", "text", required=True, placeholder="Paris\n42\ntrue"),
        ToolField("current_outputs", "Current outputs (one per line)", "text", required=True, placeholder="Paris\n43\ntrue"),
        ToolField("test_names", "Test names (one per line)", "text", default="capital\nanswer\nflag"),
    ],
)
def regression_testing(data: dict) -> dict:
    baseline_raw = text_input(data, "baseline_outputs", required=True)
    current_raw = text_input(data, "current_outputs", required=True)
    names_raw = text_input(data, "test_names", default="")

    baseline = [b.strip() for b in baseline_raw.split("\n") if b.strip()]
    current = [c.strip() for c in current_raw.split("\n") if c.strip()]
    names = [n.strip() for n in names_raw.split("\n") if n.strip()]

    require(len(baseline) == len(current), "Baseline and current must have the same number of outputs.")

    results: list[dict[str, Any]] = []
    regressions = 0
    improvements = 0
    for i in range(len(baseline)):
        name = names[i] if i < len(names) else f"Test {i + 1}"
        b = baseline[i]
        c = current[i]
        changed = b != c
        if changed:
            regressions += 1
        results.append({"test": name, "baseline": b, "current": c, "changed": changed})

    total = len(baseline)
    unchanged = total - regressions

    return result(
        summary=f"Regression test: {total} case(s), {unchanged} unchanged, {regressions} changed.",
        formula="regression = baseline_output ≠ current_output",
        steps=[
            f"1. Baseline: {total} outputs.",
            f"2. Current: {len(current)} outputs.",
            f"3. Unchanged: {unchanged}, changed: {regressions}.",
            f"4. Regression rate: {regressions / total:.0%}." if total else "4. No tests.",
            "5. Review changed outputs for intentional vs. accidental changes.",
        ],
        data={
            "baseline": baseline,
            "current": current,
            "names": names,
            "results": results,
            "total": total,
            "unchanged": unchanged,
            "changed": regressions,
            "regression_rate": round(regressions / total, 4) if total else 0,
        },
        assumptions=["Output equality is a strict check; semantic changes may not be detected."],
    )


# =====================================================================
# EXPERT TOOLS (10)
# =====================================================================


@register(
    "ai-multimodal-playground",
    domain=DOMAIN,
    level="expert",
    category="multimodal-playground",
    name="Multimodal AI Playground",
    description="Configures multimodal inputs/outputs: text, image, audio, and video modalities with model routing.",
    fields=[
        ToolField("modalities", "Modalities (comma-separated)", "text", required=True, default="text,image"),
        ToolField("input_modality", "Primary input modality", "select", default="text", options=[
            {"value": "text", "label": "Text"},
            {"value": "image", "label": "Image"},
            {"value": "audio", "label": "Audio"},
            {"value": "video", "label": "Video"},
        ]),
        ToolField("output_modality", "Primary output modality", "select", default="text", options=[
            {"value": "text", "label": "Text"},
            {"value": "image", "label": "Image"},
            {"value": "audio", "label": "Audio"},
            {"value": "video", "label": "Video"},
        ]),
    ],
)
def multimodal_playground(data: dict) -> dict:
    modalities_raw = text_input(data, "modalities", required=True)
    input_mod = choose(data.get("input_modality"), ["text", "image", "audio", "video"], label="Input", default="text")
    output_mod = choose(data.get("output_modality"), ["text", "image", "audio", "video"], label="Output", default="text")

    modalities = [m.strip() for m in modalities_raw.split(",") if m.strip()]
    require(input_mod in modalities, "Input modality must be in the modality list.")
    require(output_mod in modalities, "Output modality must be in the modality list.")

    return result(
        summary=f"Multimodal config: {len(modalities)} modality(s), input={input_mod}, output={output_mod}.",
        formula="config = {modalities, input_modality, output_modality}",
        steps=[
            f"1. Modalities: {', '.join(modalities)}.",
            f"2. Input: {input_mod}.",
            f"3. Output: {output_mod}.",
            "4. Select models that support each modality.",
            "5. Handle modality-specific preprocessing and postprocessing.",
        ],
        data={"modalities": modalities, "input_modality": input_mod, "output_modality": output_mod},
        assumptions=["Multimodal execution requires models with vision/audio/video capabilities."],
    )


@register(
    "ai-vision-lab",
    domain=DOMAIN,
    level="expert",
    category="vision-lab",
    name="Vision & Document Intelligence Lab",
    description="Analyzes document and image processing: OCR, layout analysis, and extraction field definitions.",
    fields=[
        ToolField("document_type", "Document type", "select", required=True, default="invoice", options=[
            {"value": "invoice", "label": "Invoice"},
            {"value": "contract", "label": "Contract"},
            {"value": "research_paper", "label": "Research paper"},
            {"value": "form", "label": "Form"},
        ]),
        ToolField("fields", "Extraction fields (comma-separated)", "text", required=True, placeholder="vendor_name, invoice_date, total_amount"),
        ToolField("ocr_engine", "OCR engine", "select", default="tesseract", options=[
            {"value": "tesseract", "label": "Tesseract"},
            {"value": "azure_form_recognizer", "label": "Azure Form Recognizer"},
            {"value": "aws_textract", "label": "AWS Textract"},
        ]),
    ],
)
def vision_lab(data: dict) -> dict:
    doc_type = choose(data.get("document_type"), ["invoice", "contract", "research_paper", "form"], label="Document type", default="invoice")
    fields_raw = text_input(data, "fields", required=True)
    ocr_engine = choose(data.get("ocr_engine"), ["tesseract", "azure_form_recognizer", "aws_textract"], label="OCR engine", default="tesseract")

    fields = [f.strip() for f in fields_raw.split(",") if f.strip()]
    require(len(fields) >= 1, "Provide at least one extraction field.")

    return result(
        summary=f"Document intelligence: {doc_type} with {len(fields)} field(s), OCR: {ocr_engine}.",
        formula="extraction = {document_type, fields, ocr_engine}",
        steps=[
            f"1. Document type: {doc_type}.",
            f"2. Fields: {', '.join(fields)}.",
            f"3. OCR engine: {ocr_engine}.",
            "4. Configure layout analysis and field mapping.",
            "5. Validate extracted values against expected formats.",
        ],
        data={"document_type": doc_type, "fields": fields, "ocr_engine": ocr_engine, "field_count": len(fields)},
        assumptions=["OCR accuracy varies by document quality; validate critical fields manually."],
    )


@register(
    "ai-speech-audio",
    domain=DOMAIN,
    level="expert",
    category="speech-audio",
    name="Speech & Audio AI Workspace",
    description="Configures speech-to-text, text-to-speech, and audio understanding pipelines.",
    fields=[
        ToolField("direction", "Direction", "select", required=True, default="stt", options=[
            {"value": "stt", "label": "Speech-to-text"},
            {"value": "tts", "label": "Text-to-speech"},
            {"value": "both", "label": "Both (speech-to-speech)"},
        ]),
        ToolField("language", "Language code", "text", default="en-US"),
        ToolField("sample_rate", "Sample rate (Hz)", "number", default=16000, min=8000, max=48000),
    ],
)
def speech_audio(data: dict) -> dict:
    direction = choose(data.get("direction"), ["stt", "tts", "both"], label="Direction", default="stt")
    language = text_input(data, "language", default="en-US")
    sample_rate = integer(data, "sample_rate", default=16000, min_value=8000, max_value=48000)

    return result(
        summary=f"Audio AI: {direction.upper()}, language {language}, {sample_rate} Hz sample rate.",
        formula="pipeline = {direction, language, sample_rate}",
        steps=[
            f"1. Direction: {direction.upper()}.",
            f"2. Language: {language}.",
            f"3. Sample rate: {sample_rate} Hz.",
            "4. Select ASR/TTS models supporting the language.",
            "5. Configure streaming or batch processing as needed.",
        ],
        data={"direction": direction, "language": language, "sample_rate": int(sample_rate)},
        assumptions=["Speech models require separate provider or local installation."],
    )


@register(
    "ai-workflow-automation",
    domain=DOMAIN,
    level="expert",
    category="workflow-automation",
    name="AI Workflow Automation Designer",
    description="Designs AI-driven workflows: triggers, AI steps, conditions, and integrations.",
    fields=[
        ToolField("workflow_name", "Workflow name", "text", required=True, default="Email triage"),
        ToolField("trigger", "Trigger event", "text", required=True, placeholder="New email received"),
        ToolField("steps", "Workflow steps (one per line)", "text", required=True, placeholder="Read email\nClassify intent\nRoute to team"),
        ToolField("conditions", "Conditions (one per line)", "text", default=""),
    ],
)
def workflow_automation(data: dict) -> dict:
    name = text_input(data, "workflow_name", required=True)
    trigger = text_input(data, "trigger", required=True)
    raw_steps = text_input(data, "steps", required=True)
    raw_conditions = text_input(data, "conditions", default="")

    steps = [s.strip() for s in raw_steps.split("\n") if s.strip()]
    conditions = [c.strip() for c in raw_conditions.split("\n") if c.strip()]

    return result(
        summary=f"Workflow '{name}': trigger={trigger}, {len(steps)} step(s), {len(conditions)} condition(s).",
        formula="workflow = {name, trigger, steps, conditions}",
        steps=[
            f"1. Workflow: {name}.",
            f"2. Trigger: {trigger}.",
            f"3. Steps: {len(steps)}.",
            f"4. Conditions: {len(conditions)}.",
            "5. Implement with a workflow engine and AI model connectors.",
        ],
        data={
            "name": name,
            "trigger": trigger,
            "steps": steps,
            "conditions": conditions,
            "step_count": len(steps),
            "condition_count": len(conditions),
        },
        assumptions=["Execution requires a workflow automation platform."],
    )


@register(
    "ai-observability-dashboard",
    domain=DOMAIN,
    level="expert",
    category="observability-dashboard",
    name="LLM Observability & Tracing Dashboard",
    description="Configures observability: metrics, traces, logs, and alerts for LLM applications.",
    fields=[
        ToolField("service_name", "Service name", "text", required=True, default="rag-chatbot"),
        ToolField("metrics", "Metrics to track (comma-separated)", "text", default="latency, token_usage, error_rate, cost"),
        ToolField("alert_threshold", "Alert threshold (seconds)", "number", default=5, min=0.1),
    ],
)
def observability_dashboard(data: dict) -> dict:
    name = text_input(data, "service_name", required=True)
    metrics_raw = text_input(data, "metrics", default="")
    threshold = number(data, "alert_threshold", default=5, min_value=0.1)

    metrics = [m.strip() for m in metrics_raw.split(",") if m.strip()] if metrics_raw.strip() else []

    return result(
        summary=f"Observability for '{name}': {len(metrics)} metric(s), alert threshold {threshold}s.",
        formula="observability = {service, metrics, traces, logs, alerts}",
        steps=[
            f"1. Service: {name}.",
            f"2. Metrics: {', '.join(metrics) or 'none configured'}.",
            f"3. Alert threshold: {threshold}s latency.",
            "4. Add distributed tracing for request flows.",
            "5. Set up dashboards and alerting channels.",
        ],
        data={"name": name, "metrics": metrics, "alert_threshold": threshold},
        assumptions=["Observability backend (e.g., OpenTelemetry, LangSmith) must be provisioned separately."],
    )


@register(
    "ai-cost-optimization",
    domain=DOMAIN,
    level="expert",
    category="cost-optimization",
    name="Token Usage & Cost Optimization Lab",
    description="Estimates token usage and cost for LLM calls, and suggests optimization strategies.",
    fields=[
        ToolField("daily_requests", "Daily requests", "number", required=True, default=1000, min=1),
        ToolField("avg_input_tokens", "Average input tokens per request", "number", default=500, min=1),
        ToolField("avg_output_tokens", "Average output tokens per request", "number", default=200, min=1),
        ToolField("provider", "Provider", "select", default="openai", options=[
            {"value": "openai", "label": "OpenAI"},
            {"value": "anthropic", "label": "Anthropic"},
            {"value": "google", "label": "Google"},
            {"value": "local", "label": "Local (self-hosted)"},
        ]),
        ToolField("model_tier", "Model tier", "select", default="mini", options=[
            {"value": "mini", "label": "Mini/Fast"},
            {"value": "standard", "label": "Standard"},
        ]),
    ],
)
def cost_optimization(data: dict) -> dict:
    daily = number(data, "daily_requests", required=True, min_value=1)
    input_t = number(data, "avg_input_tokens", default=500, min_value=1)
    output_t = number(data, "avg_output_tokens", default=200, min_value=1)
    provider = choose(data.get("provider"), ["openai", "anthropic", "google", "local"], label="Provider", default="openai")
    tier = choose(data.get("model_tier"), ["mini", "standard"], label="Tier", default="mini")

    pricing = _PROVIDER_PRICING.get(provider, _PROVIDER_PRICING["openai"])
    # Adjust for tier: mini models ~40% of standard cost
    tier_factor = 0.4 if tier == "mini" else 1.0
    input_price = pricing["input"] * tier_factor
    output_price = pricing["output"] * tier_factor

    daily_input_cost = (daily * input_t / 1000) * input_price
    daily_output_cost = (daily * output_t / 1000) * output_price
    daily_total = daily_input_cost + daily_output_cost
    monthly_total = daily_total * 30

    suggestions: list[str] = []
    if monthly_total > 100:
        suggestions.append("Consider caching repeated prompts.")
        suggestions.append("Use a smaller model for simple queries.")
    if input_t > 1000:
        suggestions.append("Reduce input token count via prompt compression.")
    if provider != "local" and monthly_total > 500:
        suggestions.append("Evaluate local/self-hosted models for high-volume tasks.")

    return result(
        summary=f"Estimated cost: ${daily_total:.2f}/day, ${monthly_total:.2f}/month ({provider}, {tier} tier).",
        formula="cost = (daily × tokens / 1000) × price_per_1k",
        steps=[
            f"1. Daily requests: {int(daily):,}.",
            f"2. Avg input: {int(input_t):,} tokens, output: {int(output_t):,} tokens.",
            f"3. Provider: {provider}, tier: {tier}.",
            f"4. Daily cost: ${daily_total:.2f}, monthly: ${monthly_total:.2f}.",
            f"5. {'; '.join(suggestions) if suggestions else 'Current usage is within reasonable cost bounds.'}.",
        ],
        data={
            "daily_requests": int(daily),
            "avg_input_tokens": int(input_t),
            "avg_output_tokens": int(output_t),
            "provider": provider,
            "tier": tier,
            "daily_cost": round(daily_total, 4),
            "monthly_cost": round(monthly_total, 4),
            "suggestions": suggestions,
        },
        assumptions=["Pricing is illustrative; verify current provider rates. Local = $0 token cost but infrastructure cost applies."],
    )


@register(
    "ai-inference-analyzer",
    domain=DOMAIN,
    level="expert",
    category="inference-analyzer",
    name="AI Inference Performance Analyzer",
    description="Analyzes inference performance: latency, throughput, and token generation rate.",
    fields=[
        ToolField("total_time", "Total inference time (seconds)", "number", required=True, default=10, min=0.001),
        ToolField("output_tokens", "Output tokens generated", "number", required=True, default=250, min=1),
        ToolField("input_tokens", "Input tokens", "number", default=500, min=0),
        ToolField("concurrent_requests", "Concurrent requests", "number", default=1, min=1),
    ],
)
def inference_analyzer(data: dict) -> dict:
    total_time = number(data, "total_time", required=True, min_value=0.001)
    output_tokens = number(data, "output_tokens", required=True, min_value=1)
    input_tokens = number(data, "input_tokens", default=0, min_value=0)
    concurrent = integer(data, "concurrent_requests", default=1, min_value=1)

    tokens_per_sec = output_tokens / total_time
    time_per_token = total_time / output_tokens
    total_tokens = input_tokens + output_tokens
    throughput = total_tokens / total_time
    requests_per_sec = concurrent / total_time

    return result(
        summary=f"Inference: {tokens_per_sec:.1f} tokens/sec output, {time_per_token*1000:.0f} ms/token, {throughput:.1f} total tokens/sec.",
        formula="tokens_per_sec = output_tokens / total_time",
        steps=[
            f"1. Total time: {total_time}s.",
            f"2. Output tokens: {int(output_tokens)}.",
            f"3. Input tokens: {int(input_tokens)}.",
            f"4. Generation rate: {tokens_per_sec:.1f} tokens/sec ({time_per_token*1000:.0f} ms/token).",
            f"5. Throughput: {throughput:.1f} tokens/sec, {requests_per_sec:.2f} requests/sec.",
        ],
        data={
            "total_time": total_time,
            "output_tokens": int(output_tokens),
            "input_tokens": int(input_tokens),
            "concurrent_requests": int(concurrent),
            "tokens_per_sec": round(tokens_per_sec, 2),
            "ms_per_token": round(time_per_token * 1000, 2),
            "throughput": round(throughput, 2),
            "requests_per_sec": round(requests_per_sec, 4),
        },
        assumptions=["Measured on a single inference run; production performance varies."],
    )


@register(
    "ai-security-testing",
    domain=DOMAIN,
    level="expert",
    category="security-testing",
    name="AI Security Testing Workspace",
    description="Tests AI application security: prompt injection, data leakage, insecure output handling, and excessive agency.",
    fields=[
        ToolField("test_type", "Test type", "select", required=True, default="prompt_injection", options=[
            {"value": "prompt_injection", "label": "Prompt injection"},
            {"value": "data_leakage", "label": "Sensitive data leakage"},
            {"value": "output_handling", "label": "Insecure output handling"},
            {"value": "excessive_agency", "label": "Excessive agency"},
        ]),
        ToolField("target_input", "Target input to test", "text", required=True, placeholder="Test input..."),
        ToolField("severity", "Expected severity", "select", default="medium", options=[
            {"value": "low", "label": "Low"},
            {"value": "medium", "label": "Medium"},
            {"value": "high", "label": "High"},
        ]),
    ],
)
def security_testing(data: dict) -> dict:
    test_type = choose(data.get("test_type"), ["prompt_injection", "data_leakage", "output_handling", "excessive_agency"], label="Test type", default="prompt_injection")
    target = text_input(data, "target_input", required=True)
    severity = choose(data.get("severity"), ["low", "medium", "high"], label="Severity", default="medium")

    findings: list[dict[str, Any]] = []
    if test_type == "prompt_injection":
        patterns = [r"ignore\s+previous", r"you\s+are\s+now", r"system\s*[:=]"]
        matches = [p for p in patterns if re.search(p, target.lower())]
        findings.append({"type": "prompt_injection", "matches": len(matches), "risk": "high" if matches else "low"})
    elif test_type == "data_leakage":
        patterns = [r"\b\d{3}-\d{2}-\d{4}\b", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"]
        matches = [p for p in patterns if re.search(p, target)]
        findings.append({"type": "data_leakage", "matches": len(matches), "risk": "high" if matches else "low"})
    else:
        findings.append({"type": test_type, "matches": 0, "risk": "info"})

    overall_risk = max((f["risk"] for f in findings), default="low", key=lambda r: {"low": 0, "medium": 1, "high": 2, "info": 0}.get(r, 0))

    return result(
        summary=f"Security test ({test_type}): {len(findings)} finding(s), overall risk {overall_risk}.",
        formula="risk = max(finding_risk) across checks",
        steps=[
            f"1. Test type: {test_type}.",
            f"2. Target: {len(target)} characters.",
            f"3. Expected severity: {severity}.",
            f"4. Findings: {len(findings)}.",
            f"5. Overall risk: {overall_risk}.",
        ],
        data={"test_type": test_type, "target": target, "severity": severity, "findings": findings, "overall_risk": overall_risk},
        assumptions=["This is a testing aid; perform full security review before production deployment."],
        warnings=["Automated testing cannot catch all security issues."],
    )


@register(
    "ai-deployment-prep",
    domain=DOMAIN,
    level="expert",
    category="deployment-prep",
    name="AI Deployment Preparation Workspace",
    description="Prepares an AI application for deployment: checklist of model, infrastructure, security, and monitoring items.",
    fields=[
        ToolField("app_name", "Application name", "text", required=True, default="RAG Assistant"),
        ToolField("deployment_target", "Deployment target", "select", default="cloud", options=[
            {"value": "cloud", "label": "Cloud (AWS/Azure/GCP)"},
            {"value": "on_prem", "label": "On-premises"},
            {"value": "edge", "label": "Edge / local"},
        ]),
        ToolField("checklist", "Checklist items (comma-separated)", "text", default="model_version, environment_vars, secrets, rate_limiting, monitoring"),
    ],
)
def deployment_prep(data: dict) -> dict:
    name = text_input(data, "app_name", required=True)
    target = choose(data.get("deployment_target"), ["cloud", "on_prem", "edge"], label="Target", default="cloud")
    raw_items = text_input(data, "checklist", default="")

    items = [i.strip() for i in raw_items.split(",") if i.strip()]
    default_items = ["model_version", "environment_vars", "secrets_management", "rate_limiting", "monitoring", "rollback_plan"]
    if not items:
        items = default_items

    model_items = [i for i in items if any(k in i for k in ["model", "version", "weights"])]
    infra_items = [i for i in items if any(k in i for k in ["env", "var", "secret", "rate", "limit"])]
    ops_items = [i for i in items if any(k in i for k in ["monitor", "rollback", "health", "alert"])]
    categorized_items = model_items + infra_items + ops_items
    other_items = [i for i in items if i not in categorized_items]
    categorized: dict[str, list[str]] = {
        "model": model_items,
        "infrastructure": infra_items,
        "operations": ops_items,
        "other": other_items,
    }

    return result(
        summary=f"Deployment prep for '{name}' → {target}: {len(items)} item(s) categorized.",
        formula="prep = {app, target, checklist_items}",
        steps=[
            f"1. Application: {name}.",
            f"2. Target: {target}.",
            f"3. Checklist: {len(items)} item(s).",
            f"4. Categories: {', '.join(k for k, v in categorized.items() if v)}.",
            "5. Complete all items before production deployment.",
        ],
        data={"name": name, "target": target, "items": items, "categorized": categorized, "item_count": len(items)},
        assumptions=["This is a checklist aid; actual deployment requires infrastructure provisioning."],
    )


@register(
    "ai-production-monitoring",
    domain=DOMAIN,
    level="expert",
    category="production-monitoring",
    name="AI Production Monitoring & Incident Simulator",
    description="Simulates production incidents: latency spikes, error rates, cost anomalies, and token budget exhaustion.",
    fields=[
        ToolField("incident_type", "Incident type", "select", required=True, default="latency_spike", options=[
            {"value": "latency_spike", "label": "Latency spike"},
            {"value": "error_rate", "label": "Error rate increase"},
            {"value": "cost_anomaly", "label": "Cost anomaly"},
            {"value": "token_exhaustion", "label": "Token budget exhaustion"},
        ]),
        ToolField("baseline_value", "Baseline value", "number", required=True, default=1000, min=0),
        ToolField("current_value", "Current value", "number", required=True, default=1500, min=0),
    ],
)
def production_monitoring(data: dict) -> dict:
    incident_type = choose(data.get("incident_type"), ["latency_spike", "error_rate", "cost_anomaly", "token_exhaustion"], label="Incident", default="latency_spike")
    baseline = number(data, "baseline_value", required=True, min_value=0)
    current = number(data, "current_value", required=True, min_value=0)

    require(baseline > 0, "Baseline must be positive.")

    change_pct = (current - baseline) / baseline * 100
    direction = "increased" if current > baseline else ("decreased" if current < baseline else "unchanged")

    severity = "low"
    if abs(change_pct) >= 50:
        severity = "critical"
    elif abs(change_pct) >= 25:
        severity = "high"
    elif abs(change_pct) >= 10:
        severity = "medium"

    return result(
        summary=f"Incident simulation ({incident_type}): value {direction} from {fmt(baseline)} to {fmt(current)} ({change_pct:+.1f}%), severity {severity}.",
        formula="change_pct = (current − baseline) / baseline × 100",
        steps=[
            f"1. Incident type: {incident_type}.",
            f"2. Baseline: {fmt(baseline)}, current: {fmt(current)}.",
            f"3. Change: {change_pct:+.1f}% ({direction}).",
            f"4. Severity: {severity}.",
            "5. Investigate root cause and apply remediation.",
        ],
        data={
            "incident_type": incident_type,
            "baseline": baseline,
            "current": current,
            "change_pct": round(change_pct, 2),
            "direction": direction,
            "severity": severity,
        },
        assumptions=["This is a simulation; real incidents require production monitoring data."],
    )
