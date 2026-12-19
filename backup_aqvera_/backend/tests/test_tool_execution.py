"""Execution coverage for every deterministic academic tool.

The parametrized test runs all 240 registered tools with their documented
default inputs (plus explicit code samples for the programming tools that
require them). Exact-value tests below pin representative results across all
six domains so a regression cannot hide behind a "success" status alone.
"""

from collections import Counter

import pytest

from app.tools.registry import execute_tool, list_tools

CODE_SAMPLE = '''def add(a, b):
    return a + b

def greet(name):
    return f"Hello, {name}!"
'''

FIXTURES = {
    "prog-code-explainer": {"code": CODE_SAMPLE},
    "prog-code-metrics": {"code": CODE_SAMPLE},
    "prog-complexity-estimator": {"code": CODE_SAMPLE},
    "prog-diff-viewer": {"old_text": "a = 1\n", "new_text": "a = 2\n"},
    "prog-import-analyzer": {"code": "import os\nfrom pathlib import Path\n"},
    "prog-test-generator": {"code": CODE_SAMPLE},
    "prog-refactor-suggestions": {"code": CODE_SAMPLE},
    "prog-signature-extractor": {"code": CODE_SAMPLE},
    "prog-static-analyzer": {"code": CODE_SAMPLE},
    "prog-style-lint": {"code": CODE_SAMPLE},
    "prog-syntax-check": {"code": CODE_SAMPLE},
    "prog-ast-explorer": {"code": CODE_SAMPLE},
    "prog-code-review": {"code": CODE_SAMPLE},
    "prog-tokenizer": {"code": CODE_SAMPLE},
    "prog-python-execute": {"code": "print(6 * 7)"},
    "prog-python-unit-test": {"code": "def test_ok():\n    assert 1 + 1 == 2\n"},
    # AI Systems tools with required fields lacking defaults
    "ai-problem-framing": {"problem_statement": "Reduce customer support resolution time using AI"},
    "ai-architecture-designer": {"app_type": "chatbot"},
    "ai-model-explorer": {"task": "text-generation"},
    "ai-llm-playground": {"prompt": "Explain quantum computing"},
    "ai-token-analyzer": {"user_prompt": "Hello world"},
    "ai-prompt-workspace": {"system_prompt": "You are helpful.", "user_prompt": "Say hi"},
    "ai-prompt-comparison": {"version_a": "Hello", "version_b": "Hello world"},
    "ai-structured-output": {"schema_name": "Result", "fields_json": '{"name": {"type": "string"}}'},
    "ai-function-calling": {"user_request": "Get weather", "tools_json": '[{"name": "get_weather", "parameters": {}}]'},
    "ai-api-integration": {"api_name": "Test API", "base_url": "https://api.example.com/v1"},
    "ai-document-ingestion": {"file_count": 10},
    "ai-chunking-explorer": {"sample_text": "This is a sample text for chunking analysis."},
    "ai-embeddings-explorer": {"texts": "king\nqueen\napple\nbanana"},
    "ai-vector-search": {"documents": "Paris is the capital of France\nApples are red", "query": "capital of France"},
    "ai-rag-pipeline": {"pipeline_name": "Test RAG"},
    "ai-retrieval-eval": {"retrieved": "doc1,doc2,doc3", "relevant": "doc2,doc4"},
    "ai-grounded-analyzer": {"response": "The answer is 42.", "context": "The answer is 42."},
    "ai-response-testing": {"test_name": "Greeting", "prompt": "Say hi"},
    "ai-model-comparison": {"output_a": "Hello world", "output_b": "Hello world"},
    "ai-architecture-visualizer": {"app_type": "rag"},
    "ai-agent-builder": {"agent_name": "Test Agent", "purpose": "Testing"},
    "ai-agent-planning": {"goal": "Test goal", "steps": "Step one\nStep two"},
    "ai-agent-memory": {"memory_type": "short_term"},
    "ai-multi-agent": {"workflow_name": "Test Workflow", "agents": "Agent A, role A\nAgent B, role B"},
    "ai-human-in-loop": {"workflow": "Test workflow", "checkpoints": "Checkpoint one"},
    "ai-tool-permission": {"tool_name": "read_file"},
    "ai-prompt-injection": {"input_text": "Hello, how are you?"},
    "ai-hallucination-analyzer": {"response": "The sky is blue.", "source_text": "The sky is blue."},
    "ai-eval-dataset-builder": {"dataset_name": "Test Eval", "test_cases": "Q1|A1"},
    "ai-regression-testing": {"baseline_outputs": "A\nB\nC", "current_outputs": "A\nB\nC"},
    "ai-multimodal-playground": {"modalities": "text,image"},
    "ai-vision-lab": {"document_type": "invoice", "fields": "vendor, total"},
    "ai-speech-audio": {"direction": "stt"},
    "ai-workflow-automation": {"workflow_name": "Test WF", "trigger": "Event", "steps": "Step one\nStep two"},
    "ai-observability-dashboard": {"service_name": "test-service"},
    "ai-cost-optimization": {"daily_requests": 1000},
    "ai-inference-analyzer": {"total_time": 10, "output_tokens": 250},
    "ai-security-testing": {"test_type": "prompt_injection", "target_input": "Hello"},
    "ai-deployment-prep": {"app_name": "Test App"},
    "ai-production-monitoring": {"incident_type": "latency_spike", "baseline_value": 1000, "current_value": 1100},
}

TOOLS = list_tools()


def _inputs(tool):
    values = {
        field.name: field.default
        for field in tool.fields
        if field.default is not None
    }
    values.update(FIXTURES.get(tool.id, {}))
    return values


@pytest.mark.parametrize("tool", TOOLS, ids=[tool.id for tool in TOOLS])
def test_every_tool_executes_with_documented_inputs(tool):
    result = execute_tool(tool.id, _inputs(tool))

    if tool.requires_sandbox and not result["available"]:
        assert result["status"] == "unavailable"
        assert result["unavailable_reason"]
        return

    assert result["status"] == "success", result.get("error_message")
    if tool.requires_sandbox:
        return

    output = result["output"]
    assert output["summary"].strip()
    assert (
        output.get("formula")
        or output.get("steps")
        or output.get("data")
        or output.get("table")
    )
    assert isinstance(output.get("assumptions"), list)


def test_catalog_shape_is_exact():
    assert len(TOOLS) == 360
    assert len({tool.id for tool in TOOLS}) == 360

    expected_prefix = {
        "programming": "prog-",
        "statistics": "stat-",
        "mathematics": "math-",
        "physics": "phys-",
        "chemistry": "chem-",
        "biology": "bio-",
        "engineering": "eng-",
        "economics": "econ-",
        "earth_sciences": "earth-",
        "linguistics": "ling-",
    }
    # Original six domains: 20 core / 10 advanced / 10 expert (40 each, 240 total)
    original_levels = {"core": 20, "advanced": 10, "expert": 10}
    # New four domains: 10 core / 6 advanced / 4 expert (20 each, 80 total)
    new_levels = {"core": 10, "advanced": 6, "expert": 4}
    counts = Counter((tool.domain, tool.level) for tool in TOOLS)
    for domain, prefix in expected_prefix.items():
        levels = original_levels if domain in ("programming", "statistics", "mathematics", "physics", "chemistry", "biology") else new_levels
        for level_name, expected_count in levels.items():
            assert counts[(domain, level_name)] == expected_count, f"{domain}/{level_name}: got {counts[(domain, level_name)]}, expected {expected_count}"
        for tool in (item for item in TOOLS if item.domain == domain):
            assert tool.id.startswith(prefix)
            assert tool.category
            assert tool.description.strip()
            assert len({field.name for field in tool.fields}) == len(tool.fields)


def _data(tool_id, inputs):
    result = execute_tool(tool_id, inputs)
    assert result["status"] == "success", result.get("error_message")
    return result["output"]["data"]


def test_mathematics_exact_values():
    quadratic = _data("math-quadratic-analyzer", {"a": 1, "b": -5, "c": 6})
    assert sorted(quadratic["roots"]) == [2.0, 3.0]
    assert quadratic["discriminant"] == 1.0

    arithmetic = _data("math-gcd-lcm", {"numbers": "24, 36, 60"})
    assert arithmetic["gcd"] == 12
    assert arithmetic["lcm"] == 360

    matrix = _data(
        "math-matrix-operations",
        {"operation": "multiply", "matrix_a": "1, 2; 3, 4", "matrix_b": "5, 6; 7, 8"},
    )
    assert matrix["result"] == [["19", "22"], ["43", "50"]]


def test_statistics_exact_values():
    binomial = _data(
        "stat-binomial-probability", {"n": 10, "p": 0.5, "k": 5, "mode": "exact"}
    )
    assert binomial["probability"] == pytest.approx(0.24609375)
    assert binomial["mean"] == 5.0
    assert binomial["variance"] == 2.5

    descriptive = _data(
        "stat-descriptive", {"values": "12, 15, 11, 18, 20, 15, 14, 19"}
    )
    assert descriptive["n"] == 8
    assert descriptive["mean"] == 15.5
    assert descriptive["median"] == 15.0

    correlation = _data(
        "stat-correlation",
        {"x_values": "1,2,3,4,5,6", "y_values": "2,4,5,4,5,7", "method": "pearson"},
    )
    assert correlation["r"] == pytest.approx(0.8783100656536799)
    assert correlation["n"] == 6


def test_physics_exact_values():
    kinematics = _data("phys-kinematics", {"u": 0, "a": 2, "t": 3})
    assert kinematics["v"] == pytest.approx(6.0)
    assert kinematics["s"] == pytest.approx(9.0)

    projectile = _data(
        "phys-projectile-motion",
        {"speed": 20, "angle": 45, "height": 0, "gravity": 9.80665},
    )
    assert projectile["range"] == pytest.approx(40.78864851911713)
    assert projectile["max_height"] == pytest.approx(10.197162129779285)

    photoelectric = _data(
        "phys-photoelectric", {"wavelength": 400, "work_function": 2.2}
    )
    assert photoelectric["photon_energy_ev"] == pytest.approx(3.0996049608300065)
    assert photoelectric["max_kinetic_ev"] == pytest.approx(0.8996049608300063)


def test_chemistry_exact_values():
    glucose = _data("chem-molar-mass", {"formula": "C6H12O6"})
    assert glucose["molar_mass"] == pytest.approx(180.156, abs=0.001)

    balanced = _data("chem-equation-balancer", {"equation": "Fe + O2 -> Fe2O3"})
    assert balanced["coefficients"] == [4, 3, 2]
    assert balanced["balanced_equation"] == "4 Fe + 3 O2 -> 2 Fe2O3"

    limiting = _data(
        "chem-limiting-reactant",
        {
            "equation": "N2 + H2 -> NH3",
            "reactant1": "N2",
            "amount1": 28,
            "reactant2": "H2",
            "amount2": 6,
            "unit": "mass",
            "product": "NH3",
        },
    )
    assert limiting["limiting"] == "H2"
    assert limiting["product_mass"] == pytest.approx(33.791666666666664)

    vsepr = _data("chem-vsepr", {"steric_number": 4, "lone_pairs": 0})
    assert vsepr["geometry"] == "tetrahedral"

    bomb = _data("chem-bomb-calorimetry", {"heat_capacity": 10, "delta_t": 2.5, "sample_mass": 1, "molar_mass": 180.16})
    assert bomb["heat_released_kj"] == pytest.approx(25.0)
    assert bomb["moles"] == pytest.approx(1 / 180.16, rel=1e-6)
    assert bomb["molar_internal_energy_kj"] == pytest.approx(-25 / (1 / 180.16), rel=1e-6)

    bomb_result = execute_tool(
        "chem-bomb-calorimetry",
        {"heat_capacity": 10, "delta_t": 2.5, "sample_mass": 1, "molar_mass": 180.16},
    )
    assert bomb_result["status"] == "success"
    assert "ΔU_comb" in bomb_result["output"]["formula"]
    assert "constant volume" in bomb_result["output"]["assumptions"][0]
    assert "ΔH" not in bomb_result["output"]["formula"]


def test_biology_exact_values():
    complement = _data(
        "bio-dna-complement",
        {"sequence": "ATGCGTACGTAGCTAGCTAG", "mode": "both"},
    )
    assert complement["complement"] == "TACGCATGCATCGATCGATC"
    assert complement["reverse_complement"] == "CTAGCTAGCTACGTACGCAT"

    translation = _data(
        "bio-translation", {"sequence": "AUGGCUAAAGUUUAA", "frame": 1}
    )
    assert translation["protein"] == "MAKV"
    assert translation["stop_codon"] == "UAA"

    punnett = _data(
        "bio-punnett", {"mode": "monohybrid", "parent1": "Aa", "parent2": "Aa"}
    )
    assert punnett["genotype_counts"] == {"AA": 1, "Aa": 2, "aa": 1}
    assert punnett["phenotype_counts"] == {"A_": 3, "aa": 1}

    hardy = _data("bio-hardy-weinberg", {"mode": "allele", "p": 0.6})
    assert hardy["AA"] == pytest.approx(0.36)
    assert hardy["Aa"] == pytest.approx(0.48)
    assert hardy["aa"] == pytest.approx(0.16)


def test_programming_exact_values():
    base = _data("prog-base-converter", {"value": "255", "from_base": 10, "to_base": 2})
    assert base["decimal"] == 255
    assert base["converted"] == "11111111"

    bitwise = _data("prog-bitwise-calculator", {"a": 12, "b": 10, "operation": "and"})
    assert bitwise["result"] == 8

    sql = _data(
        "prog-sql-playground",
        {"query": "SELECT name, gpa FROM students ORDER BY gpa DESC LIMIT 5;"},
    )
    assert sql["row_count"] == 5
    assert sql["columns"] == ["name", "gpa"]


def test_engineering_exact_values():
    v = _data("eng-ohms-law", {"mode": "voltage", "current": 2, "resistance": 6})
    assert v["voltage"] == pytest.approx(12.0)
    assert v["power"] == pytest.approx(24.0)

    re = _data("eng-reynolds-number", {"density": 1000, "velocity": 1, "diameter": 0.1, "viscosity": 0.001})
    assert re["reynolds"] == pytest.approx(100000.0)
    assert re["regime"] == "Turbulent"

    beam = _data("eng-beam-analysis", {"length": 6, "loads": '[{"position":3,"force":10000,"downward":true}]'})
    assert beam["reactions"]["ra"] == pytest.approx(5000.0)
    assert beam["reactions"]["rb"] == pytest.approx(5000.0)

    bridge = _data("eng-wheatstone-bridge", {"r1": 1000, "r2": 1000, "r3": 1000})
    assert bridge["rx"] == pytest.approx(1000.0)


def test_economics_exact_values():
    be = _data("econ-breakeven", {"price": 50, "fixed_cost": 10000, "variable_cost": 20})
    assert be["breakeven_quantity"] == pytest.approx(333.333333, rel=1e-4)
    assert be["breakeven_revenue"] == pytest.approx(16666.666667, rel=1e-4)

    npv = _data("econ-npv", {"initial_investment": 100000, "discount_rate": 0.1, "cash_flows": '[30000, 35000, 40000, 45000, 50000]'})
    assert npv["npv"] == pytest.approx(48032.61, abs=1)

    sharpe = _data("econ-sharpe-ratio", {"portfolio_return": 0.08, "risk_free_rate": 0.03, "volatility": 0.15})
    assert sharpe["sharpe_ratio"] == pytest.approx(0.333333, rel=1e-4)


def test_earth_sciences_exact_values():
    slope = _data("earth-slope-gradient", {"rise": 10, "run": 100})
    assert slope["gradient_pct"] == pytest.approx(10.0)
    assert slope["angle_deg"] == pytest.approx(5.71, abs=0.01)

    discharge = _data("earth-stream-discharge", {"width": 10, "depth": 1.5, "velocity": 0.8})
    assert discharge["area"] == pytest.approx(15.0)
    assert discharge["discharge"] == pytest.approx(12.0)

    quake = _data("earth-earthquake-magnitude", {"magnitude1": 5.0, "magnitude2": 7.0})
    assert quake["energy_ratio"] == pytest.approx(1000.0)


def test_linguistics_exact_values():
    syll = _data("ling-syllable-analyzer", {"word": "syllable"})
    assert syll["syllables"] == 2

    div = _data("ling-lexical-diversity", {"text": "the cat sat on the mat the dog sat on the log"})
    assert div["types"] == 7
    assert div["total_tokens"] == 12
    assert div["ttr"] == pytest.approx(7 / 12, rel=1e-4)

    read = _data("ling-readability", {"text": "The cat sat on the mat. The dog ran fast."})
    assert read["sentences"] == 2
    assert read["words"] == 10
