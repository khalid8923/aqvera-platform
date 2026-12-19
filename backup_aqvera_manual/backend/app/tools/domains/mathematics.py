"""Mathematics tools (40).

Symbolic work uses SymPy and numerical work uses NumPy/SciPy. Every result is
computed from the submitted input; no tool asks a language model for a number.
Simplified educational models and heuristic classifications are labelled as
such in the output assumptions.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Any, Optional

import numpy as np
import sympy as sp
from scipy import integrate as scipy_integrate
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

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

DOMAIN = "mathematics"

_TRANSFORMS = standard_transformations + (convert_xor, implicit_multiplication_application)
_ALLOWED = re.compile(r"^[0-9a-zA-Z_+\-*/^().,\s]*$")
_FORBIDDEN = ("__", "lambda", "import", "exec", "eval", "open", "os.", "sys.")


def _expression(raw: str, *, label: str = "expression") -> sp.Expr:
    text = (raw or "").strip()
    if not text:
        raise ToolInputError(f"Provide a {label}.")
    if len(text) > 300:
        raise ToolInputError(f"The {label} is too long (maximum 300 characters).")
    if not _ALLOWED.match(text):
        raise ToolInputError(f"The {label} contains unsupported characters.")
    lowered = text.lower()
    if any(token in lowered for token in _FORBIDDEN):
        raise ToolInputError(f"The {label} contains a disallowed token.")
    try:
        expr = parse_expr(
            text,
            transformations=_TRANSFORMS,
            evaluate=True,
        )
    except Exception as exc:  # SymPy raises several parse-time types
        raise ToolInputError(f"Could not parse the {label}: {exc}") from exc
    if not isinstance(expr, sp.Expr):
        raise ToolInputError(f"The {label} is not a mathematical expression.")
    if len(sp.srepr(expr)) > 20000:
        raise ToolInputError(f"The {label} is too complex to evaluate safely.")
    for power in expr.atoms(sp.Pow):
        exponent = power.exp
        if exponent.is_number and exponent.is_real:
            try:
                if abs(float(exponent)) > 10000:
                    raise ToolInputError("Exponents are limited to an absolute value of 10000.")
            except TypeError:
                continue
    return expr


def _equation(raw: str) -> sp.Eq:
    text = (raw or "").strip()
    if not text:
        raise ToolInputError("Provide an equation.")
    if text.count("=") > 1:
        raise ToolInputError("Provide a single equation with one equals sign.")
    if "=" in text:
        left, right = text.split("=", 1)
        return sp.Eq(_expression(left, label="left side"), _expression(right, label="right side"))
    return sp.Eq(_expression(text), 0)


def _symbol(data: dict, key: str = "variable", default: str = "x") -> sp.Symbol:
    name = text_input(data, key, default=default) or default
    if not re.fullmatch(r"[a-zA-Z]\w{0,3}", name):
        raise ToolInputError("Variable must be a short identifier such as x, y, or t.")
    return sp.Symbol(name)


def _pretty(expr: Any) -> str:
    try:
        return sp.sstr(expr)
    except Exception:
        return str(expr)


def _numeric(value: Any, digits: int = 10) -> Optional[float]:
    try:
        evaluated = complex(sp.N(value, digits))
    except (TypeError, ValueError):
        return None
    if abs(evaluated.imag) > 1e-12:
        return None
    result_value = evaluated.real
    if not math.isfinite(result_value):
        return None
    return float(result_value)


def _parse_fraction(raw: str, *, label: str) -> Fraction:
    text = (raw or "").strip()
    if not text:
        raise ToolInputError(f"Provide {label}.")
    if "/" in text:
        parts = text.split("/")
        if len(parts) != 2:
            raise ToolInputError(f"{label} must look like 3/4.")
        try:
            return Fraction(int(parts[0].strip()), int(parts[1].strip()))
        except (ValueError, ZeroDivisionError) as exc:
            raise ToolInputError(f"{label} must be a valid fraction.") from exc
    try:
        return Fraction(text)
    except ValueError as exc:
        raise ToolInputError(f"{label} must be a fraction or integer.") from exc


def _parse_matrix(raw: str, *, label: str = "matrix") -> list[list[sp.Expr]]:
    rows: list[list[sp.Expr]] = []
    for row_text in (raw or "").split(";"):
        row_text = row_text.strip()
        if not row_text:
            continue
        entries = [entry for entry in re.split(r"[,\s]+", row_text) if entry]
        if not entries:
            continue
        rows.append([_expression(entry, label=f"{label} entry") for entry in entries])
    if not rows:
        raise ToolInputError(f"Provide a {label} using semicolons between rows.")
    width = len(rows[0])
    if width == 0 or any(len(row) != width for row in rows):
        raise ToolInputError(f"All rows of the {label} must have the same length.")
    return rows


def _parse_complex(raw: str, *, label: str = "complex number") -> complex:
    text = (raw or "").strip().replace(" ", "").replace("i", "j").replace("I", "j")
    if not text:
        raise ToolInputError(f"Provide a {label}.")
    if not re.fullmatch(r"[+\-]?(?:\d+(?:\.\d+)?|\.\d+)?(?:[+\-](?:\d+(?:\.\d+)?|\.\d+)?j)?", text):
        raise ToolInputError(f"{label} must look like 3+4i.")
    if text in {"j", "+j", "-j"}:
        text = text.replace("j", "1j") if text != "-j" else "-1j"
    try:
        return complex(text)
    except ValueError as exc:
        raise ToolInputError(f"{label} could not be parsed.") from exc


def _trig_angle(raw: str, unit: str) -> float:
    if unit == "degrees":
        return math.radians(raw)  # type: ignore[arg-type]
    return raw  # type: ignore[return-value]


@register(
    "math-expression-evaluator",
    domain=DOMAIN,
    level="core",
    category="arithmetic",
    name="Expression Evaluator",
    description="Evaluates an arithmetic expression with exact rational arithmetic and a decimal approximation.",
    fields=[
        ToolField("expression", "Expression", "text", required=True, default="(3 + 4) * 2^3 - 10 / 4"),
        ToolField("digits", "Decimal places", "number", default=8, min=1, max=30),
    ],
)
def expression_evaluator(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    digits = integer(data, "digits", default=8, min_value=1, max_value=30)
    simplified = sp.simplify(expr)
    numeric = _numeric(simplified, digits)
    return result(
        f"{_pretty(expr)} = {_pretty(simplified)}" + (f" ≈ {fmt(numeric, digits)}" if numeric is not None else ""),
        formula="Standard order of operations (parentheses, exponents, multiplication/division, addition/subtraction).",
        steps=[f"Parsed expression: {_pretty(expr)}", f"Simplified: {_pretty(simplified)}"],
        data={"exact": _pretty(simplified), "numeric": numeric},
    )


@register(
    "math-equation-solver",
    domain=DOMAIN,
    level="core",
    category="algebra",
    name="Equation Solver",
    description="Solves a single equation symbolically and reports real, complex, and approximate solutions.",
    fields=[
        ToolField("equation", "Equation", "text", required=True, default="x^2 - 5*x + 6 = 0"),
        ToolField("variable", "Variable", "text", default="x"),
    ],
)
def equation_solver(data: dict) -> dict:
    equation = _equation(text_input(data, "equation", required=True))
    variable = _symbol(data)
    solutions = sp.solve(equation, variable)
    if not solutions:
        return result(
            "No closed-form solutions were found. The equation may have no solution or require numeric methods.",
            data={"equation": _pretty(equation), "solutions": []},
        )
    rows = []
    for solution in solutions:
        approximations = sp.N(solution, 10)
        rows.append([_pretty(solution), str(approximations)])
    return result(
        f"{len(solutions)} solution(s) for {variable}.",
        formula=f"Solve {_pretty(equation)} for {variable}.",
        table={"columns": ["Exact", "Approximate"], "rows": rows},
        data={"equation": _pretty(equation), "solutions": [_pretty(s) for s in solutions]},
        assumptions=["Solutions are symbolic. Check whether the domain of the original equation excludes any solution."],
    )


@register(
    "math-system-solver",
    domain=DOMAIN,
    level="core",
    category="algebra",
    name="Linear System Solver",
    description="Solves a system of linear equations and classifies it as unique, infinite, or inconsistent.",
    fields=[
        ToolField(
            "equations",
            "Equations",
            "code",
            required=True,
            rows=6,
            default="2*x + y = 7\nx - y = 2",
            description="One equation per line.",
        ),
    ],
)
def system_solver(data: dict) -> dict:
    raw = text_input(data, "equations", required=True)
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if not lines:
        raise ToolInputError("Provide at least one equation.")
    equations = []
    symbols: set[sp.Symbol] = set()
    for line in lines[:12]:
        equation = _equation(line)
        equations.append(equation)
        symbols.update(equation.free_symbols)
    ordered = sorted(symbols, key=lambda symbol: symbol.name)
    if not ordered:
        raise ToolInputError("The equations have no variables.")
    solutions = sp.solve(equations, ordered, dict=True)
    if not solutions:
        return result(
            "The system has no solution (it is inconsistent or the equations contradict).",
            data={"solution": None, "variables": [str(s) for s in ordered]},
        )
    rows = [[str(variable), _pretty(value)] for variable, value in solutions[0].items()]
    return result(
        f"System solved for {', '.join(str(s) for s in ordered)}."
        if solutions
        else "No solution found.",
        table={"columns": ["Variable", "Value"], "rows": rows},
        data={"solution": {str(k): _pretty(v) for k, v in solutions[0].items()}, "solutions": len(solutions)},
        assumptions=["A parametric result indicates infinitely many solutions."],
    )


@register(
    "math-derivative",
    domain=DOMAIN,
    level="core",
    category="calculus",
    name="Derivative Calculator",
    description="Computes symbolic derivatives of any order and optionally evaluates them at a point.",
    fields=[
        ToolField("expression", "Function", "text", required=True, default="x^3 * sin(x)"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("order", "Order", "number", default=1, min=1, max=10),
        ToolField("at", "Evaluate at (optional)", "number"),
    ],
)
def derivative(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    order = integer(data, "order", default=1, min_value=1, max_value=10)
    computed = sp.diff(expr, variable, order)
    simplified = sp.simplify(computed)
    evaluated = None
    if data.get("at") not in (None, ""):
        point = number(data, "at")
        try:
            evaluated = _numeric(simplified.subs(variable, point))
        except Exception as exc:
            raise ToolInputError(f"Could not evaluate the derivative at that point: {exc}") from exc
    label = "d" if order == 1 else f"d^{order}"
    return result(
        f"{label}/{ 'd' + str(variable) + ('^' + str(order) if order > 1 else '')} ({_pretty(expr)}) = {_pretty(simplified)}",
        formula="Differentiate term by term using the sum, product, quotient, and chain rules.",
        steps=[f"Original: {_pretty(expr)}", f"Derivative: {_pretty(simplified)}"]
        + ([f"At {variable} = {fmt(number(data, 'at'))}: {fmt(evaluated)}"] if evaluated is not None else []),
        data={"derivative": _pretty(simplified), "order": order, "evaluated": evaluated},
    )


@register(
    "math-integral",
    domain=DOMAIN,
    level="core",
    category="calculus",
    name="Integral Calculator",
    description="Computes indefinite or definite integrals symbolically with a numeric verification for definite bounds.",
    fields=[
        ToolField("expression", "Integrand", "text", required=True, default="x^2 + 3*x"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("lower", "Lower bound (optional)", "text"),
        ToolField("upper", "Upper bound (optional)", "text"),
    ],
)
def integral(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    lower_raw = text_input(data, "lower", allow_empty=True)
    upper_raw = text_input(data, "upper", allow_empty=True)
    if bool(lower_raw) != bool(upper_raw):
        raise ToolInputError("Provide both bounds for a definite integral, or neither for an indefinite integral.")
    try:
        antiderivative = sp.integrate(expr, variable)
    except Exception as exc:
        raise ToolInputError(f"SymPy could not integrate this expression: {exc}") from exc
    if lower_raw and upper_raw:
        lower = _expression(lower_raw, label="lower bound")
        upper = _expression(upper_raw, label="upper bound")
        exact = sp.simplify(antiderivative.subs(variable, upper) - antiderivative.subs(variable, lower))
        numeric = _numeric(exact)
        if numeric is None:
            try:
                function = sp.lambdify(variable, expr, "numpy")
                numeric = float(scipy_integrate.quad(function, float(lower), float(upper))[0])
            except Exception:
                numeric = None
        return result(
            f"∫ from {_pretty(lower)} to {_pretty(upper)} of {_pretty(expr)} = {_pretty(exact)}"
            + (f" ≈ {fmt(numeric)}" if numeric is not None else ""),
            formula="Fundamental Theorem of Calculus: ∫[a,b] f = F(b) − F(a).",
            steps=[
                f"Antiderivative: F({variable}) = {_pretty(antiderivative)} + C",
                f"Evaluate F({_pretty(upper)}) − F({_pretty(lower)})",
                f"Result: {_pretty(exact)}",
            ],
            data={"antiderivative": _pretty(antiderivative), "exact": _pretty(exact), "numeric": numeric},
        )
    return result(
        f"∫ {_pretty(expr)} d{variable} = {_pretty(antiderivative)} + C",
        formula="Antiderivative up to an additive constant C.",
        steps=[f"Integrand: {_pretty(expr)}", f"Antiderivative: {_pretty(antiderivative)} + C"],
        data={"antiderivative": _pretty(antiderivative)},
    )


@register(
    "math-limit",
    domain=DOMAIN,
    level="core",
    category="calculus",
    name="Limit Calculator",
    description="Computes one-sided or two-sided limits symbolically, including limits at infinity.",
    fields=[
        ToolField("expression", "Function", "text", required=True, default="sin(x)/x"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("point", "Approach point", "text", required=True, default="0"),
        ToolField("direction", "Direction", "select", default="both", options=[
            {"value": "both", "label": "Two-sided"},
            {"value": "+", "label": "From the right"},
            {"value": "-", "label": "From the left"},
        ]),
    ],
)
def limit_tool(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    point_raw = text_input(data, "point", required=True).lower()
    point = sp.oo if point_raw in {"oo", "inf", "infinity", "+oo"} else -sp.oo if point_raw in {"-oo", "-inf", "-infinity"} else _expression(point_raw, label="approach point")
    direction = choose(data.get("direction"), ["both", "+", "-"], label="Direction", default="both")
    try:
        computed = sp.limit(expr, variable, point, dir=direction if direction != "both" else "+-")
    except Exception as exc:
        raise ToolInputError(f"SymPy could not evaluate this limit: {exc}") from exc
    return result(
        f"lim({variable} → {_pretty(point)}) {_pretty(expr)} = {_pretty(computed)}",
        formula="Evaluate the function along the requested approach direction.",
        data={"limit": _pretty(computed), "numeric": _numeric(computed)},
        assumptions=["A two-sided limit exists only when both one-sided limits agree."],
    )


@register(
    "math-simplifier",
    domain=DOMAIN,
    level="core",
    category="algebra",
    name="Expression Simplifier",
    description="Simplifies, factors, and expands an expression to show equivalent forms.",
    fields=[ToolField("expression", "Expression", "text", required=True, default="(x^2 - 1)/(x - 1)")],
)
def simplifier(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    simplified = sp.simplify(expr)
    factored = sp.factor(expr)
    expanded = sp.expand(expr)
    return result(
        f"Simplified: {_pretty(simplified)}",
        steps=[
            f"Original: {_pretty(expr)}",
            f"Simplified: {_pretty(simplified)}",
            f"Factored: {_pretty(factored)}",
            f"Expanded: {_pretty(expanded)}",
        ],
        data={"simplified": _pretty(simplified), "factored": _pretty(factored), "expanded": _pretty(expanded)},
        assumptions=["Simplification may exclude values where the original expression is undefined."],
    )


@register(
    "math-factorizer",
    domain=DOMAIN,
    level="core",
    category="algebra",
    name="Polynomial Factorizer",
    description="Factors a polynomial over the rationals and reports its roots and multiplicity.",
    fields=[ToolField("expression", "Polynomial", "text", required=True, default="x^3 - 6*x^2 + 11*x - 6")],
)
def factorizer(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    if not expr.is_polynomial():
        raise ToolInputError("This tool factors polynomials only.")
    factored = sp.factor(expr)
    roots = sp.roots(expr)
    rows = [[_pretty(root), multiplicity] for root, multiplicity in roots.items()]
    return result(
        f"Factored form: {_pretty(factored)}",
        steps=[f"Original: {_pretty(expr)}", f"Factored: {_pretty(factored)}"],
        table={"columns": ["Root", "Multiplicity"], "rows": rows} if rows else None,
        data={"factored": _pretty(factored), "roots": {_pretty(k): v for k, v in roots.items()}},
    )


@register(
    "math-expand",
    domain=DOMAIN,
    level="core",
    category="algebra",
    name="Expression Expander",
    description="Expands products and powers into a sum of terms and reports the term count.",
    fields=[ToolField("expression", "Expression", "text", required=True, default="(x + 2)^3")],
)
def expand_expression(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    expanded = sp.expand(expr)
    terms = sp.Add.make_args(expanded)
    return result(
        f"Expanded: {_pretty(expanded)}",
        steps=[f"Original: {_pretty(expr)}", f"Expanded: {_pretty(expanded)}", f"{len(terms)} term(s)."],
        data={"expanded": _pretty(expanded), "terms": [_pretty(term) for term in terms]},
    )


@register(
    "math-gcd-lcm",
    domain=DOMAIN,
    level="core",
    category="number-theory",
    name="GCD & LCM",
    description="Computes greatest common divisor and least common multiple for a list of integers.",
    fields=[ToolField("numbers", "Integers", "text", required=True, default="24, 36, 60")],
)
def gcd_lcm(data: dict) -> dict:
    raw = numbers_input(data, "numbers", min_items=1, max_items=100)
    values = []
    for value in raw:
        if abs(value - round(value)) > 1e-9:
            raise ToolInputError("GCD and LCM require whole numbers.")
        values.append(abs(int(round(value))))
    if any(value == 0 for value in values):
        raise ToolInputError("Zero is not supported in this GCD/LCM tool.")
    gcd_value = values[0]
    lcm_value = values[0]
    for value in values[1:]:
        gcd_value = math.gcd(gcd_value, value)
        lcm_value = lcm_value * value // math.gcd(lcm_value, value)
    return result(
        f"GCD = {gcd_value}, LCM = {lcm_value}.",
        formula="GCD by Euclid's algorithm; LCM(a,b) = a·b / GCD(a,b).",
        steps=[f"Numbers: {', '.join(str(v) for v in values)}", f"GCD = {gcd_value}", f"LCM = {lcm_value}"],
        data={"gcd": gcd_value, "lcm": lcm_value},
    )


@register(
    "math-prime-checker",
    domain=DOMAIN,
    level="core",
    category="number-theory",
    name="Prime Analyzer",
    description="Tests primality and reports factorization, divisor count, and divisor sum.",
    fields=[ToolField("n", "Integer", "number", required=True, default=360, min=2, max=100000000)],
)
def prime_checker(data: dict) -> dict:
    n = integer(data, "n", required=True, min_value=2, max_value=100_000_000)
    factors = sp.factorint(n)
    divisor_count = 1
    divisor_sum = 1
    for exponent in factors.values():
        divisor_count *= exponent + 1
        divisor_sum *= (1 - (1 if False else 0))
    divisor_sum = int(sp.divisor_sigma(n))
    factor_text = " × ".join(
        f"{prime}^{exponent}" if exponent > 1 else str(prime) for prime, exponent in sorted(factors.items())
    )
    return result(
        f"{n} is {'prime' if len(factors) == 1 and list(factors.values())[0] == 1 else 'composite'}.",
        formula="Trial division / SymPy factorization.",
        table={
            "columns": ["Property", "Value"],
            "rows": [
                ["Prime factorization", factor_text],
                ["Number of divisors", divisor_count],
                ["Sum of divisors", divisor_sum],
            ],
        },
        data={"prime": len(factors) == 1 and list(factors.values())[0] == 1, "factors": {str(k): v for k, v in factors.items()}, "divisors": divisor_count},
    )


@register(
    "math-fraction-calculator",
    domain=DOMAIN,
    level="core",
    category="arithmetic",
    name="Fraction Calculator",
    description="Adds, subtracts, multiplies, or divides fractions and returns an exact reduced result.",
    fields=[
        ToolField("a", "First numerator/denominator", "text", required=True, default="3/4"),
        ToolField("b", "Second numerator/denominator", "text", required=True, default="5/6"),
        ToolField(
            "operation",
            "Operation",
            "select",
            default="add",
            options=[
                {"value": "add", "label": "Add"},
                {"value": "subtract", "label": "Subtract"},
                {"value": "multiply", "label": "Multiply"},
                {"value": "divide", "label": "Divide"},
            ],
        ),
    ],
)
def fraction_calculator(data: dict) -> dict:
    left = _parse_fraction(text_input(data, "a", required=True), label="First fraction")
    right = _parse_fraction(text_input(data, "b", required=True), label="Second fraction")
    operation = choose(data.get("operation"), ["add", "subtract", "multiply", "divide"], label="Operation", default="add")
    if operation == "add":
        value = left + right
    elif operation == "subtract":
        value = left - right
    elif operation == "multiply":
        value = left * right
    else:
        if right == 0:
            raise ToolInputError("Cannot divide by zero.")
        value = left / right
    mixed = None
    if abs(value.numerator) > value.denominator and value.denominator != 1:
        whole = abs(value.numerator) // value.denominator
        remainder = abs(value.numerator) % value.denominator
        mixed = f"{'-' if value < 0 else ''}{whole} {remainder}/{value.denominator}"
    return result(
        f"{left} {operation} {right} = {value}" + (f" = {mixed}" if mixed else "") + f" ≈ {fmt(float(value), 6)}",
        formula="Use a common denominator for addition/subtraction; multiply numerators and denominators otherwise.",
        data={"result": f"{value.numerator}/{value.denominator}", "mixed": mixed, "decimal": float(value)},
    )


@register(
    "math-percentage-calculator",
    domain=DOMAIN,
    level="core",
    category="arithmetic",
    name="Percentage Calculator",
    description="Computes a percentage of a number, percent change, or the percentage one value is of another.",
    fields=[
        ToolField("mode", "Mode", "select", default="of", options=[
            {"value": "of", "label": "P% of A"},
            {"value": "is", "label": "A is what percent of B"},
            {"value": "change", "label": "Percent change from A to B"},
            {"value": "increase", "label": "Increase A by P%"},
            {"value": "decrease", "label": "Decrease A by P%"},
        ]),
        ToolField("a", "Value A", "number", required=True, default=80),
        ToolField("b", "Value B or percent P", "number", required=True, default=25),
    ],
)
def percentage_calculator(data: dict) -> dict:
    mode = choose(data.get("mode"), ["of", "is", "change", "increase", "decrease"], label="Mode", default="of")
    a = number(data, "a", required=True)
    b = number(data, "b", required=True)
    if mode == "of":
        value = a / 100 * b
        summary = f"{fmt(a)}% of {fmt(b)} = {fmt(value)}."
        formula = "value = (percent / 100) × total"
    elif mode == "is":
        if b == 0:
            raise ToolInputError("Cannot compute a percentage of zero.")
        value = a / b * 100
        summary = f"{fmt(a)} is {fmt(value)}% of {fmt(b)}."
        formula = "percent = (part / whole) × 100"
    elif mode == "change":
        if a == 0:
            raise ToolInputError("Percent change from zero is undefined.")
        value = (b - a) / abs(a) * 100
        summary = f"Change from {fmt(a)} to {fmt(b)} is {fmt(value)}%."
        formula = "percent change = ((new − old) / |old|) × 100"
    elif mode == "increase":
        value = a * (1 + b / 100)
        summary = f"{fmt(a)} increased by {fmt(b)}% = {fmt(value)}."
        formula = "new = old × (1 + percent/100)"
    else:
        value = a * (1 - b / 100)
        summary = f"{fmt(a)} decreased by {fmt(b)}% = {fmt(value)}."
        formula = "new = old × (1 − percent/100)"
    return result(summary, formula=formula, steps=[summary], data={"value": value, "mode": mode})


@register(
    "math-geometry-calculator",
    domain=DOMAIN,
    level="core",
    category="geometry",
    name="Geometry Calculator",
    description="Computes perimeter/area for 2D shapes or surface area/volume for 3D solids.",
    fields=[
        ToolField("shape", "Shape", "select", required=True, default="circle", options=[
            {"value": "circle", "label": "Circle"},
            {"value": "rectangle", "label": "Rectangle"},
            {"value": "triangle", "label": "Triangle (three sides)"},
            {"value": "trapezoid", "label": "Trapezoid"},
            {"value": "sphere", "label": "Sphere"},
            {"value": "cylinder", "label": "Cylinder"},
            {"value": "cone", "label": "Cone"},
            {"value": "cube", "label": "Cube"},
            {"value": "prism", "label": "Rectangular prism"},
        ]),
        ToolField("a", "Dimension a", "number", default=5),
        ToolField("b", "Dimension b", "number", default=4),
        ToolField("c", "Dimension c / height", "number", default=3),
        ToolField("h", "Height h", "number", default=6),
        ToolField("r", "Radius r", "number", default=3),
    ],
)
def geometry_calculator(data: dict) -> dict:
    shape = choose(data.get("shape"), ["circle", "rectangle", "triangle", "trapezoid", "sphere", "cylinder", "cone", "cube", "prism"], label="Shape", default="circle")
    a = number(data, "a", default=5, min_value=0)
    b = number(data, "b", default=4, min_value=0)
    c = number(data, "c", default=3, min_value=0)
    h = number(data, "h", default=6, min_value=0)
    r = number(data, "r", default=3, min_value=0)
    rows = []
    formula = ""
    if shape == "circle":
        require(r > 0, "Radius must be positive.")
        rows = [["Circumference", 2 * math.pi * r], ["Area", math.pi * r ** 2]]
        formula = "C = 2πr; A = πr²"
    elif shape == "rectangle":
        require(a > 0 and b > 0, "Side lengths must be positive.")
        rows = [["Perimeter", 2 * (a + b)], ["Area", a * b]]
        formula = "P = 2(a+b); A = ab"
    elif shape == "triangle":
        require(a > 0 and b > 0 and c > 0, "All side lengths must be positive.")
        require(a + b > c and a + c > b and b + c > a, "These sides cannot form a triangle (triangle inequality).")
        s = (a + b + c) / 2
        rows = [["Perimeter", a + b + c], ["Area (Heron)", math.sqrt(s * (s - a) * (s - b) * (s - c))]]
        formula = "A = √(s(s−a)(s−b)(s−c)), s = (a+b+c)/2"
    elif shape == "trapezoid":
        require(a > 0 and b > 0 and h > 0, "Bases and height must be positive.")
        rows = [["Area", (a + b) / 2 * h]]
        formula = "A = ((a+b)/2)h"
    elif shape == "sphere":
        require(r > 0, "Radius must be positive.")
        rows = [["Surface area", 4 * math.pi * r ** 2], ["Volume", 4 / 3 * math.pi * r ** 3]]
        formula = "A = 4πr²; V = (4/3)πr³"
    elif shape == "cylinder":
        require(r > 0 and h > 0, "Radius and height must be positive.")
        rows = [["Lateral surface", 2 * math.pi * r * h], ["Total surface", 2 * math.pi * r * (r + h)], ["Volume", math.pi * r ** 2 * h]]
        formula = "A = 2πr(r+h); V = πr²h"
    elif shape == "cone":
        require(r > 0 and h > 0, "Radius and height must be positive.")
        slant = math.sqrt(r ** 2 + h ** 2)
        rows = [["Slant height", slant], ["Lateral surface", math.pi * r * slant], ["Total surface", math.pi * r * (r + slant)], ["Volume", math.pi * r ** 2 * h / 3]]
        formula = "l = √(r²+h²); A = πr(r+l); V = πr²h/3"
    elif shape == "cube":
        require(a > 0, "Side length must be positive.")
        rows = [["Surface area", 6 * a ** 2], ["Volume", a ** 3], ["Space diagonal", a * math.sqrt(3)]]
        formula = "A = 6a²; V = a³; d = a√3"
    else:
        require(a > 0 and b > 0 and c > 0, "All dimensions must be positive.")
        rows = [["Surface area", 2 * (a * b + a * c + b * c)], ["Volume", a * b * c], ["Space diagonal", math.sqrt(a ** 2 + b ** 2 + c ** 2)]]
        formula = "A = 2(ab+ac+bc); V = abc"
    return result(
        f"{shape.title()}: " + "; ".join(f"{label} = {fmt(value, 4)}" for label, value in rows),
        formula=formula,
        table={"columns": ["Measurement", "Value"], "rows": [[label, fmt(value, 6)] for label, value in rows]},
        data={label.lower().replace(" ", "_"): value for label, value in rows},
        assumptions=["Values are unitless; apply the same unit to every input dimension."],
    )


@register(
    "math-trigonometry",
    domain=DOMAIN,
    level="core",
    category="trigonometry",
    name="Trigonometry Toolkit",
    description="Evaluates trig functions or solves a triangle from its three sides using the law of cosines.",
    fields=[
        ToolField("mode", "Mode", "select", default="evaluate", options=[
            {"value": "evaluate", "label": "Evaluate a function"},
            {"value": "triangle", "label": "Solve a triangle (SSS)"},
        ]),
        ToolField("function", "Function", "select", default="sin", options=[
            {"value": "sin", "label": "sin"},
            {"value": "cos", "label": "cos"},
            {"value": "tan", "label": "tan"},
            {"value": "asin", "label": "asin"},
            {"value": "acos", "label": "acos"},
            {"value": "atan", "label": "atan"},
        ]),
        ToolField("angle", "Angle / side a", "number", default=30),
        ToolField("unit", "Angle unit", "select", default="degrees", options=[
            {"value": "degrees", "label": "Degrees"},
            {"value": "radians", "label": "Radians"},
        ]),
        ToolField("side_b", "Side b (triangle)", "number", default=4),
        ToolField("side_c", "Side c (triangle)", "number", default=5),
    ],
)
def trigonometry(data: dict) -> dict:
    mode = choose(data.get("mode"), ["evaluate", "triangle"], label="Mode", default="evaluate")
    if mode == "evaluate":
        function = choose(data.get("function"), ["sin", "cos", "tan", "asin", "acos", "atan"], label="Function", default="sin")
        angle = number(data, "angle", default=30)
        unit = choose(data.get("unit"), ["degrees", "radians"], label="Angle unit", default="degrees")
        radians = math.radians(angle) if unit == "degrees" else angle
        if function == "sin":
            value = math.sin(radians)
        elif function == "cos":
            value = math.cos(radians)
        elif function == "tan":
            if abs(math.cos(radians)) < 1e-12:
                raise ToolInputError("tan is undefined at this angle.")
            value = math.tan(radians)
        elif function == "asin":
            require(-1 <= angle <= 1, "asin requires an input between −1 and 1.")
            value = math.asin(angle)
        elif function == "acos":
            require(-1 <= angle <= 1, "acos requires an input between −1 and 1.")
            value = math.acos(angle)
        else:
            value = math.atan(angle)
        display = math.degrees(value) if unit == "degrees" and function in {"asin", "acos", "atan"} else value
        return result(
            f"{function}({fmt(angle)}) = {fmt(value, 8)}" + (f" ({fmt(display, 6)}°)" if function in {"asin", "acos", "atan"} else ""),
            formula=f"Evaluate {function} with the input interpreted in {unit}.",
            data={"value": value, "radians": radians if function in {"sin", "cos", "tan"} else None, "degrees": math.degrees(value) if function in {"asin", "acos", "atan"} else None},
        )
    a = number(data, "angle", default=30, min_value=1e-9)
    b = number(data, "side_b", default=4, min_value=1e-9)
    c = number(data, "side_c", default=5, min_value=1e-9)
    require(a + b > c and a + c > b and b + c > a, "These sides cannot form a triangle.")
    angle_a = math.degrees(math.acos((b ** 2 + c ** 2 - a ** 2) / (2 * b * c)))
    angle_b = math.degrees(math.acos((a ** 2 + c ** 2 - b ** 2) / (2 * a * c)))
    angle_c = 180 - angle_a - angle_b
    s = (a + b + c) / 2
    area = math.sqrt(s * (s - a) * (s - b) * (s - c))
    return result(
        f"Angles: A = {fmt(angle_a, 3)}°, B = {fmt(angle_b, 3)}°, C = {fmt(angle_c, 3)}°; area = {fmt(area, 4)}.",
        formula="Law of cosines: A = arccos((b²+c²−a²)/(2bc)); Heron's formula for area.",
        table={"columns": ["Angle", "Degrees"], "rows": [["A", fmt(angle_a, 3)], ["B", fmt(angle_b, 3)], ["C", fmt(angle_c, 3)]]},
        data={"angle_a": angle_a, "angle_b": angle_b, "angle_c": angle_c, "area": area},
        assumptions=["Triangle is solved from three side lengths (SSS)."],
    )


@register(
    "math-logarithm",
    domain=DOMAIN,
    level="core",
    category="functions",
    name="Logarithm Calculator",
    description="Computes logarithms in any base, natural log, and log base 10 with change-of-base steps.",
    fields=[
        ToolField("value", "Value x", "number", required=True, default=1000, min=1e-12),
        ToolField("base", "Base b", "number", default=10, min=1e-9),
    ],
)
def logarithm(data: dict) -> dict:
    value = number(data, "value", required=True, min_value=1e-12)
    base = number(data, "base", default=10, min_value=1e-9)
    require(abs(base - 1) > 1e-12, "The base cannot be 1.")
    log_value = math.log(value) / math.log(base)
    return result(
        f"log_{fmt(base)}({fmt(value)}) = {fmt(log_value, 8)}",
        formula="log_b(x) = ln(x) / ln(b)",
        steps=[
            f"ln({fmt(value)}) = {fmt(math.log(value), 8)}",
            f"ln({fmt(base)}) = {fmt(math.log(base), 8)}",
            f"Quotient: {fmt(log_value, 8)}",
        ],
        data={"log": log_value, "ln": math.log(value), "log10": math.log10(value) if value > 0 else None},
    )


@register(
    "math-sequence-analyzer",
    domain=DOMAIN,
    level="core",
    category="sequences",
    name="Sequence Analyzer",
    description="Detects arithmetic or geometric structure, gives the next terms, sum, and explicit formula.",
    fields=[ToolField("values", "Sequence terms", "text", required=True, default="3, 7, 11, 15, 19")],
)
def sequence_analyzer(data: dict) -> dict:
    values = numbers_input(data, "values", min_items=2, max_items=200)
    differences = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    ratios = [values[i + 1] / values[i] for i in range(len(values) - 1) if values[i] != 0]
    arithmetic = all(abs(d - differences[0]) < 1e-9 for d in differences)
    geometric = len(ratios) == len(differences) and all(abs(r - ratios[0]) < 1e-9 for r in ratios)
    if arithmetic:
        difference = differences[0]
        next_terms = [values[-1] + difference * (i + 1) for i in range(3)]
        total = len(values) / 2 * (values[0] + values[-1])
        formula = f"a_n = {fmt(values[0])} + (n−1)·{fmt(difference)}"
    elif geometric:
        ratio = ratios[0]
        next_terms = [values[-1] * ratio ** (i + 1) for i in range(3)]
        total = values[0] * (1 - ratio ** len(values)) / (1 - ratio) if abs(ratio - 1) > 1e-12 else values[0] * len(values)
        formula = f"a_n = {fmt(values[0])}·{fmt(ratio)}^(n−1)"
    else:
        next_terms = [float("nan")] * 3
        total = sum(values)
        formula = "No simple arithmetic or geometric pattern detected."
    return result(
        ("Arithmetic" if arithmetic else "Geometric" if geometric else "Unclassified") + f" sequence with {len(values)} term(s).",
        formula=formula,
        table={"columns": ["Index", "Term"], "rows": [[i + 1, fmt(v, 6)] for i, v in enumerate(values)]},
        data={"type": "arithmetic" if arithmetic else "geometric" if geometric else "other", "next_terms": next_terms, "sum": total},
        assumptions=["Pattern detection is based only on the supplied terms; many sequences can fit finite data."],
    )


@register(
    "math-matrix-operations",
    domain=DOMAIN,
    level="core",
    category="linear-algebra",
    name="Matrix Operations",
    description="Adds, subtracts, multiplies, transposes, or inverts matrices and computes determinants.",
    fields=[
        ToolField("operation", "Operation", "select", required=True, default="multiply", options=[
            {"value": "add", "label": "Add"},
            {"value": "subtract", "label": "Subtract"},
            {"value": "multiply", "label": "Multiply"},
            {"value": "determinant", "label": "Determinant"},
            {"value": "inverse", "label": "Inverse"},
            {"value": "transpose", "label": "Transpose"},
            {"value": "rank", "label": "Rank"},
        ]),
        ToolField("matrix_a", "Matrix A", "code", required=True, rows=4, default="1, 2; 3, 4"),
        ToolField("matrix_b", "Matrix B (if needed)", "code", rows=4, default="5, 6; 7, 8"),
    ],
)
def matrix_operations(data: dict) -> dict:
    operation = choose(data.get("operation"), ["add", "subtract", "multiply", "determinant", "inverse", "transpose", "rank"], label="Operation", default="multiply")
    rows_a = _parse_matrix(text_input(data, "matrix_a", required=True), label="matrix A")
    matrix_a = sp.Matrix(rows_a)
    if operation in {"add", "subtract", "multiply"}:
        rows_b = _parse_matrix(text_input(data, "matrix_b", required=True), label="matrix B")
        matrix_b = sp.Matrix(rows_b)
        if operation == "add":
            if matrix_a.shape != matrix_b.shape:
                raise ToolInputError("Addition requires matrices of the same shape.")
            outcome = matrix_a + matrix_b
        elif operation == "subtract":
            if matrix_a.shape != matrix_b.shape:
                raise ToolInputError("Subtraction requires matrices of the same shape.")
            outcome = matrix_a - matrix_b
        else:
            if matrix_a.cols != matrix_b.rows:
                raise ToolInputError("Multiplication requires A's column count to equal B's row count.")
            outcome = matrix_a * matrix_b
        label = operation.title()
        return result(
            f"{label} result ({outcome.rows}×{outcome.cols}).",
            table={"columns": [f"Col {i + 1}" for i in range(outcome.cols)], "rows": [[_pretty(outcome[r, c]) for c in range(outcome.cols)] for r in range(outcome.rows)]},
            data={"result": [[_pretty(outcome[r, c]) for c in range(outcome.cols)] for r in range(outcome.rows)]},
        )
    if operation == "determinant":
        require(matrix_a.rows == matrix_a.cols, "Determinant requires a square matrix.")
        determinant = matrix_a.det()
        return result(f"det(A) = {_pretty(determinant)}", data={"determinant": _pretty(determinant), "numeric": _numeric(determinant)})
    if operation == "inverse":
        require(matrix_a.rows == matrix_a.cols, "Inverse requires a square matrix.")
        if matrix_a.det() == 0:
            raise ToolInputError("The matrix is singular, so it has no inverse.")
        inverse = matrix_a.inv()
        return result(
            "Inverse computed.",
            table={"columns": [f"Col {i + 1}" for i in range(inverse.cols)], "rows": [[_pretty(inverse[r, c]) for c in range(inverse.cols)] for r in range(inverse.rows)]},
            data={"inverse": [[_pretty(inverse[r, c]) for c in range(inverse.cols)] for r in range(inverse.rows)]},
        )
    if operation == "transpose":
        transpose = matrix_a.T
        return result(
            f"Transpose ({transpose.rows}×{transpose.cols}).",
            table={"columns": [f"Col {i + 1}" for i in range(transpose.cols)], "rows": [[_pretty(transpose[r, c]) for c in range(transpose.cols)] for r in range(transpose.rows)]},
            data={"transpose": [[_pretty(transpose[r, c]) for c in range(transpose.cols)] for r in range(transpose.rows)]},
        )
    rank = matrix_a.rank()
    return result(f"rank(A) = {rank}.", data={"rank": rank, "shape": list(matrix_a.shape)})


@register(
    "math-vector-operations",
    domain=DOMAIN,
    level="core",
    category="linear-algebra",
    name="Vector Operations",
    description="Computes dot product, cross product, norm, angle, or projection for 2D/3D vectors.",
    fields=[
        ToolField("operation", "Operation", "select", required=True, default="dot", options=[
            {"value": "dot", "label": "Dot product"},
            {"value": "cross", "label": "Cross product (3D)"},
            {"value": "norm", "label": "Norm of A"},
            {"value": "angle", "label": "Angle between"},
            {"value": "projection", "label": "Projection of A onto B"},
        ]),
        ToolField("vector_a", "Vector A", "text", required=True, default="1, 2, 3"),
        ToolField("vector_b", "Vector B", "text", default="4, 5, 6"),
    ],
)
def vector_operations(data: dict) -> dict:
    operation = choose(data.get("operation"), ["dot", "cross", "norm", "angle", "projection"], label="Operation", default="dot")
    a = np.array(numbers_input(data, "vector_a", min_items=1, max_items=3))
    if operation == "norm":
        return result(f"‖A‖ = {fmt(float(np.linalg.norm(a)), 6)}", formula="‖A‖ = √(Σaᵢ²)", data={"norm": float(np.linalg.norm(a))})
    b = np.array(numbers_input(data, "vector_b", min_items=1, max_items=3))
    require(len(a) == len(b), "Vectors must have the same dimension.")
    if operation == "dot":
        value = float(np.dot(a, b))
        return result(f"A · B = {fmt(value, 6)}", formula="A · B = Σaᵢbᵢ", data={"dot": value})
    if operation == "cross":
        require(len(a) == 3, "Cross product requires 3D vectors.")
        value = np.cross(a, b)
        return result(f"A × B = ({', '.join(fmt(float(v), 4) for v in value)})", formula="A × B = (a₂b₃−a₃b₂, a₃b₁−a₁b₃, a₁b₂−a₂b₁)", data={"cross": value.tolist()})
    if operation == "angle":
        norms = float(np.linalg.norm(a) * np.linalg.norm(b))
        require(norms > 0, "Vectors must be non-zero.")
        cosine = float(np.dot(a, b) / norms)
        cosine = max(-1.0, min(1.0, cosine))
        angle = math.degrees(math.acos(cosine))
        return result(f"Angle = {fmt(angle, 4)}° (cos θ = {fmt(cosine, 6)}).", formula="cos θ = (A·B)/(‖A‖‖B‖)", data={"angle_degrees": angle, "cosine": cosine})
    norm_b = float(np.dot(b, b))
    require(norm_b > 0, "Vector B must be non-zero for a projection.")
    scalar = float(np.dot(a, b) / norm_b)
    projection = a - (a - scalar * b) if False else scalar * b
    return result(
        f"proj_B(A) = ({', '.join(fmt(float(v), 4) for v in projection)}), scalar {fmt(scalar, 6)}.",
        formula="proj_B(A) = ((A·B)/(B·B))·B",
        data={"projection": projection.tolist(), "scalar": scalar},
    )


@register(
    "math-unit-converter",
    domain=DOMAIN,
    level="core",
    category="measurement",
    name="Unit Converter",
    description="Converts length, mass, time, area, volume, speed, and temperature units exactly.",
    fields=[
        ToolField("category", "Category", "select", required=True, default="length", options=[
            {"value": "length", "label": "Length"},
            {"value": "mass", "label": "Mass"},
            {"value": "time", "label": "Time"},
            {"value": "area", "label": "Area"},
            {"value": "volume", "label": "Volume"},
            {"value": "speed", "label": "Speed"},
            {"value": "temperature", "label": "Temperature"},
        ]),
        ToolField("value", "Value", "number", required=True, default=1),
        ToolField("from_unit", "From unit", "text", required=True, default="km"),
        ToolField("to_unit", "To unit", "text", required=True, default="m"),
    ],
)
def unit_converter(data: dict) -> dict:
    category = choose(data.get("category"), ["length", "mass", "time", "area", "volume", "speed", "temperature"], label="Category", default="length")
    value = number(data, "value", required=True)
    from_unit = text_input(data, "from_unit", required=True).lower()
    to_unit = text_input(data, "to_unit", required=True).lower()
    tables = {
        "length": {"m": 1, "km": 1000, "cm": 0.01, "mm": 0.001, "mi": 1609.344, "yd": 0.9144, "ft": 0.3048, "in": 0.0254},
        "mass": {"kg": 1, "g": 0.001, "mg": 1e-6, "lb": 0.45359237, "oz": 0.028349523125, "t": 1000},
        "time": {"s": 1, "min": 60, "h": 3600, "day": 86400, "week": 604800, "year": 31557600},
        "area": {"m2": 1, "km2": 1e6, "cm2": 1e-4, "ha": 10000, "acre": 4046.8564224, "ft2": 0.09290304},
        "volume": {"l": 1, "ml": 0.001, "m3": 1000, "gal": 3.785411784, "qt": 0.946352946, "cup": 0.2365882365},
        "speed": {"m/s": 1, "km/h": 1 / 3.6, "mph": 0.44704, "knot": 0.514444444},
    }
    if category == "temperature":
        allowed = {"c", "f", "k"}
        if from_unit not in allowed or to_unit not in allowed:
            raise ToolInputError("Temperature units are c, f, or k.")
        if from_unit == "c":
            celsius = value
        elif from_unit == "f":
            celsius = (value - 32) * 5 / 9
        else:
            celsius = value - 273.15
        if to_unit == "c":
            converted = celsius
        elif to_unit == "f":
            converted = celsius * 9 / 5 + 32
        else:
            converted = celsius + 273.15
        formula = "C = (F−32)·5/9; K = C + 273.15"
    else:
        factors = tables[category]
        if from_unit not in factors or to_unit not in factors:
            raise ToolInputError(f"Supported {category} units: {', '.join(sorted(factors))}.")
        converted = value * factors[from_unit] / factors[to_unit]
        formula = f"converted = value × ({fmt(factors[from_unit])} / {fmt(factors[to_unit])})"
    return result(
        f"{fmt(value)} {from_unit} = {fmt(converted, 8)} {to_unit}",
        formula=formula,
        data={"value": converted, "from": from_unit, "to": to_unit},
    )


# ---------------------------------------------------------------------------
# Advanced
# ---------------------------------------------------------------------------


@register(
    "math-quadratic-analyzer",
    domain=DOMAIN,
    level="advanced",
    category="algebra",
    name="Quadratic Analyzer",
    description="Reports discriminant, roots, vertex, axis of symmetry, and direction for ax²+bx+c.",
    fields=[
        ToolField("a", "a", "number", required=True, default=1),
        ToolField("b", "b", "number", required=True, default=-5),
        ToolField("c", "c", "number", required=True, default=6),
    ],
    has_visualization=True,
)
def quadratic_analyzer(data: dict) -> dict:
    a = number(data, "a", required=True)
    b = number(data, "b", required=True)
    c = number(data, "c", required=True)
    require(a != 0, "a cannot be zero for a quadratic.")
    discriminant = b ** 2 - 4 * a * c
    if discriminant > 0:
        roots = [(-b + math.sqrt(discriminant)) / (2 * a), (-b - math.sqrt(discriminant)) / (2 * a)]
        nature = "two distinct real roots"
    elif discriminant == 0:
        roots = [-b / (2 * a)]
        nature = "one repeated real root"
    else:
        real = -b / (2 * a)
        imaginary = math.sqrt(-discriminant) / (2 * abs(a))
        roots = [f"{fmt(real)} + {fmt(imaginary)}i", f"{fmt(real)} − {fmt(imaginary)}i"]
        nature = "two complex conjugate roots"
    vertex_x = -b / (2 * a)
    vertex_y = a * vertex_x ** 2 + b * vertex_x + c
    return result(
        f"Discriminant {fmt(discriminant)}; {nature}; vertex ({fmt(vertex_x)}, {fmt(vertex_y)}).",
        formula="x = (−b ± √(b²−4ac))/(2a); vertex x = −b/(2a)",
        table={
            "columns": ["Property", "Value"],
            "rows": [
                ["Discriminant", fmt(discriminant)],
                ["Roots", ", ".join(str(root) if isinstance(root, str) else fmt(root) for root in roots)],
                ["Vertex", f"({fmt(vertex_x)}, {fmt(vertex_y)})"],
                ["Axis of symmetry", f"x = {fmt(vertex_x)}"],
                ["Opens", "upward" if a > 0 else "downward"],
                ["y-intercept", fmt(c)],
            ],
        },
        data={"discriminant": discriminant, "roots": roots, "vertex": [vertex_x, vertex_y]},
        visualization={"type": "function", "series": [{"name": "Quadratic", "a": a, "b": b, "c": c}]},
    )


@register(
    "math-polynomial-roots",
    domain=DOMAIN,
    level="advanced",
    category="algebra",
    name="Polynomial Root Finder",
    description="Finds all real and complex roots of a polynomial from its coefficients.",
    fields=[
        ToolField("coefficients", "Coefficients (highest degree first)", "text", required=True, default="1, -6, 11, -6"),
        ToolField("variable", "Variable", "text", default="x"),
    ],
)
def polynomial_roots(data: dict) -> dict:
    coefficients = numbers_input(data, "coefficients", min_items=2, max_items=100)
    if abs(coefficients[0]) < 1e-12:
        raise ToolInputError("The leading coefficient cannot be zero.")
    roots = np.roots(coefficients)
    rows = []
    real_roots = []
    for root in roots:
        if abs(root.imag) < 1e-8:
            value = float(root.real)
            real_roots.append(value)
            rows.append([fmt(value, 8), "real"])
        else:
            rows.append([f"{fmt(float(root.real), 6)} + {fmt(float(root.imag), 6)}i", "complex"])
    degree = len(coefficients) - 1
    return result(
        f"Degree {degree} polynomial with {len(roots)} root(s); {len(real_roots)} real.",
        formula="Solve a_n x^n + … + a_1 x + a_0 = 0 using the companion-matrix eigenvalues.",
        table={"columns": ["Root", "Type"], "rows": rows},
        data={"roots": [complex(r) if abs(r.imag) >= 1e-8 else float(r.real) for r in roots], "real_roots": real_roots},
        assumptions=["Roots are numerical approximations; repeated roots may show small imaginary parts."],
    )


@register(
    "math-linear-programming",
    domain=DOMAIN,
    level="advanced",
    category="optimization",
    name="Two-Variable Linear Program",
    description="Solves a 2-variable linear program by enumerating feasible vertices of the constraint set.",
    fields=[
        ToolField("objective", "Objective (ax + by)", "text", required=True, default="3x + 2y"),
        ToolField("constraints", "Constraints", "code", required=True, rows=6, default="x + y <= 10\n2x + y <= 14\nx >= 0\ny >= 0"),
        ToolField("sense", "Optimization", "select", default="maximize", options=[{"value": "maximize", "label": "Maximize"}, {"value": "minimize", "label": "Minimize"}]),
    ],
)
def linear_programming(data: dict) -> dict:
    objective = _expression(text_input(data, "objective", required=True))
    x, y = sp.symbols("x y")
    if objective.free_symbols - {x, y}:
        raise ToolInputError("The objective may only use x and y.")
    sense = choose(data.get("sense"), ["maximize", "minimize"], label="Optimization", default="maximize")
    lines = [line.strip() for line in text_input(data, "constraints", required=True).splitlines() if line.strip()]
    if not lines:
        raise ToolInputError("Provide at least one constraint.")
    constraints: list[tuple[float, float, float]] = []
    for line in lines:
        match = re.match(r"^(.*?)(<=|>=|=)(.*)$", line)
        if not match:
            raise ToolInputError(f"Constraint '{line}' needs <=, >=, or =.")
        left_text, operator, right_text = match.groups()
        expression = sp.expand(_expression(left_text, label="constraint") - _expression(right_text, label="constraint"))
        poly = sp.Poly(expression, x, y)
        coefficients = poly.coeffs()
        if poly.total_degree() > 1:
            raise ToolInputError("Only linear constraints are supported.")
        a = float(poly.coeff_monomial(x))
        b = float(poly.coeff_monomial(y))
        c = float(-poly.coeff_monomial(1))
        if abs(a) < 1e-12 and abs(b) < 1e-12:
            raise ToolInputError(f"Constraint '{line}' has no x or y term.")
        if operator in {"<=", "="}:
            constraints.append((a, b, c))
        if operator in {">=", "="}:
            constraints.append((-a, -b, -c))
    vertices: list[tuple[float, float]] = []
    for i in range(len(constraints)):
        for j in range(i + 1, len(constraints)):
            a1, b1, c1 = constraints[i]
            a2, b2, c2 = constraints[j]
            determinant = a1 * b2 - a2 * b1
            if abs(determinant) < 1e-10:
                continue
            point_x = (c1 * b2 - c2 * b1) / determinant
            point_y = (a1 * c2 - a2 * c1) / determinant
            if all(a * point_x + b * point_y <= c + 1e-7 for a, b, c in constraints):
                vertices.append((point_x, point_y))
    if not vertices:
        return result("The feasible region is empty or unbounded without a vertex.", data={"feasible": False}, warnings=["No finite vertex was found."])
    unique = []
    for point in vertices:
        if not any(abs(point[0] - other[0]) < 1e-7 and abs(point[1] - other[1]) < 1e-7 for other in unique):
            unique.append(point)
    function = sp.lambdify((x, y), objective, "math")
    scored = [(float(function(px, py)), px, py) for px, py in unique]
    best = max(scored) if sense == "maximize" else min(scored)
    return result(
        f"{sense.title()} value {fmt(best[0], 6)} at x = {fmt(best[1], 6)}, y = {fmt(best[2], 6)}.",
        formula="For a linear objective over a polygonal feasible region, the optimum occurs at a vertex.",
        table={"columns": ["x", "y", "Objective"], "rows": [[fmt(px, 6), fmt(py, 6), fmt(value, 6)] for value, px, py in scored]},
        data={"optimum": best[0], "x": best[1], "y": best[2], "vertices": [list(point) for point in unique], "sense": sense},
        assumptions=["The solver enumerates vertices of the 2D feasible region; unbounded regions need manual review."],
    )


@register(
    "math-complex-numbers",
    domain=DOMAIN,
    level="advanced",
    category="complex",
    name="Complex Number Calculator",
    description="Adds, subtracts, multiplies, divides, or exponentiates complex numbers and reports polar form.",
    fields=[
        ToolField("a", "First complex number", "text", required=True, default="3+4i"),
        ToolField("b", "Second complex number", "text", default="1-2i"),
        ToolField("operation", "Operation", "select", default="multiply", options=[
            {"value": "add", "label": "Add"},
            {"value": "subtract", "label": "Subtract"},
            {"value": "multiply", "label": "Multiply"},
            {"value": "divide", "label": "Divide"},
            {"value": "power", "label": "A to the power B (real integer)"},
        ]),
    ],
)
def complex_numbers(data: dict) -> dict:
    a = _parse_complex(text_input(data, "a", required=True), label="First complex number")
    b = _parse_complex(text_input(data, "b", default="1-2i"), label="Second complex number")
    operation = choose(data.get("operation"), ["add", "subtract", "multiply", "divide", "power"], label="Operation", default="multiply")
    if operation == "add":
        value = a + b
    elif operation == "subtract":
        value = a - b
    elif operation == "multiply":
        value = a * b
    elif operation == "divide":
        if b == 0:
            raise ToolInputError("Cannot divide by zero.")
        value = a / b
    else:
        if abs(b.imag) > 1e-12 or abs(b.real - round(b.real)) > 1e-12:
            raise ToolInputError("Power mode needs a real integer exponent.")
        exponent = int(round(b.real))
        if abs(exponent) > 100:
            raise ToolInputError("Exponent is limited to ±100.")
        value = a ** exponent
    modulus = abs(value)
    angle = math.degrees(math.atan2(value.imag, value.real))
    return result(
        f"{a} {operation} {b} = {value.real:g}{value.imag:+g}i",
        formula="Polar form: r(cos θ + i sin θ), r = |z|, θ = atan2(Im, Re).",
        table={
            "columns": ["Form", "Value"],
            "rows": [
                ["Rectangular", f"{value.real:g}{value.imag:+g}i"],
                ["Modulus", fmt(modulus, 8)],
                ["Argument", f"{fmt(angle, 6)}°"],
                ["Polar", f"{fmt(modulus, 6)} ∠ {fmt(angle, 4)}°"],
            ],
        },
        data={"real": value.real, "imag": value.imag, "modulus": modulus, "argument_degrees": angle},
    )


@register(
    "math-series-sum",
    domain=DOMAIN,
    level="advanced",
    category="sequences",
    name="Series Sum",
    description="Sums finite arithmetic/geometric series or an infinite geometric series with convergence checks.",
    fields=[
        ToolField("type", "Series type", "select", default="arithmetic", options=[
            {"value": "arithmetic", "label": "Arithmetic"},
            {"value": "geometric", "label": "Geometric"},
        ]),
        ToolField("first", "First term", "number", required=True, default=2),
        ToolField("step", "Common difference / ratio", "number", required=True, default=3),
        ToolField("terms", "Number of terms (0 for infinite geometric)", "number", default=5, min=0, max=1000000),
    ],
)
def series_sum(data: dict) -> dict:
    series_type = choose(data.get("type"), ["arithmetic", "geometric"], label="Series type", default="arithmetic")
    first = number(data, "first", required=True)
    step = number(data, "step", required=True)
    terms = integer(data, "terms", default=5, min_value=0, max_value=1_000_000)
    if series_type == "arithmetic":
        require(terms > 0, "An arithmetic series needs at least one term.")
        total = terms / 2 * (2 * first + (terms - 1) * step)
        last = first + (terms - 1) * step
        formula = "Sₙ = n/2·(2a + (n−1)d)"
        note = f"Last term {fmt(last)}; sum {fmt(total)}."
    else:
        if terms == 0:
            if abs(step) >= 1:
                raise ToolInputError("An infinite geometric series converges only when |r| < 1.")
            total = first / (1 - step)
            formula = "S∞ = a/(1−r), |r| < 1"
            note = f"Infinite geometric series with ratio {fmt(step)}; sum {fmt(total)}."
        else:
            require(terms > 0, "Provide a positive number of terms or 0 for an infinite series.")
            total = first * (1 - step ** terms) / (1 - step) if abs(step - 1) > 1e-12 else first * terms
            formula = "Sₙ = a(1−rⁿ)/(1−r)"
            note = f"{terms} terms; sum {fmt(total)}."
    return result(note, formula=formula, data={"sum": total, "type": series_type})


@register(
    "math-binomial-theorem",
    domain=DOMAIN,
    level="advanced",
    category="algebra",
    name="Binomial Theorem",
    description="Expands (a+b)^n and lists every binomial coefficient.",
    fields=[
        ToolField("a", "Term a", "text", default="x"),
        ToolField("b", "Term b", "text", default="1"),
        ToolField("n", "Exponent n", "number", required=True, default=5, min=0, max=100),
    ],
)
def binomial_theorem(data: dict) -> dict:
    a = _expression(text_input(data, "a", default="x") or "x", label="term a")
    b = _expression(text_input(data, "b", default="1") or "1", label="term b")
    n = integer(data, "n", required=True, min_value=0, max_value=100)
    expanded = sp.expand((a + b) ** n)
    coefficients = [int(sp.binomial(n, k)) for k in range(n + 1)]
    return result(
        f"(a+b)^{n} = {_pretty(expanded)}",
        formula="(a+b)ⁿ = Σ C(n,k) aⁿ⁻ᵏ bᵏ",
        table={"columns": ["k", "C(n,k)"], "rows": [[k, value] for k, value in enumerate(coefficients)]},
        data={"expanded": _pretty(expanded), "coefficients": coefficients},
    )


@register(
    "math-permutation-combination",
    domain=DOMAIN,
    level="advanced",
    category="combinatorics",
    name="Permutations & Combinations",
    description="Computes nPr and nCr, optionally with repetition, and explains the counting rule.",
    fields=[
        ToolField("n", "n", "number", required=True, default=10, min=0, max=10000),
        ToolField("r", "r", "number", required=True, default=3, min=0, max=10000),
        ToolField("repetition", "Allow repetition", "boolean", default=False),
    ],
)
def permutation_combination(data: dict) -> dict:
    n = integer(data, "n", required=True, min_value=0, max_value=10000)
    r = integer(data, "r", required=True, min_value=0, max_value=10000)
    repetition = boolean(data, "repetition", default=False)
    if not repetition:
        require(r <= n, "r cannot exceed n without repetition.")
        permutations = math.perm(n, r)
        combinations = math.comb(n, r) if True else 0
        formula = "P(n,r) = n!/(n−r)!; C(n,r) = n!/(r!(n−r)!)"
    else:
        permutations = n ** r
        combinations = math.comb(n + r - 1, r) if n > 0 or r == 0 else 0
        formula = "With repetition: P = n^r; C = C(n+r−1, r)"
    return result(
        f"P({n},{r}) = {permutations}; C({n},{r}) = {combinations}.",
        formula=formula,
        data={"permutations": permutations, "combinations": combinations, "repetition": repetition},
        assumptions=["Combinations with repetition use the stars-and-bars identity."],
    )


@register(
    "math-conic-analyzer",
    domain=DOMAIN,
    level="advanced",
    category="geometry",
    name="Conic Section Analyzer",
    description="Classifies a general conic section and computes its center and key dimensions.",
    fields=[
        ToolField("A", "x² coefficient", "number", required=True, default=1),
        ToolField("B", "xy coefficient", "number", default=0),
        ToolField("C", "y² coefficient", "number", required=True, default=1),
        ToolField("D", "x coefficient", "number", default=0),
        ToolField("E", "y coefficient", "number", default=0),
        ToolField("F", "constant", "number", default=-25),
    ],
    has_visualization=True,
)
def conic_analyzer(data: dict) -> dict:
    A = number(data, "A", required=True)
    B = number(data, "B", default=0)
    C = number(data, "C", required=True)
    D = number(data, "D", default=0)
    E = number(data, "E", default=0)
    F = number(data, "F", default=0)
    discriminant = B ** 2 - 4 * A * C
    if abs(discriminant) < 1e-9:
        kind = "parabola" if (A == 0 or C == 0) else "ellipse/parabola boundary (circle-like)"
    elif discriminant < 0:
        kind = "ellipse" if abs(A - C) > 1e-9 or abs(B) > 1e-9 else "circle"
    else:
        kind = "hyperbola"
    center = None
    rows = [["Type", kind], ["Discriminant B²−4AC", fmt(discriminant)]]
    if abs(B) < 1e-9:
        if abs(A) > 1e-12 and abs(C) > 1e-12:
            h = -D / (2 * A)
            k = -E / (2 * C)
            constant = A * h ** 2 + C * k ** 2 - F
            center = (h, k)
            rows.extend([["Center", f"({fmt(h)}, {fmt(k)})"]])
            if abs(constant) > 1e-12:
                if kind in {"ellipse", "circle"} and constant / A > 0 and constant / C > 0:
                    rows.append(["Semi-axis x", fmt(math.sqrt(constant / A), 6)])
                    rows.append(["Semi-axis y", fmt(math.sqrt(constant / C), 6)])
                elif kind == "hyperbola":
                    rows.append(["Transverse axis", "x" if A * constant > 0 else "y"])
        else:
            vertex_x = -D / (2 * A) if abs(A) > 1e-12 else None
            vertex_y = -E / (2 * C) if abs(C) > 1e-12 else None
            if vertex_x is not None:
                rows.append(["Axis of symmetry", f"x = {fmt(vertex_x)}"])
            if vertex_y is not None:
                rows.append(["Axis of symmetry", f"y = {fmt(vertex_y)}"])
    else:
        rows.append(["Orientation", "Rotated conic; rotate axes to remove the xy term."])
    return result(
        f"Conic type: {kind}." + (f" Center ({fmt(center[0])}, {fmt(center[1])})." if center else ""),
        formula="Classify with Δ = B² − 4AC; complete the square to find the center.",
        table={"columns": ["Property", "Value"], "rows": rows},
        data={"type": kind, "discriminant": discriminant, "center": list(center) if center else None},
        assumptions=["Classification uses the standard conic discriminant; degenerate cases may need inspection."],
        visualization={"type": "conic", "a": A, "b": B, "c": C, "d": D, "e": E, "f": F},
    )


@register(
    "math-numerical-integration",
    domain=DOMAIN,
    level="advanced",
    category="calculus",
    name="Numerical Integration",
    description="Approximates a definite integral with the trapezoid, midpoint, or Simpson rule and reports error estimates.",
    fields=[
        ToolField("expression", "Integrand", "text", required=True, default="sin(x)"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("lower", "Lower bound", "number", required=True, default=0),
        ToolField("upper", "Upper bound", "number", required=True, default=3.141592653589793),
        ToolField("intervals", "Intervals n", "number", default=100, min=1, max=100000),
        ToolField("method", "Method", "select", default="simpson", options=[
            {"value": "trapezoid", "label": "Trapezoid"},
            {"value": "midpoint", "label": "Midpoint"},
            {"value": "simpson", "label": "Simpson (even n)"},
        ]),
    ],
)
def numerical_integration(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    lower = number(data, "lower", required=True)
    upper = number(data, "upper", required=True)
    intervals = integer(data, "intervals", default=100, min_value=1, max_value=100_000)
    method = choose(data.get("method"), ["trapezoid", "midpoint", "simpson"], label="Method", default="simpson")
    try:
        function = sp.lambdify(variable, expr, "numpy")
        if method == "simpson":
            if intervals % 2:
                intervals += 1
            x = np.linspace(lower, upper, intervals + 1)
            values = np.asarray(function(x), dtype=float)
            if values.shape == ():
                values = np.full_like(x, float(values))
            value = (upper - lower) / (3 * intervals) * (values[0] + values[-1] + 4 * values[1:-1:2].sum() + 2 * values[2:-1:2].sum())
            formula = "Simpson: (h/3)[f₀ + 4Σf_odd + 2Σf_even + fₙ]"
        elif method == "midpoint":
            x = np.linspace(lower, upper, intervals + 1)
            midpoints = (x[:-1] + x[1:]) / 2
            values = np.asarray(function(midpoints), dtype=float)
            if values.shape == ():
                values = np.full_like(midpoints, float(values))
            value = (upper - lower) / intervals * values.sum()
            formula = "Midpoint: h·Σf(xᵢ*"
        else:
            x = np.linspace(lower, upper, intervals + 1)
            values = np.asarray(function(x), dtype=float)
            if values.shape == ():
                values = np.full_like(x, float(values))
            value = (upper - lower) / (2 * intervals) * (values[0] + values[-1] + 2 * values[1:-1].sum())
            formula = "Trapezoid: (h/2)[f₀ + 2Σfᵢ + fₙ]"
        exact = None
        try:
            exact_value = sp.integrate(expr, (variable, lower, upper))
            exact = _numeric(exact_value)
        except Exception:
            exact = None
        error = abs(value - exact) if exact is not None else None
    except Exception as exc:
        raise ToolInputError(f"Could not evaluate the integrand numerically: {exc}") from exc
    return result(
        f"{method.title()} approximation = {fmt(float(value), 10)}" + (f"; exact {fmt(exact)}; error {fmt(error, 3)}" if error is not None else ""),
        formula=formula,
        data={"approximation": float(value), "exact": exact, "absolute_error": error, "intervals": intervals, "method": method},
        assumptions=["Numerical error shrinks as n grows but also depends on the function's smoothness."],
    )


@register(
    "math-newton-raphson",
    domain=DOMAIN,
    level="advanced",
    category="numerical",
    name="Newton-Raphson Root Finder",
    description="Finds a nearby root with Newton-Raphson iterations and reports convergence behavior.",
    fields=[
        ToolField("expression", "Function f(x)", "text", required=True, default="x^3 - 2*x - 5"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("initial", "Initial guess", "number", required=True, default=2),
        ToolField("tolerance", "Tolerance", "number", default=1e-9, min=1e-15),
        ToolField("max_iterations", "Maximum iterations", "number", default=50, min=1, max=200),
    ],
)
def newton_raphson(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    guess = number(data, "initial", required=True)
    tolerance = number(data, "tolerance", default=1e-9, min_value=1e-15)
    max_iterations = integer(data, "max_iterations", default=50, min_value=1, max_value=200)
    derivative_expr = sp.diff(expr, variable)
    function = sp.lambdify(variable, expr, "math")
    derivative = sp.lambdify(variable, derivative_expr, "math")
    steps = []
    current = guess
    converged = False
    for iteration in range(max_iterations):
        value = float(function(current))
        slope = float(derivative(current))
        if abs(slope) < 1e-14:
            steps.append(f"Iteration {iteration + 1}: derivative is nearly zero; stopping.")
            break
        next_value = current - value / slope
        steps.append(f"Iteration {iteration + 1}: x = {fmt(current, 10)}, f(x) = {fmt(value, 8)}, x_new = {fmt(next_value, 10)}")
        if abs(next_value - current) < tolerance:
            current = next_value
            converged = True
            break
        current = next_value
    return result(
        (f"Converged to x ≈ {fmt(current, 10)}" if converged else f"Did not converge within {max_iterations} iterations; last x ≈ {fmt(current, 8)}"),
        formula="x_(n+1) = x_n − f(x_n)/f′(x_n)",
        steps=steps,
        data={"root": current, "converged": converged, "iterations": len(steps), "tolerance": tolerance},
        assumptions=["Newton-Raphson can diverge or cycle depending on the initial guess and derivative behavior."],
    )


# ---------------------------------------------------------------------------
# Expert
# ---------------------------------------------------------------------------


@register(
    "math-symbolic-solver",
    domain=DOMAIN,
    level="expert",
    category="algebra",
    name="Symbolic Solver",
    description="Solves equations or equation systems symbolically for chosen variables, including parametric cases.",
    fields=[
        ToolField("equations", "Equations (one per line)", "code", required=True, rows=6, default="x^2 + y = 10\ny = 2*x"),
        ToolField("variables", "Variables (comma separated, optional)", "text", default=""),
    ],
)
def symbolic_solver(data: dict) -> dict:
    lines = [line.strip() for line in text_input(data, "equations", required=True).splitlines() if line.strip()]
    if not lines:
        raise ToolInputError("Provide at least one equation.")
    equations = [_equation(line) for line in lines[:10]]
    variables_raw = text_input(data, "variables", allow_empty=True)
    if variables_raw:
        variables = []
        for name in re.split(r"[,\s]+", variables_raw):
            if name:
                if not re.fullmatch(r"[a-zA-Z]\w{0,3}", name):
                    raise ToolInputError(f"Invalid variable name '{name}'.")
                variables.append(sp.Symbol(name))
    else:
        found: set[sp.Symbol] = set()
        for equation in equations:
            found.update(equation.free_symbols)
        variables = sorted(found, key=lambda symbol: symbol.name)
    if not variables:
        raise ToolInputError("No variables were found to solve for.")
    try:
        solutions = sp.solve(equations, variables, dict=True)
    except Exception as exc:
        raise ToolInputError(f"SymPy could not solve this system: {exc}") from exc
    if not solutions:
        return result("No closed-form solution was found.", data={"solutions": [], "equations": [_pretty(eq) for eq in equations]})
    rows = []
    for index, solution in enumerate(solutions[:10], start=1):
        rows.append([index, "; ".join(f"{var} = {_pretty(value)}" for var, value in solution.items())])
    return result(
        f"{len(solutions)} solution branch(es) found.",
        formula="Symbolic elimination and solving over the complex numbers.",
        table={"columns": ["#", "Solution"], "rows": rows},
        data={"solutions": [{str(k): _pretty(v) for k, v in solution.items()} for solution in solutions]},
        assumptions=["Parametric solutions may include free symbols that were not listed as solve variables."],
    )


@register(
    "math-matrix-eigen",
    domain=DOMAIN,
    level="expert",
    category="linear-algebra",
    name="Eigenvalue Analyzer",
    description="Computes eigenvalues, eigenvectors, determinant, and trace of a square matrix.",
    fields=[
        ToolField("matrix", "Square matrix", "code", required=True, rows=4, default="4, 1; 2, 3"),
        ToolField("numeric", "Force numeric approximation", "boolean", default=True),
    ],
)
def matrix_eigen(data: dict) -> dict:
    rows = _parse_matrix(text_input(data, "matrix", required=True), label="matrix")
    matrix = sp.Matrix(rows)
    require(matrix.rows == matrix.cols, "Eigenvalues require a square matrix.")
    use_numeric = boolean(data, "numeric", default=True)
    if use_numeric:
        values, vectors = np.linalg.eig(np.array(matrix.tolist(), dtype=float))
        rows_out = [[fmt(float(values[i]), 8), ", ".join(fmt(float(v), 6) for v in vectors[:, i])] for i in range(len(values))]
        return result(
            f"{len(values)} eigenvalue(s) computed numerically.",
            formula="Solve det(A − λI) = 0, then (A − λI)v = 0.",
            table={"columns": ["Eigenvalue", "Eigenvector"], "rows": rows_out},
            data={"eigenvalues": [complex(v) if abs(v.imag) > 1e-10 else float(v.real) for v in values], "determinant": float(np.linalg.det(np.array(matrix.tolist(), dtype=float))), "trace": float(np.trace(np.array(matrix.tolist(), dtype=float)))},
            assumptions=["Numeric eigenvectors are normalized to unit length."],
        )
    eigen = matrix.eigenvects()
    rows_out = [[_pretty(value), multiplicity, "; ".join(_pretty(v) for v in vectors)] for value, multiplicity, vectors in eigen]
    return result(
        f"{len(eigen)} distinct eigenvalue(s) computed symbolically.",
        formula="Solve det(A − λI) = 0, then (A − λI)v = 0.",
        table={"columns": ["Eigenvalue", "Multiplicity", "Eigenvectors"], "rows": rows_out},
        data={"determinant": _pretty(matrix.det()), "trace": _pretty(matrix.trace())},
    )


@register(
    "math-fourier-series",
    domain=DOMAIN,
    level="expert",
    category="advanced-calculus",
    name="Fourier Series",
    description="Computes Fourier coefficients numerically and evaluates the partial sum at a point.",
    fields=[
        ToolField("expression", "Function f(x)", "text", required=True, default="x"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("lower", "Interval start", "number", required=True, default=-3.141592653589793),
        ToolField("upper", "Interval end", "number", required=True, default=3.141592653589793),
        ToolField("terms", "Harmonics", "number", default=5, min=1, max=50),
        ToolField("at", "Evaluate partial sum at", "number", default=0),
    ],
)
def fourier_series(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    lower = number(data, "lower", required=True)
    upper = number(data, "upper", required=True)
    require(upper > lower, "The interval end must be greater than the start.")
    terms = integer(data, "terms", default=5, min_value=1, max_value=50)
    at = number(data, "at", default=0)
    try:
        function = sp.lambdify(variable, expr, "numpy")
        length = upper - lower
        a0 = 2 / length * float(scipy_integrate.quad(lambda t: float(function(t)), lower, upper)[0])
        coefficients = []
        partial = a0 / 2
        for n in range(1, terms + 1):
            an = 2 / length * float(scipy_integrate.quad(lambda t: float(function(t)) * math.cos(2 * math.pi * n * t / length), lower, upper)[0])
            bn = 2 / length * float(scipy_integrate.quad(lambda t: float(function(t)) * math.sin(2 * math.pi * n * t / length), lower, upper)[0])
            coefficients.append((n, an, bn))
            partial += an * math.cos(2 * math.pi * n * at / length) + bn * math.sin(2 * math.pi * n * at / length)
    except Exception as exc:
        raise ToolInputError(f"Could not compute the Fourier coefficients: {exc}") from exc
    return result(
        f"Fourier series with {terms} harmonic(s); partial sum at {fmt(at)} ≈ {fmt(partial, 8)}.",
        formula="f(x) ≈ a₀/2 + Σ[aₙcos(2πnx/L) + bₙsin(2πnx/L)]",
        table={"columns": ["n", "aₙ", "bₙ"], "rows": [["0", fmt(a0, 8), "—"]] + [[n, fmt(an, 8), fmt(bn, 8)] for n, an, bn in coefficients]},
        data={"a0": a0, "coefficients": [{"n": n, "an": an, "bn": bn} for n, an, bn in coefficients], "partial_sum": partial},
        assumptions=["Coefficients are computed by numerical quadrature on the supplied interval."],
    )


@register(
    "math-taylor-series",
    domain=DOMAIN,
    level="expert",
    category="advanced-calculus",
    name="Taylor Series",
    description="Expands a function around a point to a chosen order and reports the remainder estimate.",
    fields=[
        ToolField("expression", "Function", "text", required=True, default="sin(x)"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("point", "Center a", "number", default=0),
        ToolField("order", "Order", "number", default=6, min=0, max=20),
    ],
)
def taylor_series(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    point = number(data, "point", default=0)
    order = integer(data, "order", default=6, min_value=0, max_value=20)
    try:
        series = sp.series(expr, variable, point, order + 1).removeO()
        polynomial = sp.expand(series)
    except Exception as exc:
        raise ToolInputError(f"Could not build the Taylor series: {exc}") from exc
    terms = []
    for k in range(order + 1):
        coefficient = sp.diff(expr, variable, k).subs(variable, point) / sp.factorial(k)
        terms.append([k, _pretty(sp.simplify(coefficient)), _pretty(sp.simplify(sp.diff(expr, variable, k).subs(variable, point)))])
    return result(
        f"Degree-{order} Taylor polynomial: {_pretty(polynomial)}",
        formula="Σ f⁽ᵏ⁾(a)/k! · (x−a)ᵏ",
        table={"columns": ["k", "Coefficient", "f⁽ᵏ⁾(a)"], "rows": terms},
        data={"polynomial": _pretty(polynomial), "center": point, "order": order},
        assumptions=["The polynomial is a local approximation; accuracy away from the center is not guaranteed."],
    )


@register(
    "math-optimization",
    domain=DOMAIN,
    level="expert",
    category="optimization",
    name="Single-Variable Optimizer",
    description="Finds critical points and classifies local/global extrema on a closed interval.",
    fields=[
        ToolField("expression", "Function", "text", required=True, default="x^3 - 3*x^2 + 2"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("lower", "Interval start", "number", required=True, default=-2),
        ToolField("upper", "Interval end", "number", required=True, default=4),
    ],
    has_visualization=True,
)
def optimization(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    lower = number(data, "lower", required=True)
    upper = number(data, "upper", required=True)
    require(upper > lower, "The interval end must be greater than the start.")
    derivative_expr = sp.diff(expr, variable)
    second_derivative = sp.diff(derivative_expr, variable)
    try:
        critical = [float(sp.N(value)) for value in sp.solve(derivative_expr, variable) if sp.im(value) == 0]
    except Exception:
        critical = []
    candidates = [lower, upper] + [value for value in critical if lower <= value <= upper]
    function = sp.lambdify(variable, expr, "math")
    scored = sorted((float(function(value)), value) for value in candidates)
    rows = []
    for value, x_value in scored:
        try:
            curvature = float(second_derivative.subs(variable, x_value))
        except Exception:
            curvature = 0.0
        kind = "local minimum" if curvature > 1e-9 else "local maximum" if curvature < -1e-9 else "inflection/undetermined"
        if x_value in (lower, upper):
            kind += " (endpoint)"
        rows.append([fmt(x_value, 6), fmt(value, 8), kind])
    return result(
        f"Global minimum {fmt(scored[0][0], 8)} at x = {fmt(scored[0][1], 6)}; global maximum {fmt(scored[-1][0], 8)} at x = {fmt(scored[-1][1], 6)}.",
        formula="Evaluate f at critical points where f′(x)=0 and at interval endpoints.",
        table={"columns": ["x", "f(x)", "Classification"], "rows": rows},
        data={"minimum": {"x": scored[0][1], "value": scored[0][0]}, "maximum": {"x": scored[-1][1], "value": scored[-1][0]}, "critical_points": critical},
        assumptions=["Classification is limited to the supplied closed interval."],
    )


@register(
    "math-algebra-steps",
    domain=DOMAIN,
    level="expert",
    category="algebra",
    name="Step-by-Step Algebra",
    description="Solves a linear or quadratic equation and shows each algebraic transformation.",
    fields=[
        ToolField("equation", "Equation", "text", required=True, default="2*(x - 3) + 4 = 10"),
        ToolField("variable", "Variable", "text", default="x"),
    ],
)
def algebra_steps(data: dict) -> dict:
    equation = _equation(text_input(data, "equation", required=True))
    variable = _symbol(data)
    left, right = equation.lhs, equation.rhs
    steps = [f"Start: {_pretty(left)} = {_pretty(right)}"]
    combined = sp.expand(left - right)
    steps.append(f"Move everything to one side: {_pretty(combined)} = 0")
    polynomial = sp.Poly(combined, variable) if combined.is_polynomial(variable) else None
    degree = polynomial.degree() if polynomial is not None else None
    if degree == 1:
        a = polynomial.coeff_monomial(variable)
        b = polynomial.coeff_monomial(1)
        steps.append(f"Isolate the variable term: {_pretty(a)}·{variable} = {_pretty(-b)}")
        steps.append(f"Divide both sides by {_pretty(a)}: {variable} = {_pretty(sp.simplify(-b / a))}")
    elif degree == 2:
        a = polynomial.coeff_monomial(variable ** 2)
        b = polynomial.coeff_monomial(variable)
        c = polynomial.coeff_monomial(1)
        steps.append(f"Identify a = {_pretty(a)}, b = {_pretty(b)}, c = {_pretty(c)}")
        steps.append(f"Discriminant: b² − 4ac = {_pretty(sp.simplify(b ** 2 - 4 * a * c))}")
        steps.append("Apply the quadratic formula.")
    else:
        steps.append("Apply symbolic solving to the simplified equation.")
    solutions = sp.solve(equation, variable)
    steps.append("Solutions: " + ", ".join(f"{variable} = {_pretty(value)}" for value in solutions))
    return result(
        f"{len(solutions)} solution(s) found with {len(steps)} step(s).",
        table={"columns": ["Step", "Expression"], "rows": [[i + 1, text] for i, text in enumerate(steps)]},
        data={"solutions": [_pretty(value) for value in solutions], "degree": degree},
        assumptions=["Steps show a conventional solution path, not a formal proof of equivalence at every transformation."],
    )


@register(
    "math-number-theory",
    domain=DOMAIN,
    level="expert",
    category="number-theory",
    name="Number Theory Toolkit",
    description="Computes modular inverses, Euler's totient, fast modular exponentiation, or factorials.",
    fields=[
        ToolField("operation", "Operation", "select", required=True, default="mod_inverse", options=[
            {"value": "mod_inverse", "label": "Modular inverse"},
            {"value": "phi", "label": "Euler totient φ(n)"},
            {"value": "mod_pow", "label": "Modular exponentiation"},
            {"value": "factorial", "label": "Factorial"},
            {"value": "divisors", "label": "Divisor list"},
        ]),
        ToolField("a", "a / n", "number", required=True, default=3),
        ToolField("b", "b (modulus or exponent)", "number", default=11),
        ToolField("m", "m (modulus)", "number", default=11),
    ],
)
def number_theory(data: dict) -> dict:
    operation = choose(data.get("operation"), ["mod_inverse", "phi", "mod_pow", "factorial", "divisors"], label="Operation", default="mod_inverse")
    a = integer(data, "a", required=True, min_value=0)
    b = integer(data, "b", default=11, min_value=0)
    m = integer(data, "m", default=11, min_value=1)
    if operation == "mod_inverse":
        require(math.gcd(a, m) == 1, "A modular inverse exists only when gcd(a, m) = 1.")
        value = pow(a, -1, m)
        summary = f"{a}⁻¹ mod {m} = {value}."
        formula = "a·a⁻¹ ≡ 1 (mod m)"
    elif operation == "phi":
        value = int(sp.totient(a))
        summary = f"φ({a}) = {value}."
        formula="φ(n) = n·Π(1 − 1/p) over distinct prime factors p of n."
    elif operation == "mod_pow":
        value = pow(a, b, m)
        summary = f"{a}^{b} mod {m} = {value}."
        formula = "Repeated squaring modulo m."
    elif operation == "factorial":
        require(a <= 1000, "Factorial is limited to n ≤ 1000.")
        value = math.factorial(a)
        summary = f"{a}! = {value}."
        formula = "n! = 1·2·…·n"
    else:
        require(a > 0, "Divisor lists need a positive integer.")
        value = sp.divisors(a)
        summary = f"{a} has {len(value)} divisor(s)."
        formula = "Enumerate integers d with a mod d = 0."
    return result(
        summary,
        formula=formula,
        data={"result": value if not isinstance(value, list) else [int(v) for v in value]},
    )


@register(
    "math-graph-plotter",
    domain=DOMAIN,
    level="expert",
    category="visualization",
    name="Function Grapher",
    description="Samples a function over an interval, finds approximate roots/extrema, and returns plot-ready points.",
    fields=[
        ToolField("expression", "Function f(x)", "text", required=True, default="x^3 - 3*x"),
        ToolField("variable", "Variable", "text", default="x"),
        ToolField("x_min", "x minimum", "number", required=True, default=-3),
        ToolField("x_max", "x maximum", "number", required=True, default=3),
        ToolField("samples", "Samples", "number", default=200, min=10, max=5000),
    ],
    has_visualization=True,
)
def graph_plotter(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    variable = _symbol(data)
    x_min = number(data, "x_min", required=True)
    x_max = number(data, "x_max", required=True)
    require(x_max > x_min, "x_max must be greater than x_min.")
    samples = integer(data, "samples", default=200, min_value=10, max_value=5000)
    try:
        function = sp.lambdify(variable, expr, "numpy")
        xs = np.linspace(x_min, x_max, samples)
        ys = np.asarray(function(xs), dtype=float)
        if ys.shape == ():
            ys = np.full_like(xs, float(ys))
    except Exception as exc:
        raise ToolInputError(f"Could not sample the function: {exc}") from exc
    finite = np.isfinite(ys)
    roots = []
    for i in range(len(xs) - 1):
        if finite[i] and finite[i + 1] and ys[i] == 0:
            roots.append(float(xs[i]))
        elif finite[i] and finite[i + 1] and ys[i] * ys[i + 1] < 0:
            roots.append(float(xs[i] - ys[i] * (xs[i + 1] - xs[i]) / (ys[i + 1] - ys[i])))
    extrema = []
    for i in range(1, len(ys) - 1):
        if finite[i - 1] and finite[i] and finite[i + 1]:
            if ys[i - 1] < ys[i] > ys[i + 1] or ys[i - 1] > ys[i] < ys[i + 1]:
                extrema.append([float(xs[i]), float(ys[i])])
    return result(
        f"Sampled {int(finite.sum())} finite point(s); {len(roots)} approximate root(s); {len(extrema)} approximate extremum/extrema.",
        formula="Evaluate f at evenly spaced x values and inspect sign changes and local turning points.",
        table={"columns": ["x", "f(x)"], "rows": [[fmt(float(xs[i]), 4), fmt(float(ys[i]), 6)] for i in np.linspace(0, samples - 1, min(20, samples)).astype(int)]},
        data={"x": xs.tolist(), "y": [None if not math.isfinite(float(v)) else float(v) for v in ys], "roots": roots[:20], "extrema": extrema[:20]},
        assumptions=["Roots and extrema are sampled approximations; narrow features between samples can be missed."],
        visualization={"type": "line", "series": [{"name": _pretty(expr), "x": xs.tolist(), "y": [None if not math.isfinite(float(v)) else float(v) for v in ys]}]},
    )


@register(
    "math-multivariable-calculus",
    domain=DOMAIN,
    level="expert",
    category="advanced-calculus",
    name="Multivariable Calculus",
    description="Computes gradient, Hessian, directional derivative, and critical-point classification at a point.",
    fields=[
        ToolField("expression", "f(x, y)", "text", required=True, default="x^2 + 3*y^2 - 2*x*y + x"),
        ToolField("x_value", "x", "number", required=True, default=1),
        ToolField("y_value", "y", "number", required=True, default=1),
        ToolField("direction", "Direction vector (optional)", "text", default="1, 1"),
    ],
)
def multivariable_calculus(data: dict) -> dict:
    expr = _expression(text_input(data, "expression", required=True))
    x, y = sp.symbols("x y")
    if expr.free_symbols - {x, y}:
        raise ToolInputError("Use only x and y as variables.")
    x_value = number(data, "x_value", required=True)
    y_value = number(data, "y_value", required=True)
    gradient = [sp.diff(expr, x), sp.diff(expr, y)]
    hessian = sp.Matrix([[sp.diff(expr, x, 2), sp.diff(expr, x, y)], [sp.diff(expr, y, x), sp.diff(expr, y, 2)]])
    values = {"x": x_value, "y": y_value}
    gradient_values = [_numeric(gradient[0].subs(values)), _numeric(gradient[1].subs(values))]
    hessian_values = hessian.subs(values)
    determinant = _numeric(hessian_values.det())
    trace = _numeric(hessian_values.trace())
    if determinant is None:
        classification = "unknown"
    elif determinant > 0 and trace is not None and trace > 0:
        classification = "local minimum"
    elif determinant > 0 and trace is not None and trace < 0:
        classification = "local maximum"
    elif determinant < 0:
        classification = "saddle point"
    else:
        classification = "degenerate (test inconclusive)"
    directional = None
    direction_raw = text_input(data, "direction", allow_empty=True)
    if direction_raw:
        components = numbers_input(data, "direction", min_items=2, max_items=2)
        magnitude = math.hypot(*components)
        require(magnitude > 0, "Direction vector must be non-zero.")
        directional = (gradient_values[0] or 0) * components[0] / magnitude + (gradient_values[1] or 0) * components[1] / magnitude
    return result(
        f"Gradient at ({fmt(x_value)}, {fmt(y_value)}) = ({fmt(gradient_values[0])}, {fmt(gradient_values[1])}); point is a {classification}.",
        formula="∇f = (∂f/∂x, ∂f/∂y); D = f_xx·f_yy − (f_xy)²; second-derivative test.",
        table={
            "columns": ["Quantity", "Value"],
            "rows": [
                ["∂f/∂x", _pretty(gradient[0])],
                ["∂f/∂y", _pretty(gradient[1])],
                ["Gradient at point", f"({fmt(gradient_values[0])}, {fmt(gradient_values[1])})"],
                ["Hessian determinant", fmt(determinant)],
                ["Hessian trace", fmt(trace)],
                ["Classification", classification],
                ["Directional derivative", fmt(directional) if directional is not None else "—"],
            ],
        },
        data={"gradient": gradient_values, "hessian_determinant": determinant, "hessian_trace": trace, "classification": classification, "directional_derivative": directional},
        assumptions=["The second-derivative test is inconclusive when the Hessian determinant is zero."],
    )


@register(
    "math-problem-solver",
    domain=DOMAIN,
    level="expert",
    category="workflow",
    name="Mathematics Problem Solver",
    description="Solves a selected word-problem type and shows the plan, computation, and answer with units.",
    fields=[
        ToolField("problem", "Problem type", "select", required=True, default="linear", options=[
            {"value": "linear", "label": "Linear equation"},
            {"value": "quadratic", "label": "Quadratic equation"},
            {"value": "percentage", "label": "Percentage"},
            {"value": "average", "label": "Average"},
            {"value": "proportion", "label": "Proportion"},
        ]),
        ToolField("expression", "Expression / equation (if relevant)", "text", default="2*x + 5 = 17"),
        ToolField("values", "Values (comma separated)", "text", default="80, 90, 85"),
        ToolField("a", "Value a", "number", default=80),
        ToolField("b", "Value b / percent", "number", default=25),
    ],
)
def mathematics_problem_solver(data: dict) -> dict:
    problem = choose(data.get("problem"), ["linear", "quadratic", "percentage", "average", "proportion"], label="Problem type", default="linear")
    if problem == "linear":
        equation = _equation(text_input(data, "expression", default="2*x + 5 = 17") or "2*x + 5 = 17")
        variable = sorted(equation.free_symbols, key=lambda s: s.name)[0] if equation.free_symbols else sp.Symbol("x")
        solutions = sp.solve(equation, variable)
        steps = [
            f"1. Read the equation: {_pretty(equation)}.",
            "2. Simplify each side.",
            f"3. Isolate {variable}.",
            f"4. Check the solution in the original equation.",
        ]
        return result(
            f"{variable} = " + ", ".join(_pretty(value) for value in solutions),
            steps=steps,
            data={"solutions": [_pretty(value) for value in solutions]},
        )
    if problem == "quadratic":
        equation = _equation(text_input(data, "expression", default="x^2 - 5*x + 6 = 0") or "x^2 - 5*x + 6 = 0")
        variable = sorted(equation.free_symbols, key=lambda s: s.name)[0] if equation.free_symbols else sp.Symbol("x")
        solutions = sp.solve(equation, variable)
        steps = [
            f"1. Write in standard form: {_pretty(sp.expand(equation.lhs - equation.rhs))} = 0.",
            "2. Identify a, b, and c.",
            "3. Compute the discriminant b² − 4ac.",
            "4. Apply the quadratic formula and simplify.",
        ]
        return result(
            f"Solutions: " + ", ".join(f"{variable} = {_pretty(value)}" for value in solutions),
            steps=steps,
            data={"solutions": [_pretty(value) for value in solutions]},
        )
    if problem == "percentage":
        a = number(data, "a", default=80)
        b = number(data, "b", default=25)
        value = a / 100 * b
        return result(
            f"{fmt(a)}% of {fmt(b)} = {fmt(value)}.",
            steps=[f"1. Convert {fmt(a)}% to a decimal: {fmt(a / 100)}.", f"2. Multiply by {fmt(b)}.", f"3. Result: {fmt(value)}."],
            formula="part = (percent/100) × whole",
            data={"value": value},
        )
    if problem == "average":
        values = numbers_input(data, "values", min_items=1)
        mean = sum(values) / len(values)
        return result(
            f"Average = {fmt(mean, 8)}.",
            steps=[f"1. Add the values: {fmt(sum(values))}.", f"2. Divide by {len(values)}.", f"3. Result: {fmt(mean, 8)}."],
            formula="mean = Σx / n",
            data={"mean": mean, "sum": sum(values), "n": len(values)},
        )
    a = number(data, "a", default=80)
    b = number(data, "b", default=25)
    require(b != 0, "The second value cannot be zero in a proportion.")
    ratio = a / b
    return result(
        f"Ratio a:b = {fmt(ratio, 8)} (or {fmt(a)}:{fmt(b)}).",
        steps=[f"1. Set up the ratio {fmt(a)}/{fmt(b)}.", f"2. Divide: {fmt(ratio, 8)}.", "3. Simplify or scale as needed."],
        formula="ratio = a / b",
        data={"ratio": ratio},
    )
