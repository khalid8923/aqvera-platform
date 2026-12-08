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
    assert len(TOOLS) == 240
    assert len({tool.id for tool in TOOLS}) == 240

    expected_prefix = {
        "programming": "prog-",
        "statistics": "stat-",
        "mathematics": "math-",
        "physics": "phys-",
        "chemistry": "chem-",
        "biology": "bio-",
    }
    counts = Counter((tool.domain, tool.level) for tool in TOOLS)
    for domain, prefix in expected_prefix.items():
        assert counts[(domain, "core")] == 20
        assert counts[(domain, "advanced")] == 10
        assert counts[(domain, "expert")] == 10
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
