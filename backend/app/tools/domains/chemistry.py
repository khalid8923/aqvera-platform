"""Chemistry tools (40).

Formula parsing, stoichiometry, equilibrium, kinetics, electrochemistry, and
structural/spectroscopic calculations. Numerical answers come from explicit
chemistry equations, not from a language model. Simplified models (for example
VSEPR and crystal-field estimates) are labelled in the output.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Optional

import numpy as np
import sympy as sp
from scipy import constants as const
from scipy import optimize

from app.tools.helpers import (
    choose,
    fmt,
    integer,
    number,
    numbers_input,
    pct,
    require,
    result,
    text_input,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "chemistry"
R_GAS = 8.314462618
FARADAY = 96485.33212
AVOGADRO = 6.02214076e23
KW = 1e-14
STP_PRESSURE = 101325.0
STP_TEMPERATURE = 273.15

_ELEMENT_DATA = """
H 1.008
He 4.0026
Li 6.94
Be 9.0122
B 10.81
C 12.011
N 14.007
O 15.999
F 18.998
Ne 20.180
Na 22.990
Mg 24.305
Al 26.982
Si 28.085
P 30.974
S 32.06
Cl 35.45
Ar 39.948
K 39.098
Ca 40.078
Sc 44.956
Ti 47.867
V 50.942
Cr 51.996
Mn 54.938
Fe 55.845
Co 58.933
Ni 58.693
Cu 63.546
Zn 65.38
Ga 69.723
Ge 72.630
As 74.922
Se 78.971
Br 79.904
Kr 83.798
Rb 85.468
Sr 87.62
Y 88.906
Zr 91.224
Nb 92.906
Mo 95.95
Tc 98
Ru 101.07
Rh 102.91
Pd 106.42
Ag 107.87
Cd 112.41
In 114.82
Sn 118.71
Sb 121.76
Te 127.60
I 126.90
Xe 131.29
Cs 132.91
Ba 137.33
La 138.91
Ce 140.12
Pr 140.91
Nd 144.24
Pm 145
Sm 150.36
Eu 151.96
Gd 157.25
Tb 158.93
Dy 162.50
Ho 164.93
Er 167.26
Tm 168.93
Yb 173.05
Lu 174.97
Hf 178.49
Ta 180.95
W 183.84
Re 186.21
Os 190.23
Ir 192.22
Pt 195.08
Au 196.97
Hg 200.59
Tl 204.38
Pb 207.2
Bi 208.98
Po 209
At 210
Rn 222
Fr 223
Ra 226
Ac 227
Th 232.04
Pa 231.04
U 238.03
Np 237
Pu 244
Am 243
Cm 247
Bk 247
Cf 251
Es 252
Fm 257
Md 258
No 259
Lr 266
Rf 267
Db 268
Sg 269
Bh 270
Hs 269
Mt 278
Ds 281
Rg 282
Cn 285
Nh 286
Fl 289
Mc 290
Lv 293
Ts 294
Og 294
"""

ELEMENTS: dict[str, dict[str, Any]] = {}
for _index, _line in enumerate(_ELEMENT_DATA.strip().splitlines(), start=1):
    _symbol, _mass = _line.split()
    ELEMENTS[_symbol] = {"z": _index, "mass": float(_mass)}

ORBITALS = [
    ("1s", 2), ("2s", 2), ("2p", 6), ("3s", 2), ("3p", 6), ("4s", 2),
    ("3d", 10), ("4p", 6), ("5s", 2), ("4d", 10), ("5p", 6), ("6s", 2),
    ("4f", 14), ("5d", 10), ("6p", 6), ("7s", 2), ("5f", 14), ("6d", 10),
    ("7p", 6),
]


def _read_multiplier(text: str, index: int) -> tuple[int, int]:
    start = index
    while index < len(text) and text[index].isdigit():
        index += 1
    if start == index:
        return 1, index
    value = int(text[start:index])
    if value <= 0:
        raise ToolInputError("Subscript counts must be positive.")
    return value, index


def _parse_sequence(text: str, index: int, closing: bool) -> tuple[Counter[str], int]:
    counts: Counter[str] = Counter()
    while index < len(text):
        char = text[index]
        if char == "(":
            inner, index = _parse_sequence(text, index + 1, True)
            multiplier, index = _read_multiplier(text, index)
            for symbol, value in inner.items():
                counts[symbol] += value * multiplier
        elif char == ")":
            if not closing:
                raise ToolInputError("Unmatched ')' in formula.")
            return counts, index + 1
        elif char.isupper():
            start = index
            index += 1
            while index < len(text) and text[index].islower():
                index += 1
            symbol = text[start:index]
            if symbol not in ELEMENTS:
                raise ToolInputError(f"Unknown element symbol: {symbol}")
            multiplier, index = _read_multiplier(text, index)
            counts[symbol] += multiplier
        else:
            raise ToolInputError(f"Unexpected character in formula: {char!r}")
    if closing:
        raise ToolInputError("Missing ')' in formula.")
    return counts, index


def parse_formula(formula: str) -> Counter[str]:
    text = str(formula).strip().replace(" ", "")
    if not text:
        raise ToolInputError("Provide a chemical formula.")
    total: Counter[str] = Counter()
    for part in re.split(r"[·.]", text):
        if not part:
            continue
        multiplier = 1
        match = re.match(r"^(\d+)(.+)$", part)
        if match:
            multiplier = int(match.group(1))
            part = match.group(2)
        counts, _ = _parse_sequence(part, 0, False)
        for symbol, value in counts.items():
            total[symbol] += value * multiplier
    return total


def molar_mass_of(counts: Counter[str]) -> float:
    return sum(ELEMENTS[symbol]["mass"] * count for symbol, count in counts.items())


def format_formula(counts: Counter[str]) -> str:
    return "".join(
        f"{symbol}{count if count > 1 else ''}" for symbol, count in counts.items()
    )


def parse_equation(equation: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    text = str(equation).strip()
    for token in ("→", "⇌", "<=>", "=>"):
        text = text.replace(token, "->")
    parts = re.split(r"->|=|⇌|→", text)
    if len(parts) != 2:
        raise ToolInputError("Use one reaction arrow, for example 'H2 + O2 -> H2O'.")
    sides: list[list[dict[str, Any]]] = []
    for side in parts:
        species: list[dict[str, Any]] = []
        for term in side.split("+"):
            term = term.strip()
            if not term:
                continue
            match = re.match(r"^(\d*)\s*(.+)$", term)
            coefficient = int(match.group(1)) if match.group(1) else 1
            formula = match.group(2).strip()
            counts = parse_formula(formula)
            species.append(
                {
                    "coefficient": coefficient,
                    "formula": formula,
                    "counts": counts,
                }
            )
        if not species:
            raise ToolInputError("Each side of the equation needs at least one species.")
        sides.append(species)
    return sides[0], sides[1]


def balance_species(
    reactants: list[dict[str, Any]], products: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    elements = sorted(
        {
            symbol
            for species in reactants + products
            for symbol in species["counts"]
        }
    )
    rows = [
        [species["counts"].get(element, 0) for species in reactants]
        + [-species["counts"].get(element, 0) for species in products]
        for element in elements
    ]
    matrix = sp.Matrix(rows)
    nullspace = matrix.nullspace()
    if not nullspace:
        raise ToolInputError("The equation cannot be balanced with positive coefficients.")
    if len(nullspace) > 1:
        raise ToolInputError("The equation is underdetermined; add more product species.")
    vector = nullspace[0]
    denominators = [sp.denom(value) for value in vector]
    multiplier = sp.ilcm(*[int(value) for value in denominators])
    coefficients = [int(round(float(sp.N(value * multiplier)))) for value in vector]
    divisor = 0
    for coefficient in coefficients:
        divisor = math.gcd(divisor, abs(coefficient))
    if divisor > 1:
        coefficients = [coefficient // divisor for coefficient in coefficients]
    if any(coefficient <= 0 for coefficient in coefficients):
        coefficients = [-coefficient for coefficient in coefficients]
    if any(coefficient <= 0 for coefficient in coefficients):
        raise ToolInputError("The balanced equation requires coefficients that are not positive.")
    balanced = []
    for species, coefficient in zip(reactants + products, coefficients):
        balanced.append({**species, "coefficient": coefficient})
    return balanced


def _equation_text(balanced: list[dict[str, Any]], reactant_count: int) -> str:
    left = " + ".join(
        f"{species['coefficient']} {species['formula']}"
        for species in balanced[:reactant_count]
    )
    right = " + ".join(
        f"{species['coefficient']} {species['formula']}"
        for species in balanced[reactant_count:]
    )
    return f"{left} -> {right}"


def _amount_in_moles(data: dict, key: str, formula: str, mode: str) -> float:
    amount = number(data, key, required=True, min_value=0)
    if mode == "mass":
        mass = molar_mass_of(parse_formula(formula))
        return amount / mass
    return amount


@register(
    "chem-molar-mass",
    domain=DOMAIN,
    level="core",
    category="formula",
    name="Molar Mass & Composition",
    description="Parses a chemical formula and computes molar mass and mass percent composition.",
    fields=[ToolField("formula", "Chemical formula", "text", required=True, default="C6H12O6", placeholder="e.g. Ca(OH)2")],
)
def molar_mass(data: dict) -> dict:
    formula = text_input(data, "formula", required=True)
    counts = parse_formula(formula)
    molar = molar_mass_of(counts)
    rows = []
    for symbol, count in counts.most_common():
        mass = ELEMENTS[symbol]["mass"] * count
        rows.append([symbol, count, fmt(ELEMENTS[symbol]["mass"], 4), fmt(mass, 4), pct(mass / molar)])
    return result(
        f"Molar mass of {formula} = {fmt(molar, 4)} g/mol.",
        formula="M = Σ nᵢ·Aᵢ",
        table={"columns": ["Element", "Atoms", "Atomic mass", "Mass (g/mol)", "Mass %"], "rows": rows},
        data={"molar_mass": molar, "composition": {symbol: ELEMENTS[symbol]["mass"] * count for symbol, count in counts.items()}},
        assumptions=["Standard atomic weights are used; isotopic composition is not specified."],
    )


@register(
    "chem-percent-composition",
    domain=DOMAIN,
    level="core",
    category="formula",
    name="Percent Composition",
    description="Computes the mass percentage of one element or every element in a formula.",
    fields=[
        ToolField("formula", "Chemical formula", "text", required=True, default="CaCO3"),
        ToolField("element", "Element symbol (blank = all)", "text", default=""),
    ],
)
def percent_composition(data: dict) -> dict:
    formula = text_input(data, "formula", required=True)
    counts = parse_formula(formula)
    molar = molar_mass_of(counts)
    target = text_input(data, "element", default="").strip()
    if target:
        if target not in counts:
            raise ToolInputError(f"{target} is not present in {formula}.")
        mass = ELEMENTS[target]["mass"] * counts[target]
        return result(
            f"{target} is {pct(mass / molar)} of {formula} by mass.",
            formula="mass % = (n·A_element / M_formula) × 100",
            data={"element": target, "mass_percent": mass / molar, "element_mass": mass, "molar_mass": molar},
        )
    rows = [[symbol, count, fmt(ELEMENTS[symbol]["mass"] * count, 4), pct(ELEMENTS[symbol]["mass"] * count / molar)] for symbol, count in counts.items()]
    return result(
        f"Mass composition of {formula} (M = {fmt(molar, 4)} g/mol).",
        formula="mass % = (nᵢAᵢ / M) × 100",
        table={"columns": ["Element", "Atoms", "Mass (g/mol)", "Mass %"], "rows": rows},
        data={"molar_mass": molar, "percentages": {row[0]: row[3] for row in rows}},
    )


@register(
    "chem-mole-converter",
    domain=DOMAIN,
    level="core",
    category="formula",
    name="Mole Converter",
    description="Converts among mass, moles, and number of particles for a chemical formula.",
    fields=[
        ToolField("formula", "Chemical formula", "text", required=True, default="H2O"),
        ToolField("mode", "Known quantity", "select", default="mass", options=[
            {"value": "mass", "label": "Mass (g)"},
            {"value": "moles", "label": "Moles (mol)"},
            {"value": "particles", "label": "Number of particles"},
        ]),
        ToolField("value", "Value", "number", required=True, default=18, min=0),
    ],
)
def mole_converter(data: dict) -> dict:
    formula = text_input(data, "formula", required=True)
    mode = choose(data.get("mode"), ["mass", "moles", "particles"], label="Mode", default="mass")
    value = number(data, "value", required=True, min_value=0)
    molar = molar_mass_of(parse_formula(formula))
    if mode == "mass":
        moles = value / molar
    elif mode == "moles":
        moles = value
    else:
        moles = value / AVOGADRO
    mass = moles * molar
    particles = moles * AVOGADRO
    return result(
        f"{fmt(mass, 6)} g = {fmt(moles, 6)} mol = {fmt(particles, 6)} particles of {formula}.",
        formula="n = m/M = N/N_A",
        table={"columns": ["Quantity", "Value"], "rows": [["Mass (g)", fmt(mass, 6)], ["Moles (mol)", fmt(moles, 6)], ["Particles", fmt(particles, 6)], ["Molar mass (g/mol)", fmt(molar, 6)]]},
        data={"mass": mass, "moles": moles, "particles": particles, "molar_mass": molar},
    )


@register(
    "chem-stoichiometry",
    domain=DOMAIN,
    level="core",
    category="stoichiometry",
    name="Reaction Stoichiometry",
    description="Balances an equation and converts a known mass or mole amount into every species amount.",
    fields=[
        ToolField("equation", "Unbalanced equation", "text", required=True, default="H2 + O2 -> H2O", placeholder="e.g. Fe + O2 -> Fe2O3"),
        ToolField("known_formula", "Known species formula", "text", required=True, default="H2"),
        ToolField("known_amount", "Known amount", "number", required=True, default=4, min=0),
        ToolField("amount_mode", "Amount unit", "select", default="mass", options=[{"value": "mass", "label": "Mass (g)"}, {"value": "moles", "label": "Moles (mol)"}]),
    ],
)
def stoichiometry(data: dict) -> dict:
    equation = text_input(data, "equation", required=True)
    known_formula = text_input(data, "known_formula", required=True)
    mode = choose(data.get("amount_mode"), ["mass", "moles"], label="Amount unit", default="mass")
    reactants, products = parse_equation(equation)
    balanced = balance_species(reactants, products)
    formulas = [species["formula"] for species in balanced]
    if known_formula not in formulas:
        raise ToolInputError(f"{known_formula} does not appear in the equation.")
    known_index = formulas.index(known_formula)
    known_species = balanced[known_index]
    known_moles = _amount_in_moles(data, "known_amount", known_formula, mode)
    ratio = known_moles / known_species["coefficient"]
    rows = []
    amounts: dict[str, float] = {}
    for species in balanced:
        moles = ratio * species["coefficient"]
        molar = molar_mass_of(species["counts"])
        amounts[species["formula"]] = moles
        rows.append([species["formula"], species["coefficient"], fmt(moles, 6), fmt(moles * molar, 6)])
    return result(
        f"Balanced: {_equation_text(balanced, len(reactants))}. {known_formula} limits the scale; all species scale by {fmt(ratio, 6)}.",
        formula="n_target = (coefficient_target / coefficient_known) × n_known",
        steps=[
            f"Balance the equation: {_equation_text(balanced, len(reactants))}.",
            f"Known: {fmt(known_moles, 6)} mol {known_formula}.",
            f"Scale factor: {fmt(ratio, 6)} mol per coefficient unit.",
        ],
        table={"columns": ["Species", "Coefficient", "Moles", "Mass (g)"], "rows": rows},
        data={"balanced_equation": _equation_text(balanced, len(reactants)), "amounts_mol": amounts, "scale": ratio},
    )


@register(
    "chem-limiting-reactant",
    domain=DOMAIN,
    level="core",
    category="stoichiometry",
    name="Limiting Reactant",
    description="Determines the limiting reactant and theoretical product amount from two reactant amounts.",
    fields=[
        ToolField("equation", "Unbalanced equation", "text", required=True, default="N2 + H2 -> NH3"),
        ToolField("reactant1", "Reactant 1 formula", "text", required=True, default="N2"),
        ToolField("amount1", "Reactant 1 amount", "number", required=True, default=28, min=0),
        ToolField("reactant2", "Reactant 2 formula", "text", required=True, default="H2"),
        ToolField("amount2", "Reactant 2 amount", "number", required=True, default=6, min=0),
        ToolField("unit", "Amount unit", "select", default="mass", options=[{"value": "mass", "label": "Mass (g)"}, {"value": "moles", "label": "Moles (mol)"}]),
        ToolField("product", "Product formula", "text", required=True, default="NH3"),
    ],
)
def limiting_reactant(data: dict) -> dict:
    equation = text_input(data, "equation", required=True)
    unit = choose(data.get("unit"), ["mass", "moles"], label="Amount unit", default="mass")
    reactants, products = parse_equation(equation)
    balanced = balance_species(reactants, products)
    reactant_side = balanced[: len(reactants)]
    product_side = balanced[len(reactants):]
    chosen: list[tuple[dict[str, Any], float]] = []
    for key, formula_key in (("amount1", "reactant1"), ("amount2", "reactant2")):
        formula = text_input(data, formula_key, required=True)
        match = next((species for species in reactant_side if species["formula"] == formula), None)
        if not match:
            raise ToolInputError(f"{formula} is not a reactant in the balanced equation.")
        moles = _amount_in_moles(data, key, formula, unit)
        chosen.append((match, moles))
    ratios = [(species["formula"], moles, moles / species["coefficient"]) for species, moles in chosen]
    limiting_formula, _, limiting_ratio = min(ratios, key=lambda item: item[2])
    product_formula = text_input(data, "product", required=True)
    product_match = next((species for species in product_side if species["formula"] == product_formula), None)
    if not product_match:
        raise ToolInputError(f"{product_formula} is not a product in the balanced equation.")
    product_moles = limiting_ratio * product_match["coefficient"]
    product_mass = product_moles * molar_mass_of(product_match["counts"])
    return result(
        f"{limiting_formula} is limiting. Theoretical yield of {product_formula} = {fmt(product_mass, 6)} g ({fmt(product_moles, 6)} mol).",
        formula="limiting ratio = nᵢ/coefficientᵢ; n_product = smallest ratio × coefficient_product",
        steps=[
            f"Balanced equation: {_equation_text(balanced, len(reactants))}.",
            *[f"{formula}: {fmt(moles, 6)} mol ÷ {fmt(moles / (moles / ratio) if ratio else 0, 4)} = {fmt(ratio, 6)}" for formula, moles, ratio in ratios],
            f"Smallest ratio belongs to {limiting_formula}.",
        ],
        table={"columns": ["Reactant", "Moles", "Moles / coefficient"], "rows": [[formula, fmt(moles, 6), fmt(ratio, 6)] for formula, moles, ratio in ratios]},
        data={"limiting": limiting_formula, "product_moles": product_moles, "product_mass": product_mass},
        assumptions=["The reaction goes to completion with the balanced stoichiometry shown."],
    )


@register(
    "chem-percent-yield",
    domain=DOMAIN,
    level="core",
    category="stoichiometry",
    name="Percent Yield",
    description="Computes percent yield, actual yield, or theoretical yield from the other two values.",
    fields=[
        ToolField("mode", "Solve for", "select", default="percent", options=[
            {"value": "percent", "label": "Percent yield"},
            {"value": "actual", "label": "Actual yield"},
            {"value": "theoretical", "label": "Theoretical yield"},
        ]),
        ToolField("theoretical", "Theoretical yield (g)", "number", default=10, min=0),
        ToolField("actual", "Actual yield (g)", "number", default=8, min=0),
        ToolField("percent", "Percent yield (%)", "number", default=80, min=0),
    ],
)
def percent_yield(data: dict) -> dict:
    mode = choose(data.get("mode"), ["percent", "actual", "theoretical"], label="Mode", default="percent")
    theoretical = number(data, "theoretical", default=10, min_value=0)
    actual = number(data, "actual", default=8, min_value=0)
    percentage = number(data, "percent", default=80, min_value=0)
    if mode == "percent":
        require(theoretical > 0, "Theoretical yield must be positive.")
        percentage = actual / theoretical * 100
        summary = f"Percent yield = {fmt(percentage, 4)}%."
        data_out = {"percent_yield": percentage}
    elif mode == "actual":
        actual = theoretical * percentage / 100
        summary = f"Actual yield = {fmt(actual, 6)} g."
        data_out = {"actual_yield": actual}
    else:
        require(percentage > 0, "Percent yield must be positive.")
        theoretical = actual / (percentage / 100)
        summary = f"Theoretical yield = {fmt(theoretical, 6)} g."
        data_out = {"theoretical_yield": theoretical}
    return result(
        summary,
        formula="% yield = (actual / theoretical) × 100",
        data={"theoretical": theoretical, "actual": actual, "percent": percentage, **data_out},
    )


@register(
    "chem-molarity",
    domain=DOMAIN,
    level="core",
    category="solutions",
    name="Molarity Calculator",
    description="Computes solution molarity from solute mass and volume, or the mass needed for a target molarity.",
    fields=[
        ToolField("mode", "Solve for", "select", default="molarity", options=[
            {"value": "molarity", "label": "Molarity from mass"},
            {"value": "mass", "label": "Mass for target molarity"},
        ]),
        ToolField("formula", "Solute formula", "text", required=True, default="NaCl"),
        ToolField("mass", "Solute mass (g)", "number", default=5.85, min=0),
        ToolField("volume", "Solution volume (L)", "number", required=True, default=0.5, min=1e-12),
        ToolField("molarity", "Target molarity (mol/L)", "number", default=0.2, min=0),
    ],
)
def molarity(data: dict) -> dict:
    mode = choose(data.get("mode"), ["molarity", "mass"], label="Mode", default="molarity")
    formula = text_input(data, "formula", required=True)
    volume = number(data, "volume", required=True, min_value=1e-12)
    molar = molar_mass_of(parse_formula(formula))
    if mode == "molarity":
        mass = number(data, "mass", default=5.85, min_value=0)
        moles = mass / molar
        concentration = moles / volume
        return result(
            f"{fmt(mass, 6)} g {formula} in {fmt(volume, 6)} L gives {fmt(concentration, 6)} mol/L.",
            formula="n = m/M; c = n/V",
            data={"molarity": concentration, "moles": moles, "mass": mass, "molar_mass": molar},
        )
    target = number(data, "molarity", default=0.2, min_value=0)
    moles = target * volume
    mass = moles * molar
    return result(
        f"Weigh {fmt(mass, 6)} g {formula} and dilute to {fmt(volume, 6)} L for {fmt(target, 6)} mol/L.",
        formula="m = c·V·M",
        data={"mass": mass, "moles": moles, "molarity": target, "molar_mass": molar},
        assumptions=["The solute is fully dissolved and the final volume is the solution volume."],
    )


@register(
    "chem-dilution",
    domain=DOMAIN,
    level="core",
    category="solutions",
    name="Dilution Calculator",
    description="Solves C₁V₁ = C₂V₂ when any three of the four values are supplied.",
    fields=[
        ToolField("c1", "Stock concentration C₁ (mol/L)", "number", default=1),
        ToolField("v1", "Stock volume V₁ (mL)", "number", default=10),
        ToolField("c2", "Final concentration C₂ (mol/L)", "number", default=0.1),
        ToolField("v2", "Final volume V₂ (mL)", "number"),
    ],
)
def dilution(data: dict) -> dict:
    values = {}
    for key in ("c1", "v1", "c2", "v2"):
        raw = data.get(key)
        values[key] = number(data, key, required=False) if raw not in (None, "") else None
    known = {key: value for key, value in values.items() if value is not None}
    if len(known) < 3:
        raise ToolInputError("Provide at least three of C₁, V₁, C₂, and V₂.")
    if len(known) > 3:
        raise ToolInputError("Provide exactly three values so the fourth can be solved.")
    unknown = next(key for key in values if key not in known)
    c1 = known.get("c1", values["c1"])
    v1 = known.get("v1", values["v1"])
    c2 = known.get("c2", values["c2"])
    v2 = known.get("v2", values["v2"])
    if unknown == "c1":
        require(v1 > 0, "V₁ must be positive.")
        c1 = c2 * v2 / v1
    elif unknown == "v1":
        require(c1 > 0, "C₁ must be positive.")
        v1 = c2 * v2 / c1
    elif unknown == "c2":
        require(v2 > 0, "V₂ must be positive.")
        c2 = c1 * v1 / v2
    else:
        require(c2 > 0, "C₂ must be positive.")
        v2 = c1 * v1 / c2
    return result(
        f"C₁ = {fmt(c1, 6)} mol/L, V₁ = {fmt(v1, 6)} mL, C₂ = {fmt(c2, 6)} mol/L, V₂ = {fmt(v2, 6)} mL.",
        formula="C₁V₁ = C₂V₂",
        table={"columns": ["Variable", "Value"], "rows": [["C₁ (mol/L)", fmt(c1, 6)], ["V₁ (mL)", fmt(v1, 6)], ["C₂ (mol/L)", fmt(c2, 6)], ["V₂ (mL)", fmt(v2, 6)]]},
        data={"c1": c1, "v1": v1, "c2": c2, "v2": v2, "solved": unknown},
        assumptions=["The amount of solute is conserved and volumes are additive."],
    )


@register(
    "chem-concentration-converter",
    domain=DOMAIN,
    level="core",
    category="solutions",
    name="Concentration Converter",
    description="Converts among molarity, g/L, mg/L, ppm, and mass percent for dilute aqueous solutions.",
    fields=[
        ToolField("value", "Value", "number", required=True, default=1),
        ToolField("from_unit", "From unit", "select", required=True, default="M", options=[
            {"value": "M", "label": "mol/L (M)"},
            {"value": "mM", "label": "mmol/L (mM)"},
            {"value": "g/L", "label": "g/L"},
            {"value": "mg/L", "label": "mg/L"},
            {"value": "ppm", "label": "ppm (mg/L)"},
            {"value": "percent", "label": "mass % (g/100 mL)"},
        ]),
        ToolField("to_unit", "To unit", "select", required=True, default="g/L", options=[
            {"value": "M", "label": "mol/L (M)"},
            {"value": "mM", "label": "mmol/L (mM)"},
            {"value": "g/L", "label": "g/L"},
            {"value": "mg/L", "label": "mg/L"},
            {"value": "ppm", "label": "ppm (mg/L)"},
            {"value": "percent", "label": "mass % (g/100 mL)"},
        ]),
        ToolField("formula", "Solute formula (needed for molar units)", "text", default="NaCl"),
    ],
)
def concentration_converter(data: dict) -> dict:
    value = number(data, "value", required=True)
    from_unit = text_input(data, "from_unit", required=True)
    to_unit = text_input(data, "to_unit", required=True)
    molar_units = {"M", "mM"}
    formula = text_input(data, "formula", default="")
    molar_mass = molar_mass_of(parse_formula(formula)) if formula else None
    if (from_unit in molar_units or to_unit in molar_units) and not molar_mass:
        raise ToolInputError("Provide a solute formula to convert between molar and mass units.")
    if from_unit == "M":
        grams_per_liter = value * molar_mass
    elif from_unit == "mM":
        grams_per_liter = value * 1e-3 * molar_mass
    elif from_unit == "g/L":
        grams_per_liter = value
    elif from_unit == "mg/L" or from_unit == "ppm":
        grams_per_liter = value * 1e-3
    else:
        grams_per_liter = value * 10
    if to_unit == "M":
        converted = grams_per_liter / molar_mass
    elif to_unit == "mM":
        converted = grams_per_liter / molar_mass * 1000
    elif to_unit == "g/L":
        converted = grams_per_liter
    elif to_unit == "mg/L" or to_unit == "ppm":
        converted = grams_per_liter * 1000
    else:
        converted = grams_per_liter / 10
    return result(
        f"{fmt(value, 6)} {from_unit} = {fmt(converted, 6)} {to_unit}.",
        formula="1 M = Mᵣ g/L; 1 ppm ≈ 1 mg/L; 1% ≈ 10 g/L",
        data={"value": converted, "from": from_unit, "to": to_unit, "grams_per_liter": grams_per_liter, "molar_mass": molar_mass},
        assumptions=["Dilute aqueous solution with density ≈ 1 kg/L; ppm is treated as mg/L."],
    )


@register(
    "chem-ph",
    domain=DOMAIN,
    level="core",
    category="acid-base",
    name="pH Calculator",
    description="Converts among hydrogen-ion concentration, pH, pOH, and hydroxide concentration at 25 °C.",
    fields=[
        ToolField("mode", "Known quantity", "select", default="ph", options=[
            {"value": "ph", "label": "pH"},
            {"value": "h", "label": "[H⁺] (mol/L)"},
            {"value": "poh", "label": "pOH"},
            {"value": "oh", "label": "[OH⁻] (mol/L)"},
        ]),
        ToolField("value", "Value", "number", required=True, default=3),
    ],
)
def ph_calculator(data: dict) -> dict:
    mode = choose(data.get("mode"), ["ph", "h", "poh", "oh"], label="Mode", default="ph")
    value = number(data, "value", required=True)
    if mode == "ph":
        ph = value
        require(0 <= ph <= 14, "pH must be between 0 and 14 for this model.")
        h = 10 ** (-ph)
    elif mode == "poh":
        poh = value
        require(0 <= poh <= 14, "pOH must be between 0 and 14 for this model.")
        h = KW / (10 ** (-poh))
    elif mode == "h":
        require(value > 0, "[H⁺] must be positive.")
        h = value
    else:
        require(value > 0, "[OH⁻] must be positive.")
        h = KW / value
    ph = -math.log10(h)
    poh = 14 - ph
    oh = KW / h
    nature = "acidic" if ph < 7 else "basic" if ph > 7 else "neutral"
    return result(
        f"pH = {fmt(ph, 4)}, pOH = {fmt(poh, 4)}; [H⁺] = {fmt(h, 6)} M, [OH⁻] = {fmt(oh, 6)} M; {nature}.",
        formula="pH = −log₁₀[H⁺]; pOH = −log₁₀[OH⁻]; pH + pOH = 14",
        table={"columns": ["Quantity", "Value"], "rows": [["pH", fmt(ph, 4)], ["pOH", fmt(poh, 4)], ["[H⁺] (M)", fmt(h, 6)], ["[OH⁻] (M)", fmt(oh, 6)]]},
        data={"ph": ph, "poh": poh, "h": h, "oh": oh, "nature": nature},
        assumptions=["Aqueous solution at 25 °C with Kw = 1.0 × 10⁻¹⁴."],
    )


@register(
    "chem-buffer",
    domain=DOMAIN,
    level="core",
    category="acid-base",
    name="Buffer pH",
    description="Applies the Henderson–Hasselbalch equation or finds the conjugate ratio for a target pH.",
    fields=[
        ToolField("mode", "Solve for", "select", default="ph", options=[
            {"value": "ph", "label": "pH"},
            {"value": "ratio", "label": "Base/acid ratio"},
            {"value": "pka", "label": "pKa"},
        ]),
        ToolField("pka", "pKa", "number", default=4.76),
        ToolField("acid", "Weak acid concentration (mol/L)", "number", default=0.1, min=0),
        ToolField("base", "Conjugate base concentration (mol/L)", "number", default=0.1, min=0),
        ToolField("target_ph", "Target pH", "number", default=5.0),
    ],
)
def buffer(data: dict) -> dict:
    mode = choose(data.get("mode"), ["ph", "ratio", "pka"], label="Mode", default="ph")
    pka = number(data, "pka", default=4.76)
    acid = number(data, "acid", default=0.1, min_value=0)
    base = number(data, "base", default=0.1, min_value=0)
    target = number(data, "target_ph", default=5.0)
    if mode == "ph":
        require(acid > 0 and base > 0, "Both acid and base concentrations must be positive.")
        ph = pka + math.log10(base / acid)
        ratio = base / acid
        summary = f"pH = {fmt(ph, 4)} for a base/acid ratio of {fmt(ratio, 4)}."
        data_out = {"ph": ph, "ratio": ratio}
    elif mode == "ratio":
        ratio = 10 ** (target - pka)
        summary = f"Required base/acid ratio = {fmt(ratio, 6)} for pH {fmt(target, 4)}."
        data_out = {"ratio": ratio, "target_ph": target}
    else:
        require(acid > 0 and base > 0, "Both concentrations are needed to solve for pKa.")
        pka = target - math.log10(base / acid)
        summary = f"Implied pKa = {fmt(pka, 4)} for the supplied ratio and target pH."
        data_out = {"pka": pka}
    return result(
        summary,
        formula="pH = pKa + log₁₀([A⁻]/[HA])",
        data={"pka": pka, "acid": acid, "base": base, **data_out},
        assumptions=["The buffer components do not react with water appreciably and activities equal concentrations."],
    )


@register(
    "chem-gas-stoichiometry",
    domain=DOMAIN,
    level="core",
    category="stoichiometry",
    name="Gas Stoichiometry",
    description="Computes the volume of a gaseous product from a known reactant amount using the ideal gas law.",
    fields=[
        ToolField("equation", "Unbalanced equation", "text", required=True, default="CaCO3 -> CaO + CO2"),
        ToolField("known_formula", "Known species", "text", required=True, default="CaCO3"),
        ToolField("known_amount", "Known amount", "number", required=True, default=100, min=0),
        ToolField("unit", "Amount unit", "select", default="mass", options=[{"value": "mass", "label": "Mass (g)"}, {"value": "moles", "label": "Moles (mol)"}]),
        ToolField("gas_formula", "Gas product", "text", required=True, default="CO2"),
        ToolField("temperature", "Temperature (°C)", "number", default=25),
        ToolField("pressure", "Pressure (kPa)", "number", default=101.325, min=1e-9),
    ],
)
def gas_stoichiometry(data: dict) -> dict:
    equation = text_input(data, "equation", required=True)
    known_formula = text_input(data, "known_formula", required=True)
    unit = choose(data.get("unit"), ["mass", "moles"], label="Amount unit", default="mass")
    gas_formula = text_input(data, "gas_formula", required=True)
    temperature_c = number(data, "temperature", default=25)
    pressure_kpa = number(data, "pressure", default=101.325, min_value=1e-9)
    reactants, products = parse_equation(equation)
    balanced = balance_species(reactants, products)
    formulas = [species["formula"] for species in balanced]
    if known_formula not in formulas:
        raise ToolInputError(f"{known_formula} does not appear in the equation.")
    known = balanced[formulas.index(known_formula)]
    gas = next((species for species in balanced if species["formula"] == gas_formula), None)
    if not gas:
        raise ToolInputError(f"{gas_formula} does not appear in the equation.")
    known_moles = _amount_in_moles(data, "known_amount", known_formula, unit)
    gas_moles = known_moles * gas["coefficient"] / known["coefficient"]
    temperature_k = temperature_c + 273.15
    require(temperature_k > 0, "Temperature must be above absolute zero.")
    pressure = pressure_kpa * 1000
    volume = gas_moles * R_GAS * temperature_k / pressure
    return result(
        f"{fmt(gas_moles, 6)} mol {gas_formula} occupies {fmt(volume * 1000, 6)} L at {fmt(temperature_c, 4)} °C and {fmt(pressure_kpa, 4)} kPa.",
        formula="PV = nRT; n_gas = n_known × coefficient_gas / coefficient_known",
        steps=[
            f"Balanced equation: {_equation_text(balanced, len(reactants))}.",
            f"Moles of {known_formula}: {fmt(known_moles, 6)} mol.",
            f"Moles of {gas_formula}: {fmt(gas_moles, 6)} mol.",
            f"V = nRT/P = {fmt(volume, 6)} m³.",
        ],
        data={"gas_moles": gas_moles, "volume_m3": volume, "volume_l": volume * 1000, "temperature_k": temperature_k},
        assumptions=["The gas behaves ideally and the reaction goes to completion."],
    )


def _parse_composition(text: str) -> dict[str, float]:
    composition: dict[str, float] = {}
    for chunk in re.split(r"[,;]+", text):
        if not chunk.strip():
            continue
        if ":" not in chunk:
            raise ToolInputError("Write each entry as Element:value, for example C:40,H:6.7,O:53.3.")
        symbol, raw = chunk.split(":", 1)
        symbol = symbol.strip()
        if symbol not in ELEMENTS:
            raise ToolInputError(f"Unknown element symbol: {symbol}")
        try:
            value = float(raw.strip())
        except ValueError as exc:
            raise ToolInputError(f"Invalid value for {symbol}: {raw.strip()}") from exc
        if value < 0:
            raise ToolInputError("Composition values cannot be negative.")
        composition[symbol] = composition.get(symbol, 0.0) + value
    if not composition:
        raise ToolInputError("Provide at least one element and value.")
    return composition


def _empirical_from_moles(moles: dict[str, float]) -> tuple[Counter[str], float]:
    positive = {symbol: value for symbol, value in moles.items() if value > 0}
    if not positive:
        raise ToolInputError("The composition does not contain a positive amount.")
    smallest = min(positive.values())
    ratios = {symbol: value / smallest for symbol, value in positive.items()}
    chosen = None
    for multiplier in range(1, 21):
        scaled = {symbol: ratio * multiplier for symbol, ratio in ratios.items()}
        if all(abs(value - round(value)) < 0.02 * multiplier for value in scaled.values()):
            chosen = {symbol: int(round(value)) for symbol, value in scaled.items()}
            factor = multiplier
            break
    if chosen is None:
        raise ToolInputError("The ratios do not converge to small whole numbers; check the composition.")
    return Counter(chosen), float(factor)


@register(
    "chem-empirical-formula",
    domain=DOMAIN,
    level="core",
    category="formula",
    name="Empirical Formula",
    description="Determines an empirical formula from mass percentages or from element masses.",
    fields=[
        ToolField("mode", "Input mode", "select", default="percent", options=[{"value": "percent", "label": "Mass percent"}, {"value": "mass", "label": "Element masses (g)"}]),
        ToolField("composition", "Composition", "text", required=True, default="C:40,H:6.72,O:53.28", placeholder="C:40,H:6.7,O:53.3"),
    ],
)
def empirical_formula(data: dict) -> dict:
    mode = choose(data.get("mode"), ["percent", "mass"], label="Mode", default="percent")
    composition = _parse_composition(text_input(data, "composition", required=True))
    if mode == "percent":
        total = sum(composition.values())
        require(abs(total - 100) < 1.0, "Mass percentages should add up to approximately 100%.")
        moles = {symbol: value / ELEMENTS[symbol]["mass"] for symbol, value in composition.items()}
    else:
        moles = {symbol: value / ELEMENTS[symbol]["mass"] for symbol, value in composition.items()}
    counts, factor = _empirical_from_moles(moles)
    formula = format_formula(counts)
    rows = [[symbol, fmt(value, 4), fmt(moles[symbol], 6), fmt(moles[symbol] / min(moles.values()), 4)] for symbol, value in composition.items()]
    return result(
        f"Empirical formula = {formula} (ratio scaled by {fmt(factor, 0)}).",
        formula="moles = mass or mass% / atomic mass; divide by the smallest mole value",
        table={"columns": ["Element", "Input", "Moles", "Ratio"], "rows": rows},
        data={"empirical_formula": formula, "counts": dict(counts), "scale": factor},
        assumptions=["The sample is pure and the percentages refer to mass."],
    )


@register(
    "chem-molecular-formula",
    domain=DOMAIN,
    level="core",
    category="formula",
    name="Molecular Formula",
    description="Finds the molecular formula by comparing empirical-formula mass with a measured molar mass.",
    fields=[
        ToolField("empirical", "Empirical formula", "text", required=True, default="CH2O"),
        ToolField("molar_mass", "Measured molar mass (g/mol)", "number", required=True, default=180.16, min=1e-6),
    ],
)
def molecular_formula(data: dict) -> dict:
    empirical = text_input(data, "empirical", required=True)
    measured = number(data, "molar_mass", required=True, min_value=1e-6)
    counts = parse_formula(empirical)
    empirical_mass = molar_mass_of(counts)
    ratio = measured / empirical_mass
    multiplier = int(round(ratio))
    require(multiplier >= 1, "The measured molar mass is smaller than the empirical formula mass.")
    require(abs(ratio - multiplier) < 0.05 * max(1, multiplier), "The molar mass is not close to an integer multiple of the empirical mass.")
    molecular = Counter({symbol: count * multiplier for symbol, count in counts.items()})
    return result(
        f"Empirical {empirical} (M = {fmt(empirical_mass, 4)}) × {multiplier} → molecular formula {format_formula(molecular)}.",
        formula="n = M_measured / M_empirical; molecular formula = (empirical)ₙ",
        data={"molecular_formula": format_formula(molecular), "multiplier": multiplier, "empirical_mass": empirical_mass},
        assumptions=["The measured molar mass is accurate enough to identify an integer multiple within 5%."],
    )


@register(
    "chem-calorimetry",
    domain=DOMAIN,
    level="core",
    category="thermochemistry",
    name="Calorimetry",
    description="Computes heat, specific heat, or the final temperature of two samples that reach thermal equilibrium.",
    fields=[
        ToolField("mode", "Mode", "select", default="heat", options=[
            {"value": "heat", "label": "Heat q = mcΔT"},
            {"value": "specific_heat", "label": "Specific heat"},
            {"value": "final_temp", "label": "Final temperature of two samples"},
        ]),
        ToolField("mass", "Mass (g)", "number", required=True, default=100, min=0),
        ToolField("specific_heat", "Specific heat (J/g·K)", "number", default=4.184, min=0),
        ToolField("delta_t", "Temperature change ΔT (K)", "number", default=10),
        ToolField("heat", "Heat q (J)", "number", default=4184),
        ToolField("mass_b", "Second mass (g)", "number", default=100, min=0),
        ToolField("specific_heat_b", "Second specific heat (J/g·K)", "number", default=0.449, min=0),
        ToolField("temp_a", "Temperature A (°C)", "number", default=80),
        ToolField("temp_b", "Temperature B (°C)", "number", default=20),
    ],
)
def calorimetry(data: dict) -> dict:
    mode = choose(data.get("mode"), ["heat", "specific_heat", "final_temp"], label="Mode", default="heat")
    if mode == "heat":
        mass = number(data, "mass", required=True, min_value=0)
        specific = number(data, "specific_heat", default=4.184, min_value=0)
        delta = number(data, "delta_t", default=10)
        heat = mass * specific * delta
        return result(
            f"q = {fmt(heat, 6)} J ({fmt(heat / 1000, 4)} kJ).",
            formula="q = mcΔT",
            data={"heat_j": heat, "heat_kj": heat / 1000},
            assumptions=["No heat is lost to the surroundings and the specific heat is constant."],
        )
    if mode == "specific_heat":
        mass = number(data, "mass", required=True, min_value=0)
        heat = number(data, "heat", default=4184)
        delta = number(data, "delta_t", default=10)
        require(mass > 0 and delta != 0, "Mass must be positive and ΔT must be nonzero.")
        specific = heat / (mass * delta)
        return result(
            f"c = {fmt(specific, 6)} J/(g·K).",
            formula="c = q/(mΔT)",
            data={"specific_heat": specific},
        )
    mass_a = number(data, "mass", required=True, min_value=0)
    mass_b = number(data, "mass_b", default=100, min_value=0)
    c_a = number(data, "specific_heat", default=4.184, min_value=0)
    c_b = number(data, "specific_heat_b", default=0.449, min_value=0)
    temp_a = number(data, "temp_a", default=80)
    temp_b = number(data, "temp_b", default=20)
    denominator = mass_a * c_a + mass_b * c_b
    require(denominator > 0, "The total heat capacity must be positive.")
    final = (mass_a * c_a * temp_a + mass_b * c_b * temp_b) / denominator
    heat_a = mass_a * c_a * (final - temp_a)
    heat_b = mass_b * c_b * (final - temp_b)
    return result(
        f"Final temperature = {fmt(final, 4)} °C; sample A exchanges {fmt(heat_a, 4)} J and sample B exchanges {fmt(heat_b, 4)} J.",
        formula="T_f = (m₁c₁T₁ + m₂c₂T₂)/(m₁c₁ + m₂c₂); q = mcΔT",
        data={"final_temperature": final, "heat_a": heat_a, "heat_b": heat_b},
        assumptions=["The two samples exchange heat only with each other and no phase change occurs."],
    )


@register(
    "chem-kinetics-order",
    domain=DOMAIN,
    level="core",
    category="kinetics",
    name="Reaction Order Kinetics",
    description="Computes concentration at time t and half-life for zero-, first-, or second-order kinetics.",
    fields=[
        ToolField("order", "Reaction order", "select", required=True, default="1", options=[
            {"value": "0", "label": "Zero order"},
            {"value": "1", "label": "First order"},
            {"value": "2", "label": "Second order"},
        ]),
        ToolField("rate_constant", "Rate constant k", "number", required=True, default=0.1, min=0),
        ToolField("initial", "Initial concentration (mol/L)", "number", required=True, default=1, min=1e-12),
        ToolField("time", "Time (s)", "number", required=True, default=5, min=0),
    ],
)
def kinetics_order(data: dict) -> dict:
    order = choose(data.get("order"), ["0", "1", "2"], label="Order", default="1")
    k = number(data, "rate_constant", required=True, min_value=0)
    initial = number(data, "initial", required=True, min_value=1e-12)
    time = number(data, "time", required=True, min_value=0)
    if order == "0":
        concentration = initial - k * time
        if concentration < 0:
            concentration = 0.0
        half_life = initial / (2 * k) if k > 0 else float("inf")
        formula = "[A] = [A]₀ − kt; t½ = [A]₀/(2k)"
    elif order == "1":
        concentration = initial * math.exp(-k * time)
        half_life = math.log(2) / k if k > 0 else float("inf")
        formula = "[A] = [A]₀e^(−kt); t½ = ln2/k"
    else:
        concentration = 1 / (1 / initial + k * time)
        half_life = 1 / (k * initial) if k > 0 else float("inf")
        formula = "1/[A] = 1/[A]₀ + kt; t½ = 1/(k[A]₀)"
    return result(
        f"[A]({fmt(time, 4)} s) = {fmt(concentration, 6)} mol/L; half-life = {fmt(half_life, 6)} s.",
        formula=formula,
        table={"columns": ["Quantity", "Value"], "rows": [["Order", order], ["k", fmt(k, 6)], ["[A]₀ (mol/L)", fmt(initial, 6)], ["[A] (mol/L)", fmt(concentration, 6)], ["t½ (s)", fmt(half_life, 6)]]},
        data={"order": int(order), "concentration": concentration, "half_life": half_life},
        assumptions=["The rate law is rate = k[A]ⁿ with constant k at fixed temperature."],
    )


@register(
    "chem-arrhenius",
    domain=DOMAIN,
    level="core",
    category="kinetics",
    name="Arrhenius Equation",
    description="Computes a rate constant, activation energy, or predicted rate constant from temperature dependence.",
    fields=[
        ToolField("mode", "Mode", "select", default="rate_constant", options=[
            {"value": "rate_constant", "label": "k from A and Ea"},
            {"value": "activation_energy", "label": "Ea from two rate constants"},
            {"value": "predict_k", "label": "Predict k at another temperature"},
        ]),
        ToolField("pre_exponential", "Pre-exponential factor A", "number", default=1e12, min=0),
        ToolField("activation_energy", "Activation energy Ea (kJ/mol)", "number", default=50, min=0),
        ToolField("temperature", "Temperature (°C)", "number", default=25),
        ToolField("rate1", "Rate constant k₁", "number", default=0.001, min=0),
        ToolField("temp1", "Temperature 1 (°C)", "number", default=25),
        ToolField("rate2", "Rate constant k₂", "number", default=0.01, min=0),
        ToolField("temp2", "Temperature 2 (°C)", "number", default=45),
    ],
)
def arrhenius(data: dict) -> dict:
    mode = choose(data.get("mode"), ["rate_constant", "activation_energy", "predict_k"], label="Mode", default="rate_constant")
    if mode == "rate_constant":
        pre = number(data, "pre_exponential", default=1e12, min_value=0)
        activation = number(data, "activation_energy", default=50, min_value=0) * 1000
        temperature = number(data, "temperature", default=25) + 273.15
        require(temperature > 0, "Temperature must be above absolute zero.")
        k = pre * math.exp(-activation / (R_GAS * temperature))
        return result(
            f"k = {fmt(k, 6)} at {fmt(temperature - 273.15, 4)} °C.",
            formula="k = A·e^(−Ea/RT)",
            data={"rate_constant": k, "activation_energy_j": activation, "temperature_k": temperature},
        )
    if mode == "activation_energy":
        k1 = number(data, "rate1", default=0.001, min_value=1e-300)
        k2 = number(data, "rate2", default=0.01, min_value=1e-300)
        t1 = number(data, "temp1", default=25) + 273.15
        t2 = number(data, "temp2", default=45) + 273.15
        require(t1 > 0 and t2 > 0 and t1 != t2, "Temperatures must be positive and different.")
        activation = R_GAS * math.log(k2 / k1) / (1 / t1 - 1 / t2)
        return result(
            f"Ea = {fmt(activation / 1000, 6)} kJ/mol from k₁ and k₂.",
            formula="ln(k₂/k₁) = −(Ea/R)(1/T₂ − 1/T₁)",
            data={"activation_energy_kj": activation / 1000, "activation_energy_j": activation},
        )
    k1 = number(data, "rate1", default=0.001, min_value=1e-300)
    activation = number(data, "activation_energy", default=50, min_value=0) * 1000
    t1 = number(data, "temp1", default=25) + 273.15
    t2 = number(data, "temp2", default=45) + 273.15
    require(t1 > 0 and t2 > 0, "Temperatures must be above absolute zero.")
    k2 = k1 * math.exp(-activation / R_GAS * (1 / t2 - 1 / t1))
    return result(
        f"Predicted k₂ = {fmt(k2, 6)} at {fmt(t2 - 273.15, 4)} °C (from k₁ = {fmt(k1, 6)}).",
        formula="ln(k₂/k₁) = −(Ea/R)(1/T₂ − 1/T₁)",
        data={"rate_constant": k2, "rate1": k1, "activation_energy_j": activation},
    )


def _fill_configuration(electron_count: int) -> list[list[Any]]:
    if electron_count < 1 or electron_count > 118:
        raise ToolInputError("Electron count must be between 1 and 118.")
    configuration: list[list[Any]] = []
    remaining = electron_count
    for name, capacity in ORBITALS:
        if remaining <= 0:
            break
        fill = min(capacity, remaining)
        configuration.append([name, fill])
        remaining -= fill
    if remaining:
        raise ToolInputError("The electron count exceeds the available subshells.")
    return configuration


_REMOVAL_ORDER = [
    "7p", "7s", "6p", "6s", "5p", "5s", "4p", "4s", "3p", "3s", "2p", "2s", "1s",
    "6d", "5d", "4d", "3d", "5f", "4f",
]


def _configuration_for(z: int, charge: int) -> list[list[Any]]:
    electrons = z - charge
    if electrons < 1 or electrons > 118:
        raise ToolInputError("The resulting electron count must be between 1 and 118.")
    if charge <= 0:
        return _fill_configuration(electrons)
    configuration = _fill_configuration(z)
    remaining = charge
    for name in _REMOVAL_ORDER:
        if remaining <= 0:
            break
        for entry in configuration:
            if entry[0] == name and entry[1] > 0:
                removed = min(entry[1], remaining)
                entry[1] -= removed
                remaining -= removed
    if remaining:
        raise ToolInputError("Could not remove the requested number of electrons.")
    return [entry for entry in configuration if entry[1] > 0]


def _unpaired_electrons(configuration: list[list[Any]]) -> int:
    total = 0
    for name, count in configuration:
        orbitals = {"s": 1, "p": 3, "d": 5, "f": 7}[name[-1]]
        if count <= orbitals:
            total += count
        else:
            total += 2 * orbitals - count
    return total


def _noble_shorthand(configuration: list[list[Any]], electron_count: int) -> str:
    cores = [("He", 2), ("Ne", 10), ("Ar", 18), ("Kr", 36), ("Xe", 54), ("Rn", 86)]
    core = None
    for label, count in cores:
        if count <= electron_count:
            core = (label, count)
    if not core:
        return " ".join(f"{name}{count}" for name, count in configuration)
    remaining_core = core[1]
    valence: list[tuple[str, int]] = []
    for name, count in configuration:
        if remaining_core >= count:
            remaining_core -= count
            continue
        if remaining_core > 0:
            count -= remaining_core
            remaining_core = 0
        if count > 0:
            valence.append((name, count))
    if not valence:
        return f"[{core[0]}]"
    return f"[{core[0]}] " + " ".join(f"{name}{count}" for name, count in valence)


@register(
    "chem-electron-configuration",
    domain=DOMAIN,
    level="core",
    category="atomic-structure",
    name="Electron Configuration",
    description="Builds the Aufbau electron configuration, noble-gas shorthand, and unpaired-electron count for an atom or ion.",
    fields=[
        ToolField("atomic_number", "Atomic number Z", "number", required=True, default=26, min=1, max=118),
        ToolField("charge", "Ion charge (0 = neutral)", "number", default=0, min=-4, max=7),
    ],
)
def electron_configuration(data: dict) -> dict:
    z = integer(data, "atomic_number", required=True, min_value=1, max_value=118)
    charge = integer(data, "charge", default=0, min_value=-4, max_value=7)
    electrons = z - charge
    configuration = _configuration_for(z, charge)
    unpaired = _unpaired_electrons(configuration)
    shorthand = _noble_shorthand(configuration, electrons)
    symbol = next((s for s, item in ELEMENTS.items() if item["z"] == z), "?")
    rows = [[name, count] for name, count in configuration]
    return result(
        f"{symbol} (Z = {z}, charge {charge:+d}) → {shorthand}; {unpaired} unpaired electron(s).",
        formula="Aufbau filling: 1s 2s 2p 3s 3p 4s 3d 4p 5s 4d 5p 6s 4f 5d 6p 7s 5f 6d 7p",
        table={"columns": ["Subshell", "Electrons"], "rows": rows},
        data={"configuration": shorthand, "full_configuration": " ".join(f"{name}{count}" for name, count in configuration), "unpaired": unpaired, "electrons": electrons},
        assumptions=["For cations, electrons are removed from the highest-n s subshell before the (n−1)d subshell; exceptions to the Aufbau order are not applied."],
    )


_GROUP1 = {"Li", "Na", "K", "Rb", "Cs", "Fr"}
_GROUP2 = {"Be", "Mg", "Ca", "Sr", "Ba", "Ra"}
_HALOGENS = {"F", "Cl", "Br", "I", "At"}


def _default_oxidation(symbol: str) -> Optional[int]:
    if symbol in _GROUP1:
        return 1
    if symbol in _GROUP2:
        return 2
    if symbol == "Al":
        return 3
    if symbol == "F":
        return -1
    if symbol == "O":
        return -2
    if symbol == "H":
        return 1
    if symbol in _HALOGENS:
        return -1
    return None


def _parse_oxidation_overrides(text: str) -> dict[str, int]:
    values: dict[str, int] = {}
    for chunk in re.split(r"[,;]+", text):
        if not chunk.strip():
            continue
        if ":" not in chunk:
            raise ToolInputError("Write overrides as Element:+state, for example Fe:+3,O:-2.")
        symbol, raw = chunk.split(":", 1)
        symbol = symbol.strip()
        if symbol not in ELEMENTS:
            raise ToolInputError(f"Unknown element symbol: {symbol}")
        try:
            values[symbol] = int(raw.strip())
        except ValueError as exc:
            raise ToolInputError(f"Oxidation state for {symbol} must be an integer.") from exc
    return values


@register(
    "chem-oxidation-state",
    domain=DOMAIN,
    level="core",
    category="atomic-structure",
    name="Oxidation States",
    description="Assigns oxidation states from formula composition and common rules, solving for a target element.",
    fields=[
        ToolField("formula", "Chemical formula", "text", required=True, default="KMnO4"),
        ToolField("target", "Target element", "text", required=True, default="Mn"),
        ToolField("known", "Known states (optional)", "text", default="", placeholder="e.g. O:-2,H:+1"),
        ToolField("charge", "Overall species charge", "number", default=0),
    ],
)
def oxidation_state(data: dict) -> dict:
    formula = text_input(data, "formula", required=True)
    target = text_input(data, "target", required=True)
    counts = parse_formula(formula)
    if target not in counts:
        raise ToolInputError(f"{target} is not present in {formula}.")
    overrides = _parse_oxidation_overrides(text_input(data, "known", default=""))
    overall = number(data, "charge", default=0)
    states: dict[str, int] = {}
    for symbol in counts:
        if symbol in overrides:
            states[symbol] = overrides[symbol]
        elif symbol != target:
            default = _default_oxidation(symbol)
            if default is None:
                raise ToolInputError(f"Provide a known oxidation state for {symbol}.")
            states[symbol] = default
    if target not in states:
        residual = overall - sum(states[symbol] * counts[symbol] for symbol in states)
        if residual % counts[target] != 0:
            raise ToolInputError("The residual charge is not divisible by the target atom count; provide more known states.")
        states[target] = int(round(residual / counts[target]))
    total = sum(states[symbol] * counts[symbol] for symbol in counts)
    if abs(total - overall) > 1e-9:
        raise ToolInputError(f"The assigned states sum to {total}, not the overall charge {fmt(overall)}.")
    rows = [[symbol, counts[symbol], states[symbol], states[symbol] * counts[symbol]] for symbol in counts]
    return result(
        f"Oxidation state of {target} in {formula} is {states[target]:+d}.",
        formula="Σ (oxidation state × atom count) = overall charge",
        steps=[f"Assign common states to the other elements.", f"Solve for {target}: ({fmt(overall)} − Σ other contributions) / {counts[target]}."],
        table={"columns": ["Element", "Atoms", "Oxidation state", "Contribution"], "rows": rows},
        data={"states": states, "target_state": states[target], "total_charge": total},
        assumptions=["Common rules are used for the non-target elements; provide overrides for unusual bonding such as peroxides or metal hydrides."],
    )


@register(
    "chem-significant-figures",
    domain=DOMAIN,
    level="core",
    category="measurement",
    name="Significant Figures",
    description="Rounds a measured value to a chosen number of significant figures and reports scientific notation.",
    fields=[
        ToolField("value", "Measured value", "text", required=True, default="0.004560"),
        ToolField("sig_figs", "Significant figures", "number", required=True, default=3, min=1, max=15),
    ],
)
def significant_figures(data: dict) -> dict:
    import decimal

    text = text_input(data, "value", required=True).replace(",", "")
    count = integer(data, "sig_figs", required=True, min_value=1, max_value=15)
    if not re.match(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$", text):
        raise ToolInputError("Provide a plain decimal or scientific-notation number.")
    try:
        value = decimal.Decimal(text)
    except decimal.InvalidOperation as exc:
        raise ToolInputError("The value could not be parsed.") from exc
    if value == 0:
        rounded = decimal.Decimal(0)
        places = count - 1
    else:
        exponent = value.copy_abs().adjusted()
        quantum = decimal.Decimal(1).scaleb(exponent - count + 1)
        rounded = value.quantize(quantum, rounding=decimal.ROUND_HALF_UP)
        places = max(0, -quantum.as_tuple().exponent)
    plain = f"{rounded:.{places}f}"
    scientific = f"{rounded:.{count - 1}e}"
    return result(
        f"{text} rounded to {count} significant figure(s) = {plain} = {scientific}.",
        formula="Round at the digit determined by the requested significant-figure count.",
        data={"rounded": str(rounded), "plain": plain, "scientific": scientific, "sig_figs": count},
        assumptions=["Standard half-up rounding is used; trailing zeros shown are significant."],
    )


@register(
    "chem-equation-balancer",
    domain=DOMAIN,
    level="advanced",
    category="stoichiometry",
    name="Equation Balancer",
    description="Balances a chemical equation by linear algebra and verifies atom conservation.",
    fields=[ToolField("equation", "Unbalanced equation", "text", required=True, default="Fe + O2 -> Fe2O3")],
)
def equation_balancer(data: dict) -> dict:
    equation = text_input(data, "equation", required=True)
    reactants, products = parse_equation(equation)
    balanced = balance_species(reactants, products)
    left = balanced[: len(reactants)]
    right = balanced[len(reactants):]
    elements = sorted({symbol for species in balanced for symbol in species["counts"]})
    rows = []
    for element in elements:
        left_total = sum(species["coefficient"] * species["counts"].get(element, 0) for species in left)
        right_total = sum(species["coefficient"] * species["counts"].get(element, 0) for species in right)
        rows.append([element, left_total, right_total, "✓" if left_total == right_total else "✗"])
    return result(
        f"Balanced equation: {_equation_text(balanced, len(reactants))}.",
        formula="Solve the element-conservation matrix for the smallest positive integer null vector.",
        table={"columns": ["Element", "Reactants", "Products", "Balanced"], "rows": rows},
        data={"balanced_equation": _equation_text(balanced, len(reactants)), "coefficients": [species["coefficient"] for species in balanced]},
        assumptions=["Only integer stoichiometric coefficients are reported."],
    )


@register(
    "chem-titration",
    domain=DOMAIN,
    level="advanced",
    category="acid-base",
    name="Acid–Base Titration",
    description="Computes equivalence volume and pH during a strong- or weak-acid titration with a strong base.",
    fields=[
        ToolField("acid_type", "Acid type", "select", default="strong", options=[{"value": "strong", "label": "Strong acid"}, {"value": "weak", "label": "Weak monoprotic acid"}]),
        ToolField("acid_conc", "Acid concentration (mol/L)", "number", required=True, default=0.1, min=1e-12),
        ToolField("acid_volume", "Acid volume (mL)", "number", required=True, default=25, min=1e-12),
        ToolField("base_conc", "Base concentration (mol/L)", "number", required=True, default=0.1, min=1e-12),
        ToolField("added_volume", "Base added (mL)", "number", required=True, default=10, min=0),
        ToolField("ka", "Weak acid Ka", "number", default=1.8e-5, min=1e-14),
    ],
)
def titration(data: dict) -> dict:
    acid_type = choose(data.get("acid_type"), ["strong", "weak"], label="Acid type", default="strong")
    acid_conc = number(data, "acid_conc", required=True, min_value=1e-12)
    acid_volume = number(data, "acid_volume", required=True, min_value=1e-12)
    base_conc = number(data, "base_conc", required=True, min_value=1e-12)
    added = number(data, "added_volume", required=True, min_value=0)
    ka = number(data, "ka", default=1.8e-5, min_value=1e-14)
    acid_moles = acid_conc * acid_volume / 1000
    base_moles = base_conc * added / 1000
    equivalence_ml = acid_moles / base_conc * 1000
    total_liters = (acid_volume + added) / 1000
    if added == 0 and acid_type == "weak":
        h = math.sqrt(ka * acid_conc)
        ph = -math.log10(h)
        region = "initial weak acid"
    elif base_moles < acid_moles:
        remaining = (acid_moles - base_moles) / total_liters
        if acid_type == "weak":
            conjugate = base_moles / total_liters
            ph = -math.log10(ka) + math.log10(conjugate / remaining)
            region = "buffer region"
        else:
            ph = -math.log10(remaining)
            region = "acid excess"
    elif abs(base_moles - acid_moles) < 1e-15:
        if acid_type == "weak":
            conjugate = acid_moles / total_liters
            kb = KW / ka
            oh = math.sqrt(kb * conjugate)
            ph = 14 + math.log10(oh)
            region = "equivalence (hydrolysis)"
        else:
            ph = 7.0
            region = "equivalence"
    else:
        excess = (base_moles - acid_moles) / total_liters
        poh = -math.log10(excess)
        ph = 14 - poh
        region = "base excess"
    return result(
        f"Equivalence at {fmt(equivalence_ml, 4)} mL; after {fmt(added, 4)} mL, pH = {fmt(ph, 4)} ({region}).",
        formula="n = cV; strong: pH = −log[H⁺]; weak buffer: pH = pKa + log([A⁻]/[HA])",
        table={"columns": ["Quantity", "Value"], "rows": [["Acid moles", fmt(acid_moles, 6)], ["Base moles", fmt(base_moles, 6)], ["Equivalence volume (mL)", fmt(equivalence_ml, 4)], ["pH", fmt(ph, 4)], ["Region", region]]},
        data={"equivalence_ml": equivalence_ml, "ph": ph, "region": region},
        assumptions=["Strong base, monoprotic acid, 25 °C, and ideal dilute-solution behavior."],
    )


@register(
    "chem-polyprotic-ph",
    domain=DOMAIN,
    level="advanced",
    category="acid-base",
    name="Polyprotic Acid pH",
    description="Solves the charge balance for a diprotic acid and reports species fractions.",
    fields=[
        ToolField("concentration", "Analytical concentration (mol/L)", "number", required=True, default=0.1, min=1e-12),
        ToolField("ka1", "Ka1", "number", required=True, default=4.3e-7, min=1e-14),
        ToolField("ka2", "Ka2", "number", required=True, default=4.7e-11, min=1e-14),
    ],
)
def polyprotic_ph(data: dict) -> dict:
    concentration = number(data, "concentration", required=True, min_value=1e-12)
    ka1 = number(data, "ka1", required=True, min_value=1e-14)
    ka2 = number(data, "ka2", required=True, min_value=1e-14)
    def residual(log_h: float) -> float:
        h = 10 ** log_h
        denominator = h * h + ka1 * h + ka1 * ka2
        alpha1 = ka1 * h / denominator
        alpha2 = ka1 * ka2 / denominator
        return h - KW / h - concentration * (alpha1 + 2 * alpha2)
    try:
        log_h = optimize.brentq(residual, -14.0, 1.0, xtol=1e-14)
    except ValueError as exc:
        raise ToolInputError("No charge-balance solution was found; check the Ka values.") from exc
    h = 10 ** log_h
    denominator = h * h + ka1 * h + ka1 * ka2
    alpha0 = h * h / denominator
    alpha1 = ka1 * h / denominator
    alpha2 = ka1 * ka2 / denominator
    return result(
        f"pH = {fmt(-math.log10(h), 4)}; H₂A {pct(alpha0)}, HA⁻ {pct(alpha1)}, A²⁻ {pct(alpha2)}.",
        formula="Charge balance: [H⁺] = [OH⁻] + C(α₁ + 2α₂)",
        table={"columns": ["Species", "Fraction"], "rows": [["H₂A", pct(alpha0)], ["HA⁻", pct(alpha1)], ["A²⁻", pct(alpha2)]]},
        data={"ph": -math.log10(h), "h": h, "alpha0": alpha0, "alpha1": alpha1, "alpha2": alpha2},
        assumptions=["Diprotic acid with no other ions, activities approximated by concentrations, 25 °C."],
    )


@register(
    "chem-ksp",
    domain=DOMAIN,
    level="advanced",
    category="equilibrium",
    name="Solubility Product",
    description="Computes molar solubility from Ksp, including a common-ion effect.",
    fields=[
        ToolField("cation_coeff", "Cation stoichiometric coefficient", "number", required=True, default=1, min=1, max=10),
        ToolField("anion_coeff", "Anion stoichiometric coefficient", "number", required=True, default=1, min=1, max=10),
        ToolField("ksp", "Ksp", "number", required=True, default=1.8e-10, min=1e-300),
        ToolField("common_ion", "Common-ion concentration (mol/L)", "number", default=0, min=0),
        ToolField("common_on", "Common ion is", "select", default="anion", options=[{"value": "anion", "label": "Anion"}, {"value": "cation", "label": "Cation"}]),
    ],
)
def ksp(data: dict) -> dict:
    a = integer(data, "cation_coeff", required=True, min_value=1, max_value=10)
    b = integer(data, "anion_coeff", required=True, min_value=1, max_value=10)
    ksp_value = number(data, "ksp", required=True, min_value=1e-300)
    common = number(data, "common_ion", default=0, min_value=0)
    common_on = choose(data.get("common_on"), ["anion", "cation"], label="Common ion", default="anion")
    if common <= 0:
        solubility = (ksp_value / (a ** a * b ** b)) ** (1 / (a + b))
    else:
        def residual(s: float) -> float:
            cation = a * s + (common if common_on == "cation" else 0)
            anion = b * s + (common if common_on == "anion" else 0)
            return cation ** a * anion ** b - ksp_value
        upper = 1.0
        while residual(upper) < 0 and upper < 1e12:
            upper *= 10
        solubility = optimize.brentq(residual, 0.0, upper, xtol=1e-18)
    cation_conc = a * solubility + (common if common_on == "cation" else 0)
    anion_conc = b * solubility + (common if common_on == "anion" else 0)
    return result(
        f"Molar solubility = {fmt(solubility, 6)} mol/L; [cation] = {fmt(cation_conc, 6)} M, [anion] = {fmt(anion_conc, 6)} M.",
        formula="Ksp = [cation]^a[anion]^b; no common ion: s = (Ksp/(a^a b^b))^(1/(a+b))",
        data={"solubility": solubility, "cation": cation_conc, "anion": anion_conc, "ksp": ksp_value},
        assumptions=["The solid is pure, the solution is saturated, and activity coefficients are ignored."],
    )


@register(
    "chem-nernst",
    domain=DOMAIN,
    level="advanced",
    category="electrochemistry",
    name="Nernst Equation",
    description="Computes cell potential at non-standard conditions and the corresponding Gibbs free energy.",
    fields=[
        ToolField("standard_potential", "Standard cell potential E° (V)", "number", required=True, default=1.1),
        ToolField("electrons", "Electrons transferred n", "number", required=True, default=2, min=1, max=20),
        ToolField("reaction_quotient", "Reaction quotient Q", "number", required=True, default=1, min=1e-300),
        ToolField("temperature", "Temperature (°C)", "number", default=25),
    ],
)
def nernst(data: dict) -> dict:
    standard = number(data, "standard_potential", required=True)
    electrons = integer(data, "electrons", required=True, min_value=1, max_value=20)
    quotient = number(data, "reaction_quotient", required=True, min_value=1e-300)
    temperature = number(data, "temperature", default=25) + 273.15
    require(temperature > 0, "Temperature must be above absolute zero.")
    potential = standard - R_GAS * temperature / (electrons * FARADAY) * math.log(quotient)
    delta_g = -electrons * FARADAY * potential / 1000
    return result(
        f"E = {fmt(potential, 6)} V; ΔG = {fmt(delta_g, 6)} kJ/mol.",
        formula="E = E° − (RT/nF)lnQ; ΔG = −nFE",
        table={"columns": ["Quantity", "Value"], "rows": [["E° (V)", fmt(standard, 6)], ["E (V)", fmt(potential, 6)], ["ΔG (kJ/mol)", fmt(delta_g, 6)]]},
        data={"potential": potential, "delta_g_kj": delta_g, "temperature_k": temperature},
        assumptions=["The cell operates reversibly with activities approximated by the supplied reaction quotient."],
    )


@register(
    "chem-electrolysis",
    domain=DOMAIN,
    level="advanced",
    category="electrochemistry",
    name="Electrolysis",
    description="Applies Faraday's laws to compute deposited mass or the time required for electrolysis.",
    fields=[
        ToolField("mode", "Solve for", "select", default="mass", options=[{"value": "mass", "label": "Deposited mass"}, {"value": "time", "label": "Required time"}]),
        ToolField("current", "Current (A)", "number", required=True, default=2, min=1e-12),
        ToolField("time", "Time (s)", "number", default=3600, min=1e-12),
        ToolField("electrons", "Electrons per ion n", "number", required=True, default=2, min=1, max=8),
        ToolField("molar_mass", "Molar mass (g/mol)", "number", required=True, default=63.546, min=1e-9),
        ToolField("mass", "Target mass (g)", "number", default=2.37, min=1e-12),
    ],
)
def electrolysis(data: dict) -> dict:
    mode = choose(data.get("mode"), ["mass", "time"], label="Mode", default="mass")
    current = number(data, "current", required=True, min_value=1e-12)
    electrons = integer(data, "electrons", required=True, min_value=1, max_value=8)
    molar_mass = number(data, "molar_mass", required=True, min_value=1e-9)
    if mode == "mass":
        time = number(data, "time", default=3600, min_value=1e-12)
        charge = current * time
        moles_electrons = charge / FARADAY
        moles_substance = moles_electrons / electrons
        mass = moles_substance * molar_mass
        return result(
            f"{fmt(mass, 6)} g deposited in {fmt(time, 4)} s at {fmt(current, 4)} A.",
            formula="Q = It; n(e⁻) = Q/F; n(substance) = n(e⁻)/n; m = nM",
            data={"mass": mass, "charge": charge, "moles_electrons": moles_electrons, "moles_substance": moles_substance},
        )
    mass = number(data, "mass", default=2.37, min_value=1e-12)
    moles_substance = mass / molar_mass
    moles_electrons = moles_substance * electrons
    charge = moles_electrons * FARADAY
    time = charge / current
    return result(
        f"Time required = {fmt(time, 4)} s ({fmt(time / 3600, 4)} h) at {fmt(current, 4)} A.",
        formula="t = n·n(e⁻)·F/I = (m/M)·n·F/I",
        data={"time": time, "charge": charge, "moles_electrons": moles_electrons},
    )


@register(
    "chem-clausius-clapeyron",
    domain=DOMAIN,
    level="advanced",
    category="phase-equilibria",
    name="Clausius–Clapeyron",
    description="Relates vapor pressure and temperature, or extracts an enthalpy of vaporization.",
    fields=[
        ToolField("mode", "Solve for", "select", default="pressure", options=[
            {"value": "pressure", "label": "P₂ at T₂"},
            {"value": "temperature", "label": "T₂ at P₂"},
            {"value": "enthalpy", "label": "ΔH_vap from two points"},
        ]),
        ToolField("p1", "P₁ (kPa)", "number", required=True, default=2.34, min=1e-12),
        ToolField("t1", "T₁ (°C)", "number", required=True, default=20),
        ToolField("p2", "P₂ (kPa)", "number", default=101.325, min=1e-12),
        ToolField("t2", "T₂ (°C)", "number", default=100),
        ToolField("enthalpy", "ΔH_vap (kJ/mol)", "number", default=40.7, min=1e-12),
    ],
)
def clausius_clapeyron(data: dict) -> dict:
    mode = choose(data.get("mode"), ["pressure", "temperature", "enthalpy"], label="Mode", default="pressure")
    p1 = number(data, "p1", required=True, min_value=1e-12)
    t1 = number(data, "t1", required=True) + 273.15
    require(t1 > 0, "T₁ must be above absolute zero.")
    enthalpy = number(data, "enthalpy", default=40.7, min_value=1e-12) * 1000
    if mode == "pressure":
        t2 = number(data, "t2", default=100) + 273.15
        require(t2 > 0, "T₂ must be above absolute zero.")
        p2 = p1 * math.exp(-enthalpy / R_GAS * (1 / t2 - 1 / t1))
        return result(
            f"P₂ = {fmt(p2, 6)} kPa at {fmt(t2 - 273.15, 4)} °C (from P₁ = {fmt(p1, 6)} kPa at {fmt(t1 - 273.15, 4)} °C).",
            formula="ln(P₂/P₁) = −(ΔH_vap/R)(1/T₂ − 1/T₁)",
            data={"pressure": p2, "pressure_kpa": p2, "temperature_k": t2},
        )
    if mode == "temperature":
        p2 = number(data, "p2", default=101.325, min_value=1e-12)
        inverse = 1 / t1 - R_GAS * math.log(p2 / p1) / enthalpy
        require(inverse > 0, "The supplied values give a non-physical temperature.")
        t2 = 1 / inverse
        return result(
            f"T₂ = {fmt(t2, 4)} K ({fmt(t2 - 273.15, 4)} °C) at P₂ = {fmt(p2, 6)} kPa.",
            formula="1/T₂ = 1/T₁ − (R/ΔH_vap)ln(P₂/P₁)",
            data={"temperature_k": t2, "temperature_c": t2 - 273.15},
        )
    p2 = number(data, "p2", default=101.325, min_value=1e-12)
    t2 = number(data, "t2", default=100) + 273.15
    require(abs(1 / t2 - 1 / t1) > 1e-12, "T₁ and T₂ must differ.")
    enthalpy = -R_GAS * math.log(p2 / p1) / (1 / t2 - 1 / t1)
    return result(
        f"ΔH_vap = {fmt(enthalpy / 1000, 6)} kJ/mol.",
        formula="ΔH_vap = −R·ln(P₂/P₁)/(1/T₂ − 1/T₁)",
        data={"enthalpy_kj": enthalpy / 1000, "enthalpy_j": enthalpy},
    )


_VSEPR = {
    (2, 0): ("linear", "180°", "sp"),
    (3, 0): ("trigonal planar", "120°", "sp²"),
    (3, 1): ("bent", "≈120°", "sp²"),
    (4, 0): ("tetrahedral", "109.5°", "sp³"),
    (4, 1): ("trigonal pyramidal", "≈107°", "sp³"),
    (4, 2): ("bent", "≈104.5°", "sp³"),
    (5, 0): ("trigonal bipyramidal", "90° and 120°", "sp³d"),
    (5, 1): ("seesaw", "≈90°, ≈120°", "sp³d"),
    (5, 2): ("T-shaped", "≈90°", "sp³d"),
    (5, 3): ("linear", "180°", "sp³d"),
    (6, 0): ("octahedral", "90°", "sp³d²"),
    (6, 1): ("square pyramidal", "≈90°", "sp³d²"),
    (6, 2): ("square planar", "90°", "sp³d²"),
}


@register(
    "chem-vsepr",
    domain=DOMAIN,
    level="advanced",
    category="structure",
    name="VSEPR Geometry",
    description="Predicts electron-domain and molecular geometry, bond angle, and hybridization from steric number.",
    fields=[
        ToolField("steric_number", "Electron domains (steric number)", "number", required=True, default=4, min=2, max=6),
        ToolField("lone_pairs", "Lone pairs on central atom", "number", required=True, default=0, min=0, max=3),
    ],
)
def vsepr(data: dict) -> dict:
    steric = integer(data, "steric_number", required=True, min_value=2, max_value=6)
    lone_pairs = integer(data, "lone_pairs", required=True, min_value=0, max_value=3)
    require(lone_pairs <= steric - 2, "At least two bonding domains are required.")
    geometry, angle, hybridization = _VSEPR[(steric, lone_pairs)]
    domains = steric - lone_pairs
    return result(
        f"Electron-domain geometry {_VSEPR[(steric, 0)][0]}; molecular geometry {geometry}; bond angle {angle}; hybridization {hybridization}.",
        formula="Steric number = bonding domains + lone pairs; VSEPR minimizes electron-pair repulsion.",
        table={"columns": ["Property", "Value"], "rows": [["Electron domains", steric], ["Bonding domains", domains], ["Lone pairs", lone_pairs], ["Molecular geometry", geometry], ["Ideal angle", angle], ["Hybridization", hybridization]]},
        data={"geometry": geometry, "angle": angle, "hybridization": hybridization, "bonding_domains": domains},
        assumptions=["Simplified VSEPR model for a single central atom; lone-pair repulsion and multiple bonds are treated qualitatively."],
    )


@register(
    "chem-integrated-rate",
    domain=DOMAIN,
    level="advanced",
    category="kinetics",
    name="Integrated Rate Law",
    description="Solves concentration at a given time or the time required to reach a target concentration.",
    fields=[
        ToolField("order", "Reaction order", "select", required=True, default="1", options=[{"value": "0", "label": "Zero order"}, {"value": "1", "label": "First order"}, {"value": "2", "label": "Second order"}]),
        ToolField("rate_constant", "Rate constant k", "number", required=True, default=0.05, min=0),
        ToolField("initial", "Initial concentration (mol/L)", "number", required=True, default=1, min=1e-15),
        ToolField("time", "Time (s)", "number", default=20, min=0),
        ToolField("target", "Target concentration (mol/L)", "number", default=0.25, min=1e-15),
        ToolField("mode", "Solve for", "select", default="concentration", options=[{"value": "concentration", "label": "Concentration at time t"}, {"value": "time", "label": "Time to target concentration"}]),
    ],
)
def integrated_rate(data: dict) -> dict:
    order = choose(data.get("order"), ["0", "1", "2"], label="Order", default="1")
    k = number(data, "rate_constant", required=True, min_value=0)
    initial = number(data, "initial", required=True, min_value=1e-15)
    time = number(data, "time", default=20, min_value=0)
    target = number(data, "target", default=0.25, min_value=1e-15)
    mode = choose(data.get("mode"), ["concentration", "time"], label="Mode", default="concentration")
    require(k > 0, "The rate constant must be positive.")
    require(target <= initial, "The target concentration cannot exceed the initial concentration.")
    if order == "0":
        if mode == "concentration":
            concentration = max(0.0, initial - k * time)
            summary = f"[A] = {fmt(concentration, 6)} mol/L after {fmt(time, 4)} s."
        else:
            time = (initial - target) / k
            concentration = target
            summary = f"Time to reach {fmt(target, 6)} mol/L = {fmt(time, 6)} s."
        formula = "[A] = [A]₀ − kt; t = ([A]₀ − [A])/k"
    elif order == "1":
        if mode == "concentration":
            concentration = initial * math.exp(-k * time)
            summary = f"[A] = {fmt(concentration, 6)} mol/L after {fmt(time, 4)} s."
        else:
            time = math.log(initial / target) / k
            concentration = target
            summary = f"Time to reach {fmt(target, 6)} mol/L = {fmt(time, 6)} s."
        formula = "ln[A] = ln[A]₀ − kt; t = ln([A]₀/[A])/k"
    else:
        if mode == "concentration":
            concentration = 1 / (1 / initial + k * time)
            summary = f"[A] = {fmt(concentration, 6)} mol/L after {fmt(time, 4)} s."
        else:
            time = (1 / target - 1 / initial) / k
            concentration = target
            summary = f"Time to reach {fmt(target, 6)} mol/L = {fmt(time, 6)} s."
        formula = "1/[A] = 1/[A]₀ + kt; t = (1/[A] − 1/[A]₀)/k"
    half_life = (initial / (2 * k) if order == "0" else math.log(2) / k if order == "1" else 1 / (k * initial))
    return result(
        summary,
        formula=formula,
        data={"order": int(order), "concentration": concentration, "time": time, "half_life": half_life},
        assumptions=["Constant temperature and a rate law of the selected order in one reactant."],
    )


@register(
    "chem-equilibrium-ice",
    domain=DOMAIN,
    level="advanced",
    category="equilibrium",
    name="Equilibrium ICE Table",
    description="Solves a one-reactant/one-product equilibrium with an ICE table and reports the extent of reaction.",
    fields=[
        ToolField("reactant_coeff", "Reactant coefficient a", "number", required=True, default=1, min=1, max=10),
        ToolField("product_coeff", "Product coefficient b", "number", required=True, default=1, min=1, max=10),
        ToolField("initial_reactant", "Initial reactant concentration (mol/L)", "number", required=True, default=0.1, min=1e-12),
        ToolField("initial_product", "Initial product concentration (mol/L)", "number", default=0, min=0),
        ToolField("keq", "Equilibrium constant K", "number", required=True, default=4.0, min=1e-300),
    ],
)
def equilibrium_ice(data: dict) -> dict:
    a = integer(data, "reactant_coeff", required=True, min_value=1, max_value=10)
    b = integer(data, "product_coeff", required=True, min_value=1, max_value=10)
    initial_a = number(data, "initial_reactant", required=True, min_value=1e-12)
    initial_b = number(data, "initial_product", default=0, min_value=0)
    keq = number(data, "keq", required=True, min_value=1e-300)
    upper = initial_a / a - 1e-15
    if upper <= 0:
        raise ToolInputError("The initial reactant concentration is too small for the coefficient.")
    def residual(x: float) -> float:
        reactant = initial_a - a * x
        product = initial_b + b * x
        if reactant <= 0 or product <= 0:
            return 1e300
        return math.log(product ** b / reactant ** a) - math.log(keq)
    low_value = residual(1e-18)
    high_value = residual(upper)
    if abs(low_value) < 1e-12:
        extent = 0.0
    elif low_value * high_value > 0:
        raise ToolInputError("No equilibrium extent was bracketed; check the initial concentrations and K.")
    else:
        extent = optimize.brentq(residual, 1e-18, upper, xtol=1e-15)
    reactant_eq = initial_a - a * extent
    product_eq = initial_b + b * extent
    conversion = extent * a / initial_a
    return result(
        f"x = {fmt(extent, 6)} mol/L; [reactant] = {fmt(reactant_eq, 6)} M, [product] = {fmt(product_eq, 6)} M; reactant consumed {pct(conversion)}.",
        formula="K = [product]^b/[reactant]^a; ICE: reactant = [A]₀ − ax, product = [B]₀ + bx",
        table={"columns": ["Species", "Initial", "Change", "Equilibrium"], "rows": [["Reactant", fmt(initial_a, 6), fmt(-a * extent, 6), fmt(reactant_eq, 6)], ["Product", fmt(initial_b, 6), fmt(b * extent, 6), fmt(product_eq, 6)]]},
        data={"extent": extent, "reactant_eq": reactant_eq, "product_eq": product_eq, "conversion": conversion},
        assumptions=["Single equilibrium with stoichiometry a reactant → b product, ideal solution, constant temperature."],
    )


@register(
    "chem-hydrogen-spectra",
    domain=DOMAIN,
    level="expert",
    category="spectroscopy",
    name="Hydrogen Emission Spectrum",
    description="Computes the wavelength, frequency, and photon energy of a hydrogen electronic transition.",
    fields=[
        ToolField("n_lower", "Lower level n₁", "number", required=True, default=2, min=1, max=20),
        ToolField("n_upper", "Upper level n₂", "number", required=True, default=3, min=2, max=20),
    ],
)
def hydrogen_spectra(data: dict) -> dict:
    n1 = integer(data, "n_lower", required=True, min_value=1, max_value=20)
    n2 = integer(data, "n_upper", required=True, min_value=2, max_value=20)
    require(n2 > n1, "The upper level must be greater than the lower level.")
    rydberg = 1.0973731568508e7
    inverse_wavelength = rydberg * (1 / n1 ** 2 - 1 / n2 ** 2)
    wavelength = 1 / inverse_wavelength
    frequency = const.c * inverse_wavelength
    energy_j = const.h * frequency
    energy_ev = energy_j / const.e
    series = {1: "Lyman", 2: "Balmer", 3: "Paschen", 4: "Brackett", 5: "Pfund", 6: "Humphreys"}.get(n1, "higher series")
    return result(
        f"{series} transition n = {n2} → {n1}: λ = {fmt(wavelength * 1e9, 4)} nm, E = {fmt(energy_ev, 6)} eV.",
        formula="1/λ = R_H(1/n₁² − 1/n₂²); E = hc/λ",
        data={"wavelength_nm": wavelength * 1e9, "frequency_hz": frequency, "energy_ev": energy_ev, "series": series},
        assumptions=["The hydrogen atom is isolated and non-relativistic; reduced-mass corrections are included in R_H."],
    )


@register(
    "chem-huckel-mo",
    domain=DOMAIN,
    level="expert",
    category="quantum-chemistry",
    name="Hückel Molecular Orbitals",
    description="Computes π-orbital energies and the HOMO–LUMO gap for a linear conjugated polyene.",
    fields=[ToolField("carbons", "Number of conjugated carbons", "number", required=True, default=6, min=2, max=20)],
)
def huckel_mo(data: dict) -> dict:
    n = integer(data, "carbons", required=True, min_value=2, max_value=20)
    energies = [2 * math.cos(k * math.pi / (n + 1)) for k in range(1, n + 1)]
    full_orbitals = n // 2
    has_unpaired = n % 2
    occupied_energy = 2 * sum(energies[:full_orbitals])
    if has_unpaired:
        occupied_energy += energies[full_orbitals]
    total_pi = n + occupied_energy
    delocalization = n - occupied_energy
    rows = []
    for index, energy in enumerate(energies, start=1):
        if index <= full_orbitals:
            occupancy = 2
        elif has_unpaired and index == full_orbitals + 1:
            occupancy = 1
        else:
            occupancy = 0
        rows.append([index, fmt(energy, 6), occupancy])
    homo = energies[full_orbitals] if has_unpaired else energies[full_orbitals - 1]
    lumo = energies[full_orbitals + 1] if has_unpaired and full_orbitals + 1 < n else energies[full_orbitals]
    gap = lumo - homo
    return result(
        f"Linear C{n} polyene: HOMO = {fmt(homo, 6)}β, LUMO = {fmt(lumo, 6)}β, gap = {fmt(gap, 6)}|β|; delocalization energy {fmt(delocalization, 6)}|β|.",
        formula="E_k = α + 2β cos(kπ/(N+1)); gap = E_LUMO − E_HOMO",
        table={"columns": ["Orbital k", "Energy (β units)", "Electrons"], "rows": rows},
        data={"energies": energies, "homo": homo, "lumo": lumo, "gap": gap, "delocalization": delocalization, "total_pi": total_pi},
        assumptions=["Hückel approximation: carbon 2p orbitals only, equal Coulomb α and resonance β, neglected overlap."],
        warnings=["The result is qualitative and does not include electron–electron correlation."],
    )


@register(
    "chem-gibbs-equilibrium",
    domain=DOMAIN,
    level="expert",
    category="thermochemistry",
    name="Gibbs Free Energy & K",
    description="Computes ΔG at a temperature, the equilibrium constant, and spontaneity from ΔH and ΔS.",
    fields=[
        ToolField("delta_h", "ΔH (kJ/mol)", "number", required=True, default=-92.4),
        ToolField("delta_s", "ΔS (J/mol·K)", "number", required=True, default=-198.3),
        ToolField("temperature", "Temperature (°C)", "number", default=25),
    ],
)
def gibbs_equilibrium(data: dict) -> dict:
    delta_h = number(data, "delta_h", required=True)
    delta_s = number(data, "delta_s", required=True)
    temperature = number(data, "temperature", default=25) + 273.15
    require(temperature > 0, "Temperature must be above absolute zero.")
    delta_g = delta_h - temperature * delta_s / 1000
    exponent = -delta_g * 1000 / (R_GAS * temperature)
    clamped = max(-700.0, min(700.0, exponent))
    equilibrium = math.exp(clamped)
    nature = "spontaneous" if delta_g < 0 else "non-spontaneous" if delta_g > 0 else "at equilibrium"
    crossover = delta_h / (delta_s / 1000) if delta_s != 0 else None
    return result(
        f"ΔG = {fmt(delta_g, 6)} kJ/mol at {fmt(temperature - 273.15, 4)} °C; K = {fmt(equilibrium, 6)}; {nature}.",
        formula="ΔG = ΔH − TΔS; K = e^(−ΔG/RT)",
        table={"columns": ["Quantity", "Value"], "rows": [["ΔH (kJ/mol)", fmt(delta_h, 6)], ["ΔS (J/mol·K)", fmt(delta_s, 6)], ["ΔG (kJ/mol)", fmt(delta_g, 6)], ["K", fmt(equilibrium, 6)], ["Crossover T (K)", fmt(crossover, 4) if crossover else "—"]]},
        data={"delta_g_kj": delta_g, "equilibrium_constant": equilibrium, "crossover_k": crossover, "nature": nature},
        assumptions=["ΔH and ΔS are treated as constant over the temperature range."],
        warnings=["K was clamped when the exponent exceeded the floating-point range."] if exponent != clamped else [],
    )


@register(
    "chem-bomb-calorimetry",
    domain=DOMAIN,
    level="expert",
    category="thermochemistry",
    name="Bomb Calorimetry",
    description="Computes heat released and molar enthalpy of combustion from a bomb-calorimeter temperature rise.",
    fields=[
        ToolField("heat_capacity", "Calorimeter heat capacity C (kJ/K)", "number", required=True, default=10, min=1e-9),
        ToolField("delta_t", "Temperature rise ΔT (K)", "number", required=True, default=2.5),
        ToolField("sample_mass", "Sample mass (g)", "number", required=True, default=1, min=1e-9),
        ToolField("molar_mass", "Sample molar mass (g/mol)", "number", required=True, default=180.16, min=1e-9),
    ],
)
def bomb_calorimetry(data: dict) -> dict:
    heat_capacity = number(data, "heat_capacity", required=True, min_value=1e-9)
    delta_t = number(data, "delta_t", required=True)
    sample_mass = number(data, "sample_mass", required=True, min_value=1e-9)
    molar_mass = number(data, "molar_mass", required=True, min_value=1e-9)
    heat_released = heat_capacity * delta_t
    heat_per_gram = heat_released / sample_mass
    moles = sample_mass / molar_mass
    molar_delta_u = -heat_released / moles
    return result(
        f"Heat released = {fmt(heat_released, 6)} kJ; ΔU_combustion = {fmt(molar_delta_u, 6)} kJ/mol at constant volume.",
        formula="q_v = C_cal·ΔT; ΔU_comb = −q_v/n; n = m/M",
        table={"columns": ["Quantity", "Value"], "rows": [["Heat released (kJ)", fmt(heat_released, 6)], ["Heat per gram (kJ/g)", fmt(heat_per_gram, 6)], ["Moles", fmt(moles, 6)], ["ΔU_comb (kJ/mol)", fmt(molar_delta_u, 6)]]},
        data={"heat_released_kj": heat_released, "molar_internal_energy_kj": molar_delta_u, "moles": moles},
        assumptions=["Bomb calorimetry runs at constant volume, so the measured heat is q_v = ΔU (internal energy), not ΔH. ΔH = ΔU + Δn_g·RT requires the change in moles of gas."],
    )


@register(
    "chem-ir-frequency",
    domain=DOMAIN,
    level="expert",
    category="spectroscopy",
    name="IR Harmonic Frequency",
    description="Computes the harmonic stretching frequency and wavenumber for a diatomic bond.",
    fields=[
        ToolField("mass1", "Atom 1 mass (u)", "number", required=True, default=12.011, min=1e-6),
        ToolField("mass2", "Atom 2 mass (u)", "number", required=True, default=15.999, min=1e-6),
        ToolField("force_constant", "Bond force constant k (N/m)", "number", required=True, default=1900, min=1e-9),
    ],
)
def ir_frequency(data: dict) -> dict:
    mass1 = number(data, "mass1", required=True, min_value=1e-6)
    mass2 = number(data, "mass2", required=True, min_value=1e-6)
    force_constant = number(data, "force_constant", required=True, min_value=1e-9)
    atomic_mass = 1.66053906660e-27
    reduced = mass1 * mass2 / (mass1 + mass2) * atomic_mass
    frequency = math.sqrt(force_constant / reduced) / (2 * math.pi)
    wavenumber_m = frequency / const.c
    wavenumber_cm = wavenumber_m / 100
    wavelength = 1 / wavenumber_m
    energy = const.h * frequency * AVOGADRO / 1000
    return result(
        f"ν = {fmt(frequency, 6)} Hz; wavenumber = {fmt(wavenumber_cm, 6)} cm⁻¹; λ = {fmt(wavelength * 1e6, 6)} µm.",
        formula="ν = (1/2π)√(k/μ); μ = m₁m₂/(m₁+m₂); ν̃ = ν/c",
        data={"frequency_hz": frequency, "wavenumber_cm": wavenumber_cm, "wavelength_um": wavelength * 1e6, "energy_kj_mol": energy},
        assumptions=["Harmonic oscillator with a diatomic reduced mass and no anharmonicity."],
    )


@register(
    "chem-nmr",
    domain=DOMAIN,
    level="expert",
    category="spectroscopy",
    name="NMR Shift & Multiplicity",
    description="Converts an NMR chemical shift to a frequency offset and predicts first-order multiplet intensities.",
    fields=[
        ToolField("spectrometer", "Spectrometer frequency (MHz)", "number", required=True, default=400, min=1e-9),
        ToolField("chemical_shift", "Chemical shift δ (ppm)", "number", required=True, default=3.5),
        ToolField("reference", "Reference shift (ppm)", "number", default=0),
        ToolField("neighbors", "Equivalent neighboring protons n", "number", default=2, min=0, max=12),
        ToolField("coupling", "Coupling constant J (Hz)", "number", default=7, min=0),
    ],
)
def nmr(data: dict) -> dict:
    spectrometer = number(data, "spectrometer", required=True, min_value=1e-9)
    shift = number(data, "chemical_shift", required=True)
    reference = number(data, "reference", default=0)
    neighbors = integer(data, "neighbors", default=2, min_value=0, max_value=12)
    coupling = number(data, "coupling", default=7, min_value=0)
    offset = (shift - reference) * spectrometer
    multiplicity = neighbors + 1
    intensities = [math.comb(neighbors, index) for index in range(multiplicity)]
    lines = [(index - neighbors / 2) * coupling for index in range(multiplicity)]
    rows = [[index + 1, fmt(offset + line, 4), fmt(intensity, 0)] for index, (line, intensity) in enumerate(zip(lines, intensities))]
    pattern = "".join("1" if value == 1 else f"{value}" for value in intensities)
    return result(
        f"δ {fmt(shift, 4)} ppm = {fmt(offset, 4)} Hz at {fmt(spectrometer, 4)} MHz; {multiplicity}-line multiplet with intensities {pattern}.",
        formula="offset = (δ − δ_ref)·ν_spectrometer; first-order multiplicity = n + 1; intensities follow Pascal's triangle",
        table={"columns": ["Line", "Frequency (Hz)", "Relative intensity"], "rows": rows},
        data={"offset_hz": offset, "multiplicity": multiplicity, "intensities": intensities, "line_positions_hz": [offset + line for line in lines]},
        assumptions=["First-order coupling with n equivalent neighboring protons and equal coupling constants."],
    )


_ISOTOPES: dict[str, list[tuple[int, float, float]]] = {
    "H": [(1, 1.00782503207, 0.999885), (2, 2.0141017778, 0.000115)],
    "C": [(12, 12.0, 0.9893), (13, 13.0033548378, 0.0107)],
    "N": [(14, 14.0030740048, 0.99636), (15, 15.0001088982, 0.00364)],
    "O": [(16, 15.9949146196, 0.99757), (17, 16.9991317, 0.00038), (18, 17.9991610, 0.00205)],
    "S": [(32, 31.9720711744, 0.9499), (33, 32.9714589098, 0.0075), (34, 33.967867004, 0.0425), (36, 35.96708071, 0.0001)],
    "Cl": [(35, 34.968852682, 0.7578), (37, 36.965902602, 0.2422)],
    "Br": [(79, 78.9183376, 0.5069), (81, 80.9162897, 0.4931)],
    "F": [(19, 18.998403163, 1.0)],
    "P": [(31, 30.973761998, 1.0)],
    "I": [(127, 126.9044719, 1.0)],
}


@register(
    "chem-isotope-pattern",
    domain=DOMAIN,
    level="expert",
    category="spectroscopy",
    name="Isotope Pattern",
    description="Predicts the nominal mass-envelope intensities for a molecular formula from natural isotope abundances.",
    fields=[
        ToolField("formula", "Molecular formula", "text", required=True, default="C6H12O6"),
        ToolField("max_peaks", "Maximum peaks to report", "number", default=8, min=1, max=20),
    ],
)
def isotope_pattern(data: dict) -> dict:
    formula = text_input(data, "formula", required=True)
    max_peaks = integer(data, "max_peaks", default=8, min_value=1, max_value=20)
    counts = parse_formula(formula)
    distribution: dict[int, float] = {0: 1.0}
    monoisotopic = 0.0
    for symbol, count in counts.items():
        if symbol not in _ISOTOPES:
            raise ToolInputError(f"No isotope abundance data for {symbol}; supported: {', '.join(sorted(_ISOTOPES))}.")
        isotopes = _ISOTOPES[symbol]
        monoisotopic += count * isotopes[0][1]
        for _ in range(count):
            updated: dict[int, float] = {}
            for mass, probability in distribution.items():
                for isotope_mass, _exact, abundance in isotopes:
                    key = mass + isotope_mass
                    updated[key] = updated.get(key, 0.0) + probability * abundance
            distribution = updated
    maximum = max(distribution.values())
    peaks = sorted(distribution.items())
    base_mass = max(distribution.items(), key=lambda item: item[1])[0]
    rows = [[mass, fmt(probability / maximum * 100, 4)] for mass, probability in peaks if probability / maximum >= 1e-6]
    return result(
        f"Monoisotopic mass = {fmt(monoisotopic, 6)} u; base peak m/z {base_mass}; {len(rows)} isotope peak(s) above 0.0001%.",
        formula="Convolve each atom's isotope abundance distribution; intensity is normalized to the base peak.",
        table={"columns": ["Nominal m/z", "Relative intensity (%)"], "rows": rows[:max_peaks]},
        data={"monoisotopic_mass": monoisotopic, "peaks": [[mass, probability / maximum * 100] for mass, probability in peaks[:max_peaks]]},
        assumptions=["Nominal masses are used for binning; abundances are natural and isotope effects are ignored."],
    )


def _octahedral_fill(electrons: int, low_spin: bool) -> tuple[int, int]:
    if low_spin:
        t2g = min(electrons, 6)
        eg = max(0, electrons - 6)
        return t2g, eg
    if electrons <= 3:
        return electrons, 0
    if electrons <= 5:
        return 3, electrons - 3
    if electrons <= 8:
        return electrons - 2, 2
    return 6, electrons - 8 + 2


def _tetrahedral_fill(electrons: int, low_spin: bool) -> tuple[int, int]:
    if low_spin:
        e = min(electrons, 4)
        t2 = max(0, electrons - 4)
        return e, t2
    if electrons <= 2:
        return electrons, 0
    if electrons <= 5:
        return 2, electrons - 2
    if electrons <= 7:
        return electrons - 3, 3
    return 4, electrons - 4


def _unpaired_in(count: int, capacity: int) -> int:
    orbitals = capacity // 2
    return count if count <= orbitals else 2 * orbitals - count


@register(
    "chem-crystal-field",
    domain=DOMAIN,
    level="expert",
    category="structure",
    name="Crystal Field Stabilization",
    description="Computes d-orbital filling, unpaired electrons, and CFSE for octahedral or tetrahedral complexes.",
    fields=[
        ToolField("d_electrons", "d-electron count", "number", required=True, default=6, min=0, max=10),
        ToolField("geometry", "Geometry", "select", default="octahedral", options=[{"value": "octahedral", "label": "Octahedral"}, {"value": "tetrahedral", "label": "Tetrahedral"}]),
        ToolField("spin", "Spin state", "select", default="high", options=[{"value": "high", "label": "High spin"}, {"value": "low", "label": "Low spin"}]),
    ],
)
def crystal_field(data: dict) -> dict:
    electrons = integer(data, "d_electrons", required=True, min_value=0, max_value=10)
    geometry = choose(data.get("geometry"), ["octahedral", "tetrahedral"], label="Geometry", default="octahedral")
    spin = choose(data.get("spin"), ["high", "low"], label="Spin", default="high")
    if geometry == "octahedral":
        t2g, eg = _octahedral_fill(electrons, spin == "low")
        unpaired = _unpaired_in(t2g, 6) + _unpaired_in(eg, 4)
        cfse = -0.4 * t2g + 0.6 * eg
        rows = [["t₂g", t2g, fmt(-0.4 * t2g, 4)], ["e_g", eg, fmt(0.6 * eg, 4)]]
        splitting = "Δo"
    else:
        e_count, t2_count = _tetrahedral_fill(electrons, spin == "low")
        unpaired = _unpaired_in(e_count, 4) + _unpaired_in(t2_count, 6)
        cfse = (-0.6 * e_count + 0.4 * t2_count) * 4 / 9
        rows = [["e", e_count, fmt(-0.6 * 4 / 9 * e_count, 4)], ["t₂", t2_count, fmt(0.4 * 4 / 9 * t2_count, 4)]]
        splitting = "Δt = (4/9)Δo"
    return result(
        f"d{electrons} {geometry} {spin}-spin: {unpaired} unpaired electron(s); CFSE = {fmt(cfse, 6)} Δo.",
        formula="Octahedral: CFSE = (−0.4 n_t2g + 0.6 n_eg)Δo; tetrahedral: Δt = (4/9)Δo",
        table={"columns": ["Subshell", "Electrons", "Energy (Δo units)"], "rows": rows},
        data={"d_electrons": electrons, "unpaired": unpaired, "cfse_delta_o": cfse, "geometry": geometry, "spin": spin, "splitting": splitting},
        assumptions=["Crystal-field model without interelectronic repulsion or covalency; tetrahedral low-spin is included for comparison only."],
    )


@register(
    "chem-exact-mass-search",
    domain=DOMAIN,
    level="expert",
    category="mass-spectrometry",
    name="Exact Mass Formula Search",
    description="Searches CHNOPS formulas within a ppm tolerance of a high-resolution mass.",
    fields=[
        ToolField("target_mass", "Target neutral mass (u)", "number", required=True, default=180.0634, min=1e-6),
        ToolField("tolerance_ppm", "Tolerance (ppm)", "number", default=5, min=0.01, max=1000),
        ToolField("max_carbons", "Maximum carbons", "number", default=20, min=1, max=40),
        ToolField("max_nitrogens", "Maximum nitrogens", "number", default=4, min=0, max=8),
        ToolField("max_oxygens", "Maximum oxygens", "number", default=6, min=0, max=12),
        ToolField("max_phosphorus", "Maximum phosphorus", "number", default=0, min=0, max=4),
        ToolField("max_sulfur", "Maximum sulfur", "number", default=0, min=0, max=4),
    ],
)
def exact_mass_search(data: dict) -> dict:
    target = number(data, "target_mass", required=True, min_value=1e-6)
    tolerance = number(data, "tolerance_ppm", default=5, min_value=0.01, max_value=1000)
    max_c = integer(data, "max_carbons", default=20, min_value=1, max_value=40)
    max_n = integer(data, "max_nitrogens", default=4, min_value=0, max_value=8)
    max_o = integer(data, "max_oxygens", default=6, min_value=0, max_value=12)
    max_p = integer(data, "max_phosphorus", default=0, min_value=0, max_value=4)
    max_s = integer(data, "max_sulfur", default=0, min_value=0, max_value=4)
    masses = {"C": 12.0, "H": 1.00782503207, "N": 14.0030740048, "O": 15.9949146196, "P": 30.973761998, "S": 31.9720711744}
    candidates: list[tuple[float, dict[str, int], float]] = []
    for c in range(max_c + 1):
        for n in range(max_n + 1):
            for o in range(max_o + 1):
                for p in range(max_p + 1):
                    for s in range(max_s + 1):
                        h_max = 2 * c + 2 + n + p
                        for h in range(h_max + 1):
                            if c == 0 and h == 0:
                                continue
                            mass = c * masses["C"] + h * masses["H"] + n * masses["N"] + o * masses["O"] + p * masses["P"] + s * masses["S"]
                            error = (mass - target) / target * 1e6
                            if abs(error) > tolerance:
                                continue
                            dbe = c - h / 2 + n / 2 + p / 2 + 1
                            if dbe < -0.5 or dbe > 40:
                                continue
                            candidates.append((abs(error), {"C": c, "H": h, "N": n, "O": o, "P": p, "S": s}, error))
    candidates.sort(key=lambda item: item[0])
    rows = []
    for _, counts, error in candidates[:12]:
        formula = "".join(f"{symbol}{counts[symbol]}" for symbol in ("C", "H", "N", "O", "P", "S") if counts[symbol])
        dbe = counts["C"] - counts["H"] / 2 + counts["N"] / 2 + counts["P"] / 2 + 1
        rows.append([formula, fmt(error, 4), fmt(dbe, 2)])
    return result(
        f"{len(candidates)} candidate formula(s) within ±{fmt(tolerance, 3)} ppm of {fmt(target, 8)} u.",
        formula="Exact mass = Σ nᵢmᵢ; DBE = C − H/2 + N/2 + P/2 + 1",
        table={"columns": ["Formula", "Error (ppm)", "DBE"], "rows": rows},
        data={"candidates": [{"formula": row[0], "error_ppm": row[1], "dbe": row[2]} for row in rows], "count": len(candidates)},
        assumptions=["Only C, H, N, O, P, and S are considered; electron mass and adducts are not included."],
        warnings=["A formula match is a hypothesis; it must be checked against isotope and fragmentation data."],
    )


@register(
    "chem-formation-enthalpy",
    domain=DOMAIN,
    level="expert",
    category="thermochemistry",
    name="Reaction Enthalpy from Formation",
    description="Computes a reaction enthalpy from balanced stoichiometry and standard enthalpies of formation.",
    fields=[
        ToolField("equation", "Unbalanced equation", "text", required=True, default="CH4 + O2 -> CO2 + H2O"),
        ToolField("enthalpies", "ΔHf values (kJ/mol)", "text", required=True, default="CH4:-74.8,O2:0,CO2:-393.5,H2O:-241.8"),
    ],
)
def formation_enthalpy(data: dict) -> dict:
    equation = text_input(data, "equation", required=True)
    raw = text_input(data, "enthalpies", required=True)
    values: dict[str, float] = {}
    for chunk in re.split(r"[,;]+", raw):
        if not chunk.strip():
            continue
        if ":" not in chunk:
            raise ToolInputError("Write each enthalpy as Formula:value, for example CH4:-74.8.")
        formula, value = chunk.split(":", 1)
        try:
            values[formula.strip()] = float(value.strip())
        except ValueError as exc:
            raise ToolInputError(f"Invalid enthalpy for {formula.strip()}.") from exc
    reactants, products = parse_equation(equation)
    balanced = balance_species(reactants, products)
    for species in balanced:
        if species["formula"] not in values:
            raise ToolInputError(f"Missing ΔHf for {species['formula']}.")
    left = sum(species["coefficient"] * values[species["formula"]] for species in balanced[: len(reactants)])
    right = sum(species["coefficient"] * values[species["formula"]] for species in balanced[len(reactants):])
    delta_h = right - left
    rows = [[species["formula"], species["coefficient"], fmt(values[species["formula"]], 4), fmt(species["coefficient"] * values[species["formula"]], 4)] for species in balanced]
    return result(
        f"ΔH°_rxn = {fmt(delta_h, 6)} kJ/mol for {_equation_text(balanced, len(reactants))}.",
        formula="ΔH°_rxn = Σ n·ΔHf(products) − Σ m·ΔHf(reactants)",
        table={"columns": ["Species", "Coefficient", "ΔHf (kJ/mol)", "Contribution"], "rows": rows},
        data={"delta_h_kj": delta_h, "reactant_sum": left, "product_sum": right, "balanced_equation": _equation_text(balanced, len(reactants))},
        assumptions=["Standard-state enthalpies of formation in kJ/mol; elements in their standard states have ΔHf = 0."],
    )


# === APPEND ===
