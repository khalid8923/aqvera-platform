"""Engineering & Applied Technology tools (20).

Deterministic engineering calculations: statics, mechanics of materials,
electrical circuits, fluid mechanics, thermal, and control systems.
Every result shows formulas, units, steps, assumptions, and limitations.
None of these calculations replace certified engineering design or safety
analysis.
"""

from __future__ import annotations

import math
from typing import Any, Optional

import numpy as np

from app.tools.helpers import (
    choose,
    fmt,
    integer,
    number,
    numbers_input,
    parse_matrix,
    require,
    result,
    text_input,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "engineering"

# ---- Core ------------------------------------------------------------------


@register(
    "eng-unit-converter",
    domain=DOMAIN,
    level="core",
    category="units",
    name="Engineering Unit Converter",
    description="Converts among common engineering units for length, force, pressure, power, energy, and temperature.",
    fields=[
        ToolField("category", "Quantity category", "select", required=True, default="length", options=[
            {"value": "length", "label": "Length"},
            {"value": "force", "label": "Force"},
            {"value": "pressure", "label": "Pressure"},
            {"value": "power", "label": "Power"},
            {"value": "energy", "label": "Energy"},
            {"value": "temperature", "label": "Temperature"},
        ]),
        ToolField("value", "Value", "number", required=True, default=1, min=0),
        ToolField("from_unit", "From unit", "select", required=True, default="m", options=[
            {"value": "m", "label": "meter (m)"},
            {"value": "km", "label": "kilometer (km)"},
            {"value": "cm", "label": "centimeter (cm)"},
            {"value": "mm", "label": "millimeter (mm)"},
            {"value": "in", "label": "inch (in)"},
            {"value": "ft", "label": "foot (ft)"},
            {"value": "N", "label": "newton (N)"},
            {"value": "kN", "label": "kilonewton (kN)"},
            {"value": "lbf", "label": "pound-force (lbf)"},
            {"value": "Pa", "label": "pascal (Pa)"},
            {"value": "kPa", "label": "kilopascal (kPa)"},
            {"value": "MPa", "label": "megapascal (MPa)"},
            {"value": "psi", "label": "pound per square inch (psi)"},
            {"value": "W", "label": "watt (W)"},
            {"value": "kW", "label": "kilowatt (kW)"},
            {"value": "hp", "label": "horsepower (hp)"},
            {"value": "J", "label": "joule (J)"},
            {"value": "kJ", "label": "kilojoule (kJ)"},
            {"value": "cal", "label": "calorie (cal)"},
            {"value": "C", "label": "celsius (°C)"},
            {"value": "F", "label": "fahrenheit (°F)"},
            {"value": "K", "label": "kelvin (K)"},
        ]),
        ToolField("to_unit", "To unit", "select", required=True, default="mm", options=[
            {"value": "m", "label": "meter (m)"},
            {"value": "km", "label": "kilometer (km)"},
            {"value": "cm", "label": "centimeter (cm)"},
            {"value": "mm", "label": "millimeter (mm)"},
            {"value": "in", "label": "inch (in)"},
            {"value": "ft", "label": "foot (ft)"},
            {"value": "N", "label": "newton (N)"},
            {"value": "kN", "label": "kilonewton (kN)"},
            {"value": "lbf", "label": "pound-force (lbf)"},
            {"value": "Pa", "label": "pascal (Pa)"},
            {"value": "kPa", "label": "kilopascal (kPa)"},
            {"value": "MPa", "label": "megapascal (MPa)"},
            {"value": "psi", "label": "pound per square inch (psi)"},
            {"value": "W", "label": "watt (W)"},
            {"value": "kW", "label": "kilowatt (kW)"},
            {"value": "hp", "label": "horsepower (hp)"},
            {"value": "J", "label": "joule (J)"},
            {"value": "kJ", "label": "kilojoule (kJ)"},
            {"value": "cal", "label": "calorie (cal)"},
            {"value": "C", "label": "celsius (°C)"},
            {"value": "F", "label": "fahrenheit (°F)"},
            {"value": "K", "label": "kelvin (K)"},
        ]),
    ],
    has_visualization=False,
)
def unit_converter(data: dict) -> dict:
    category = choose(data.get("category"), ["length", "force", "pressure", "power", "energy", "temperature"], label="Category", default="length")
    value = number(data, "value", required=True)
    from_unit = text_input(data, "from_unit", required=True)
    to_unit = text_input(data, "to_unit", required=True)

    # Base SI factors per category
    length = {"m": 1.0, "km": 1000.0, "cm": 0.01, "mm": 0.001, "in": 0.0254, "ft": 0.3048}
    force = {"N": 1.0, "kN": 1000.0, "lbf": 4.4482216152605}
    pressure = {"Pa": 1.0, "kPa": 1000.0, "MPa": 1e6, "psi": 6894.757293168}
    power = {"W": 1.0, "kW": 1000.0, "hp": 745.69987158227}
    energy = {"J": 1.0, "kJ": 1000.0, "cal": 4.184}

    tables = {"length": length, "force": force, "pressure": pressure, "power": power, "energy": energy}

    if category == "temperature":
        # Convert to Celsius first
        if from_unit == "C":
            c = value
        elif from_unit == "F":
            c = (value - 32) * 5 / 9
        elif from_unit == "K":
            c = value - 273.15
        else:
            raise ToolInputError(f"Unsupported temperature unit: {from_unit}")
        if to_unit == "C":
            converted = c
        elif to_unit == "F":
            converted = c * 9 / 5 + 32
        elif to_unit == "K":
            converted = c + 273.15
        else:
            raise ToolInputError(f"Unsupported temperature unit: {to_unit}")
        formula = "Temperature conversion (°C, °F, K)"
    else:
        table = tables[category]
        if from_unit not in table or to_unit not in table:
            raise ToolInputError(f"Unsupported unit for category {category}.")
        si_value = value * table[from_unit]
        converted = si_value / table[to_unit]
        formula = f"{category.capitalize()} conversion (SI base)"

    return result(
        f"{fmt(value)} {from_unit} = {fmt(converted)} {to_unit}.",
        formula=formula,
        table={"columns": ["From", "To", "Value"], "rows": [[from_unit, to_unit, fmt(converted)]]},
        data={"category": category, "from": from_unit, "to": to_unit, "value": value, "converted": converted},
        assumptions=["Standard engineering conversion factors are used."],
        warnings=["These are general-purpose conversions; verify against the applicable standard for safety-critical work."],
    )


@register(
    "eng-vector-solver",
    domain=DOMAIN,
    level="core",
    category="statics",
    name="Vector Components & Resultant Solver",
    description="Resolves a force vector into x/y components or combines two vectors into a resultant magnitude and direction.",
    fields=[
        ToolField("mode", "Mode", "select", required=True, default="components", options=[
            {"value": "components", "label": "Magnitude & angle → components"},
            {"value": "resultant", "label": "Two vectors → resultant"},
        ]),
        ToolField("magnitude", "Magnitude (N)", "number", default=100, min=0),
        ToolField("angle", "Angle from +x axis (degrees)", "number", default=30),
        ToolField("fx1", "Force 1 x-component (N)", "number", default=50),
        ToolField("fy1", "Force 1 y-component (N)", "number", default=86.6),
        ToolField("fx2", "Force 2 x-component (N)", "number", default=-30),
        ToolField("fy2", "Force 2 y-component (N)", "number", default=40),
    ],
    has_visualization=True,
)
def vector_solver(data: dict) -> dict:
    mode = choose(data.get("mode"), ["components", "resultant"], label="Mode", default="components")

    if mode == "components":
        magnitude = number(data, "magnitude", required=True, min_value=0)
        angle_deg = number(data, "angle", default=30)
        angle_rad = math.radians(angle_deg)
        fx = magnitude * math.cos(angle_rad)
        fy = magnitude * math.sin(angle_rad)
        visualization = {
            "type": "vector_diagram",
            "vectors": [
                {"label": "F", "fx": fx, "fy": fy, "color": "#1f6feb"},
                {"label": "Fx", "fx": fx, "fy": 0, "color": "#d97706"},
                {"label": "Fy", "fx": 0, "fy": fy, "color": "#059669"},
            ],
            "origin": [0, 0],
            "magnitude": magnitude,
            "angle_deg": angle_deg,
        }
        return result(
            f"Fx = {fmt(fx)} N, Fy = {fmt(fy)} N (angle {fmt(angle_deg)}°).",
            formula="Fx = F·cos(θ); Fy = F·sin(θ)",
            steps=[
                f"Convert angle to radians: θ = {fmt(angle_deg)}° = {fmt(angle_rad, 4)} rad.",
                f"Fx = {fmt(magnitude)} × cos({fmt(angle_rad, 4)}) = {fmt(fx)} N.",
                f"Fy = {fmt(magnitude)} × sin({fmt(angle_rad, 4)}) = {fmt(fy)} N.",
            ],
            table={"columns": ["Component", "Value (N)"], "rows": [["Fx", fmt(fx)], ["Fy", fmt(fy)]]},
            data={"fx": fx, "fy": fy, "magnitude": magnitude, "angle_deg": angle_deg},
            assumptions=["Angle is measured counterclockwise from the +x axis."],
            visualization=visualization,
        )

    fx1 = number(data, "fx1", default=50)
    fy1 = number(data, "fy1", default=86.6)
    fx2 = number(data, "fx2", default=-30)
    fy2 = number(data, "fy2", default=40)
    frx = fx1 + fx2
    fry = fy1 + fy2
    magnitude = math.hypot(frx, fry)
    direction = math.degrees(math.atan2(fry, frx))
    visualization = {
        "type": "vector_diagram",
        "vectors": [
            {"label": "F1", "fx": fx1, "fy": fy1, "color": "#1f6feb"},
            {"label": "F2", "fx": fx2, "fy": fy2, "color": "#7c3aed"},
            {"label": "R = F1 + F2", "fx": frx, "fy": fry, "color": "#dc2626"},
        ],
        "origin": [0, 0],
        "resultant_magnitude": magnitude,
        "resultant_direction_deg": direction,
    }
    return result(
        f"Resultant R = {fmt(magnitude)} N at {fmt(direction)}° from +x axis.",
        formula="Rx = ΣFx; Ry = ΣFy; R = √(Rx² + Ry²); θ = atan2(Ry, Rx)",
        steps=[
            f"Rx = {fmt(fx1)} + {fmt(fx2)} = {fmt(frx)} N.",
            f"Ry = {fmt(fy1)} + {fmt(fy2)} = {fmt(fry)} N.",
            f"R = √({fmt(frx)}² + {fmt(fry)}²) = {fmt(magnitude)} N.",
            f"θ = atan2({fmt(fry)}, {fmt(frx)}) = {fmt(direction)}°.",
        ],
        table={"columns": ["Quantity", "Value"], "rows": [["Rx (N)", fmt(frx)], ["Ry (N)", fmt(fry)], ["R (N)", fmt(magnitude)], ["θ (°)", fmt(direction)]]},
        data={"rx": frx, "ry": fry, "resultant": magnitude, "direction_deg": direction},
        assumptions=["All forces are coplanar and angles are measured counterclockwise from +x."],
        visualization=visualization,
    )


@register(
    "eng-static-equilibrium",
    domain=DOMAIN,
    level="core",
    category="statics",
    name="Static Equilibrium Solver",
    description="Checks whether a set of 2D forces is in static equilibrium (ΣFx = 0, ΣFy = 0, ΣM = 0) and computes the equilibrant force if needed.",
    fields=[
        ToolField("forces", "Forces (JSON array of {fx, fy, x, y})", "json", required=True, default='[{"fx":100,"fy":0,"x":0,"y":0},{"fx":-100,"fy":0,"x":0,"y":1}]'),
    ],
)
def static_equilibrium(data: dict) -> dict:
    raw = text_input(data, "forces", required=True)
    try:
        forces = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Forces must be a valid JSON array.") from exc
    if not isinstance(forces, list) or len(forces) == 0:
        raise ToolInputError("Provide at least one force object.")
    sfx = 0.0
    sfy = 0.0
    sm = 0.0
    for i, f in enumerate(forces):
        try:
            fx = float(f["fx"]); fy = float(f["fy"]); x = float(f.get("x", 0)); y = float(f.get("y", 0))
        except (KeyError, TypeError, ValueError) as exc:
            raise ToolInputError(f"Force {i} must have numeric fx, fy, x, y fields.") from exc
        sfx += fx
        sfy += fy
        sm += x * fy - y * fx  # moment about origin (z-component)
    tol = 1e-9
    fx_ok = abs(sfx) < tol
    fy_ok = abs(sfy) < tol
    m_ok = abs(sm) < tol
    in_equilibrium = fx_ok and fy_ok and m_ok
    if in_equilibrium:
        summary = "The force system is in static equilibrium (ΣFx = 0, ΣFy = 0, ΣM = 0)."
    else:
        eq_fx = -sfx
        eq_fy = -sfy
        eq_mag = math.hypot(eq_fx, eq_fy)
        eq_dir = math.degrees(math.atan2(eq_fy, eq_fx))
        summary = (f"Not in equilibrium. ΣFx = {fmt(sfx)} N, ΣFy = {fmt(sfy)} N, ΣM = {fmt(sm)} N·m. "
                   f"Equilibrant: {fmt(eq_mag)} N at {fmt(eq_dir)}°.")
    return result(
        summary,
        formula="ΣFx = 0; ΣFy = 0; ΣM_O = Σ(x·Fy − y·Fx) = 0",
        steps=[
            f"ΣFx = {fmt(sfx)} N.",
            f"ΣFy = {fmt(sfy)} N.",
            f"ΣM about origin = {fmt(sm)} N·m.",
        ],
        table={"columns": ["Equilibrium condition", "Value", "Satisfied"], "rows": [
            ["ΣFx (N)", fmt(sfx), "✓" if fx_ok else "✗"],
            ["ΣFy (N)", fmt(sfy), "✓" if fy_ok else "✗"],
            ["ΣM_O (N·m)", fmt(sm), "✓" if m_ok else "✗"],
        ]},
        data={"sum_fx": sfx, "sum_fy": sfy, "sum_moment": sm, "in_equilibrium": in_equilibrium},
        assumptions=["Forces are coplanar; moments are computed about the origin (0, 0)."],
        warnings=["Educational statics check only; not a substitute for structural engineering analysis."],
    )


@register(
    "eng-ohms-law",
    domain=DOMAIN,
    level="core",
    category="electrical",
    name="Ohm's Law and Electrical Power Calculator",
    description="Computes voltage, current, resistance, and electrical power using Ohm's law and power relations.",
    fields=[
        ToolField("mode", "Solve for", "select", required=True, default="power", options=[
            {"value": "voltage", "label": "Voltage V = I·R"},
            {"value": "current", "label": "Current I = V/R"},
            {"value": "resistance", "label": "Resistance R = V/I"},
            {"value": "power", "label": "Power P = V·I = I²R = V²/R"},
        ]),
        ToolField("voltage", "Voltage (V)", "number", default=12, min=0),
        ToolField("current", "Current (A)", "number", default=2, min=0),
        ToolField("resistance", "Resistance (Ω)", "number", default=6, min=1e-12),
    ],
)
def ohms_law(data: dict) -> dict:
    mode = choose(data.get("mode"), ["voltage", "current", "resistance", "power"], label="Mode", default="power")
    v = number(data, "voltage", default=12, min_value=0)
    i = number(data, "current", default=2, min_value=0)
    r = number(data, "resistance", default=6, min_value=1e-12)

    if mode == "voltage":
        computed = i * r
        summary = f"V = {fmt(computed)} V (I = {fmt(i)} A, R = {fmt(r)} Ω)."
        data_out = {"voltage": computed, "current": i, "resistance": r, "power": computed * i}
        formula = "V = I·R"
    elif mode == "current":
        computed = v / r
        summary = f"I = {fmt(computed)} A (V = {fmt(v)} V, R = {fmt(r)} Ω)."
        data_out = {"voltage": v, "current": computed, "resistance": r, "power": v * computed}
        formula = "I = V/R"
    elif mode == "resistance":
        require(i > 0, "Current must be positive to solve for resistance.")
        computed = v / i
        summary = f"R = {fmt(computed)} Ω (V = {fmt(v)} V, I = {fmt(i)} A)."
        data_out = {"voltage": v, "current": i, "resistance": computed, "power": v * i}
        formula = "R = V/I"
    else:
        computed = v * i
        summary = f"P = {fmt(computed)} W (V = {fmt(v)} V, I = {fmt(i)} A)."
        data_out = {"voltage": v, "current": i, "resistance": r, "power": computed}
        formula = "P = V·I = I²R = V²/R"

    return result(
        summary,
        formula=formula,
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Voltage", fmt(data_out["voltage"]), "V"],
            ["Current", fmt(data_out["current"]), "A"],
            ["Resistance", fmt(data_out["resistance"]), "Ω"],
            ["Power", fmt(data_out["power"]), "W"],
        ]},
        data=data_out,
        assumptions=["Linear, ohmic components; constant temperature."],
        warnings=["Educational circuit calculation only; not a substitute for certified electrical design."],
    )


@register(
    "eng-voltage-divider",
    domain=DOMAIN,
    level="core",
    category="electrical",
    name="Voltage and Current Divider",
    description="Computes output voltage for a resistor divider or branch current for a current divider.",
    fields=[
        ToolField("mode", "Divider type", "select", required=True, default="voltage", options=[
            {"value": "voltage", "label": "Voltage divider"},
            {"value": "current", "label": "Current divider"},
        ]),
        ToolField("vin", "Input voltage (V)", "number", default=12, min=0),
        ToolField("r1", "Resistor R₁ (Ω)", "number", default=1000, min=1e-9),
        ToolField("r2", "Resistor R₂ (Ω)", "number", default=2000, min=1e-9),
        ToolField("itotal", "Total current (A)", "number", default=0.01, min=0),
    ],
)
def voltage_divider(data: dict) -> dict:
    mode = choose(data.get("mode"), ["voltage", "current"], label="Mode", default="voltage")
    if mode == "voltage":
        vin = number(data, "vin", required=True, min_value=0)
        r1 = number(data, "r1", required=True, min_value=1e-9)
        r2 = number(data, "r2", required=True, min_value=1e-9)
        vout = vin * r2 / (r1 + r2)
        summary = f"V_out = {fmt(vout)} V (V_in = {fmt(vin)} V, R₁ = {fmt(r1)} Ω, R₂ = {fmt(r2)} Ω)."
        formula = "V_out = V_in · R₂ / (R₁ + R₂)"
        data_out = {"vout": vout, "vin": vin, "r1": r1, "r2": r2}
    else:
        itotal = number(data, "itotal", required=True, min_value=0)
        r1 = number(data, "r1", required=True, min_value=1e-9)
        r2 = number(data, "r2", required=True, min_value=1e-9)
        i2 = itotal * r1 / (r1 + r2)
        i1 = itotal - i2
        summary = f"I₁ = {fmt(i1)} A, I₂ = {fmt(i2)} A (I_total = {fmt(itotal)} A)."
        formula = "I_x = I_total · R_other / (R₁ + R₂)"
        data_out = {"itotal": itotal, "r1": r1, "r2": r2, "i1": i1, "i2": i2}

    return result(
        summary,
        formula=formula,
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Input", fmt(data_out.get("vin", data_out.get("itotal"))), "V" if mode == "voltage" else "A"],
            ["R₁", fmt(data_out["r1"]), "Ω"],
            ["R₂", fmt(data_out["r2"]), "Ω"],
            ["Output", fmt(data_out.get("vout", data_out.get("i1"))) if mode == "voltage" else fmt(data_out.get("i2")), "V" if mode == "voltage" else "A"],
        ]},
        data=data_out,
        assumptions=["Ideal resistors; no loading effect from the output."],
        warnings=["Educational circuit calculation only; not a substitute for certified electrical design."],
    )


@register(
    "eng-fluid-continuity",
    domain=DOMAIN,
    level="core",
    category="fluids",
    name="Fluid Continuity Equation Calculator",
    description="Computes flow rate, velocity, or area using the continuity equation Q = A₁v₁ = A₂v₂ for incompressible flow.",
    fields=[
        ToolField("mode", "Solve for", "select", required=True, default="flow_rate", options=[
            {"value": "flow_rate", "label": "Flow rate Q = A·v"},
            {"value": "velocity", "label": "Velocity v = Q/A"},
            {"value": "area", "label": "Area A = Q/v"},
        ]),
        ToolField("area1", "Area 1 (m²)", "number", default=0.1, min=1e-9),
        ToolField("velocity1", "Velocity 1 (m/s)", "number", default=2, min=0),
        ToolField("area2", "Area 2 (m²)", "number", default=0.05, min=1e-9),
    ],
)
def fluid_continuity(data: dict) -> dict:
    mode = choose(data.get("mode"), ["flow_rate", "velocity", "area"], label="Mode", default="flow_rate")
    a1 = number(data, "area1", required=True, min_value=1e-9)
    v1 = number(data, "velocity1", required=True, min_value=0)
    a2 = number(data, "area2", required=True, min_value=1e-9)
    q = a1 * v1
    if mode == "flow_rate":
        summary = f"Q = {fmt(q)} m³/s (A₁ = {fmt(a1)} m², v₁ = {fmt(v1)} m/s)."
        data_out = {"flow_rate": q, "area1": a1, "velocity1": v1, "area2": a2, "velocity2": q / a2}
        formula = "Q = A·v; A₁v₁ = A₂v₂"
    elif mode == "velocity":
        v2 = q / a2
        summary = f"v₂ = {fmt(v2)} m/s (Q = {fmt(q)} m³/s, A₂ = {fmt(a2)} m²)."
        data_out = {"flow_rate": q, "area1": a1, "velocity1": v1, "area2": a2, "velocity2": v2}
        formula = "v₂ = Q / A₂ = A₁v₁ / A₂"
    else:
        require(v1 > 0, "Velocity must be positive to solve for area.")
        a2_req = q / v1
        summary = f"A₂ = {fmt(a2_req)} m² (Q = {fmt(q)} m³/s, v₁ = {fmt(v1)} m/s)."
        data_out = {"flow_rate": q, "area1": a1, "velocity1": v1, "area2": a2_req, "velocity2": v1}
        formula = "A₂ = Q / v₂"

    return result(
        summary,
        formula=formula,
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Flow rate Q", fmt(data_out["flow_rate"]), "m³/s"],
            ["Area 1", fmt(data_out["area1"]), "m²"],
            ["Velocity 1", fmt(data_out["velocity1"]), "m/s"],
            ["Area 2", fmt(data_out["area2"]), "m²"],
            ["Velocity 2", fmt(data_out["velocity2"]), "m/s"],
        ]},
        data=data_out,
        assumptions=["Incompressible, steady flow; no leaks or additions between sections."],
        warnings=["Educational fluid mechanics only; real systems have losses not modeled here."],
    )


@register(
    "eng-hydrostatic",
    domain=DOMAIN,
    level="core",
    category="fluids",
    name="Hydrostatic Pressure and Buoyancy Calculator",
    description="Computes hydrostatic pressure at depth and buoyant force on a submerged or floating object.",
    fields=[
        ToolField("mode", "Calculation", "select", required=True, default="pressure", options=[
            {"value": "pressure", "label": "Hydrostatic pressure P = ρgh"},
            {"value": "buoyancy", "label": "Buoyant force F_b = ρgV"},
        ]),
        ToolField("density", "Fluid density (kg/m³)", "number", default=1000, min=1e-9),
        ToolField("depth", "Depth (m)", "number", default=10, min=0),
        ToolField("volume", "Displaced volume (m³)", "number", default=0.5, min=0),
        ToolField("gravity", "Gravity g (m/s²)", "number", default=9.80665, min=1e-9),
    ],
)
def hydrostatic(data: dict) -> dict:
    mode = choose(data.get("mode"), ["pressure", "buoyancy"], label="Mode", default="pressure")
    rho = number(data, "density", required=True, min_value=1e-9)
    g = number(data, "gravity", required=True, min_value=1e-9)
    if mode == "pressure":
        h = number(data, "depth", required=True, min_value=0)
        p = rho * g * h
        summary = f"P = {fmt(p)} Pa ({fmt(p / 1000, 3)} kPa) at depth {fmt(h)} m."
        data_out = {"pressure": p, "depth": h, "density": rho, "gravity": g}
        formula = "P = ρ·g·h"
    else:
        v = number(data, "volume", required=True, min_value=0)
        fb = rho * g * v
        summary = f"F_b = {fmt(fb)} N (ρ = {fmt(rho)} kg/m³, V = {fmt(v)} m³)."
        data_out = {"buoyant_force": fb, "volume": v, "density": rho, "gravity": g}
        formula = "F_b = ρ·g·V_displaced"

    return result(
        summary,
        formula=formula,
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Density", fmt(rho), "kg/m³"],
            ["Gravity", fmt(g), "m/s²"],
            ["Depth / Volume", fmt(data_out.get("depth", data_out.get("volume"))), "m" if mode == "pressure" else "m³"],
            ["Result", fmt(data_out.get("pressure", data_out.get("buoyant_force"))), "Pa" if mode == "pressure" else "N"],
        ]},
        data=data_out,
        assumptions=["Static fluid; constant density; g is uniform over the depth."],
        warnings=["Educational fluid statics only; not for submerged-structure design."],
    )


@register(
    "eng-thermal-expansion",
    domain=DOMAIN,
    level="core",
    category="thermal",
    name="Thermal Expansion Calculator",
    description="Computes linear thermal expansion ΔL = α·L₀·ΔT and the final length.",
    fields=[
        ToolField("initial_length", "Initial length L₀ (m)", "number", required=True, default=1, min=1e-9),
        ToolField("alpha", "Linear expansion coefficient α (1/°C)", "number", required=True, default=23e-6, min=0),
        ToolField("delta_t", "Temperature change ΔT (°C)", "number", required=True, default=50),
    ],
)
def thermal_expansion(data: dict) -> dict:
    l0 = number(data, "initial_length", required=True, min_value=1e-9)
    alpha = number(data, "alpha", required=True, min_value=0)
    dt = number(data, "delta_t", required=True)
    dl = alpha * l0 * dt
    lf = l0 + dl
    summary = f"ΔL = {fmt(dl, 6)} m; final length = {fmt(lf, 6)} m."
    return result(
        summary,
        formula="ΔL = α·L₀·ΔT; L_final = L₀ + ΔL",
        steps=[
            f"ΔL = {fmt(alpha, 6)} × {fmt(l0)} × {fmt(dt)} = {fmt(dl, 6)} m.",
            f"L_final = {fmt(l0)} + {fmt(dl, 6)} = {fmt(lf, 6)} m.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Initial length", fmt(l0), "m"],
            ["Expansion ΔL", fmt(dl, 6), "m"],
            ["Final length", fmt(lf, 6), "m"],
        ]},
        data={"initial_length": l0, "alpha": alpha, "delta_t": dt, "delta_l": dl, "final_length": lf},
        assumptions=["Constant α over the temperature range; free expansion (no restraint)."],
        warnings=["Simplified linear model; large temperature changes may need nonlinear coefficients."],
    )


@register(
    "eng-stress-strain",
    domain=DOMAIN,
    level="core",
    category="mechanics_of_materials",
    name="Stress, Strain and Elongation Calculator",
    description="Computes normal stress σ = F/A, strain ε = ΔL/L, and elongation δ = PL/(AE) for an axially loaded bar.",
    fields=[
        ToolField("force", "Axial force F (N)", "number", required=True, default=10000, min=0),
        ToolField("area", "Cross-sectional area A (m²)", "number", required=True, default=0.001, min=1e-12),
        ToolField("length", "Original length L (m)", "number", required=True, default=2, min=1e-9),
        ToolField("elastic_modulus", "Elastic modulus E (Pa)", "number", required=True, default=200e9, min=1e-9),
    ],
)
def stress_strain(data: dict) -> dict:
    f = number(data, "force", required=True, min_value=0)
    a = number(data, "area", required=True, min_value=1e-12)
    l = number(data, "length", required=True, min_value=1e-9)
    e = number(data, "elastic_modulus", required=True, min_value=1e-9)
    sigma = f / a
    epsilon = sigma / e
    delta = f * l / (a * e)
    summary = f"σ = {fmt(sigma, 3)} Pa ({fmt(sigma / 1e6, 3)} MPa); ε = {fmt(epsilon, 6)}; δ = {fmt(delta, 6)} m."
    return result(
        summary,
        formula="σ = F/A; ε = σ/E; δ = PL/(AE)",
        steps=[
            f"σ = {fmt(f)} / {fmt(a)} = {fmt(sigma, 3)} Pa.",
            f"ε = {fmt(sigma, 3)} / {fmt(e)} = {fmt(epsilon, 6)}.",
            f"δ = {fmt(sigma, 6)} × {fmt(l)} / {fmt(e)} = {fmt(delta, 6)} m.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Stress σ", fmt(sigma, 3), "Pa"],
            ["Stress σ", fmt(sigma / 1e6, 3), "MPa"],
            ["Strain ε", fmt(epsilon, 6), "—"],
            ["Elongation δ", fmt(delta, 6), "m"],
        ]},
        data={"force": f, "area": a, "length": l, "elastic_modulus": e, "stress": sigma, "strain": epsilon, "elongation": delta},
        assumptions=["Linear elastic behavior; uniform cross-section; axial loading below yield."],
        warnings=["Educational mechanics of materials only; not for structural design."],
    )


@register(
    "eng-reynolds-number",
    domain=DOMAIN,
    level="core",
    category="fluids",
    name="Reynolds Number and Flow Regime Analyzer",
    description="Computes Reynolds number Re = ρvD/μ and classifies flow as laminar, transitional, or turbulent.",
    fields=[
        ToolField("density", "Fluid density ρ (kg/m³)", "number", required=True, default=1000, min=1e-9),
        ToolField("velocity", "Flow velocity v (m/s)", "number", required=True, default=1, min=0),
        ToolField("diameter", "Characteristic diameter D (m)", "number", required=True, default=0.1, min=1e-9),
        ToolField("viscosity", "Dynamic viscosity μ (Pa·s)", "number", required=True, default=0.001, min=1e-12),
    ],
)
def reynolds_number(data: dict) -> dict:
    rho = number(data, "density", required=True, min_value=1e-9)
    v = number(data, "velocity", required=True, min_value=0)
    d = number(data, "diameter", required=True, min_value=1e-9)
    mu = number(data, "viscosity", required=True, min_value=1e-12)
    re = rho * v * d / mu
    if re < 2100:
        regime = "Laminar"
    elif re < 4000:
        regime = "Transitional"
    else:
        regime = "Turbulent"
    summary = f"Re = {fmt(re, 3)} → {regime} flow."
    return result(
        summary,
        formula="Re = ρ·v·D / μ",
        steps=[
            f"Re = {fmt(rho)} × {fmt(v)} × {fmt(d)} / {fmt(mu, 6)} = {fmt(re, 3)}.",
            f"Regime: {regime} (Re < 2100 laminar; 2100–4000 transitional; > 4000 turbulent).",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Density ρ", fmt(rho), "kg/m³"],
            ["Velocity v", fmt(v), "m/s"],
            ["Diameter D", fmt(d), "m"],
            ["Viscosity μ", fmt(mu, 6), "Pa·s"],
            ["Reynolds number", fmt(re, 3), "—"],
            ["Regime", regime, "—"],
        ]},
        data={"density": rho, "velocity": v, "diameter": d, "viscosity": mu, "reynolds": re, "regime": regime},
        assumptions=["Newtonian fluid; circular pipe; characteristic diameter is pipe ID."],
        warnings=["Educational fluid mechanics only; regime thresholds are approximate."],
    )


# ---- Advanced ---------------------------------------------------------------


@register(
    "eng-free-body-diagram",
    domain=DOMAIN,
    level="advanced",
    category="statics",
    name="Free Body Diagram Builder",
    description="Builds a 2D free-body diagram from applied forces and support reactions, computing the resultant force and moment for diagram rendering.",
    fields=[
        ToolField("forces", "Forces (JSON array of {label, fx, fy, x, y})", "json", required=True, default='[{"label":"Applied load","fx":0,"fy":-500,"x":2,"y":0},{"label":"Support A","fx":0,"fy":250,"x":0,"y":0},{"label":"Support B","fx":0,"fy":250,"x":4,"y":0}]'),
    ],
    has_visualization=True,
)
def free_body_diagram(data: dict) -> dict:
    raw = text_input(data, "forces", required=True)
    try:
        forces = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Forces must be a valid JSON array.") from exc
    if not isinstance(forces, list) or len(forces) == 0:
        raise ToolInputError("Provide at least one force object.")
    items = []
    sfx = 0.0; sfy = 0.0; sm = 0.0
    for i, f in enumerate(forces):
        try:
            label = str(f.get("label", f"F{i+1}"))
            fx = float(f["fx"]); fy = float(f["fy"]); x = float(f.get("x", 0)); y = float(f.get("y", 0))
        except (KeyError, TypeError, ValueError) as exc:
            raise ToolInputError(f"Force {i} must have numeric label, fx, fy, x, y fields.") from exc
        sfx += fx; sfy += fy; sm += x * fy - y * fx
        items.append({"label": label, "fx": fx, "fy": fy, "x": x, "y": y})
    magnitude = math.hypot(sfx, sfy)
    direction = math.degrees(math.atan2(sfy, sfx)) if magnitude > 0 else 0.0
    visualization = {
        "type": "free_body_diagram",
        "forces": items,
        "resultant": {"fx": sfx, "fy": sfy, "magnitude": magnitude, "direction_deg": direction},
        "origin": [0, 0],
    }
    return result(
        f"Resultant force: {fmt(magnitude)} N at {fmt(direction)}°; net moment about origin = {fmt(sm)} N·m.",
        formula="R = √(ΣFx² + ΣFy²); θ = atan2(ΣFy, ΣFx); M_O = Σ(x·Fy − y·Fx)",
        steps=[
            f"ΣFx = {fmt(sfx)} N; ΣFy = {fmt(sfy)} N.",
            f"Resultant magnitude = {fmt(magnitude)} N.",
            f"Resultant direction = {fmt(direction)}° from +x axis.",
            f"Net moment about origin = {fmt(sm)} N·m.",
        ],
        table={"columns": ["Force", "Fx (N)", "Fy (N)", "x (m)", "y (m)"], "rows": [
            [it["label"], fmt(it["fx"]), fmt(it["fy"]), fmt(it["x"]), fmt(it["y"])] for it in items
        ]},
        data={"forces": items, "sum_fx": sfx, "sum_fy": sfy, "resultant_magnitude": magnitude, "resultant_direction_deg": direction, "net_moment": sm},
        assumptions=["All forces are coplanar; moments are computed about the origin (0, 0)."],
        warnings=["Diagram is schematic; not a substitute for structural engineering analysis."],
        visualization=visualization,
    )


@register(
    "eng-truss-joints",
    domain=DOMAIN,
    level="advanced",
    category="structural",
    name="Truss Analysis — Method of Joints",
    description="Solves member forces in a simple planar truss using the method of joints (two joints, three members, pin + roller supports).",
    fields=[
        ToolField("load", "Vertical load P at the top joint (N, downward negative)", "number", required=True, default=-10000),
        ToolField("span", "Truss span L (m)", "number", required=True, default=4, min=1e-9),
        ToolField("height", "Truss height H (m)", "number", required=True, default=2, min=1e-9),
    ],
    has_visualization=True,
)
def truss_joints(data: dict) -> dict:
    p = number(data, "load", required=True)
    l = number(data, "span", required=True, min_value=1e-9)
    h = number(data, "height", required=True, min_value=1e-9)
    # Simple triangular truss: joints A(0,0) pin, B(L,0) roller, C(L/2,H) apex with load P downward
    # Reactions: Ay + By = P (magnitudes), moment about A: By * L = |P| * L/2  → By = |P|/2, Ay = |P|/2
    p_abs = abs(p)
    by = p_abs / 2
    ay = p_abs / 2
    ax = 0.0
    # Member forces: AC, BC, AB
    # At joint C: F_AC * sin(theta) + P = 0 (downward load), F_BC = F_AC by symmetry
    sin_theta = h / math.hypot(l / 2, h)
    cos_theta = (l / 2) / math.hypot(l / 2, h)
    f_ac = -p_abs / sin_theta  # compression (negative)
    f_bc = f_ac
    # At joint A: F_AB + F_AC * cos(theta) = 0 → F_AB = -F_AC * cos(theta) = tension
    f_ab = -f_ac * cos_theta
    visualization = {
        "type": "truss_diagram",
        "joints": {"A": [0, 0], "B": [l, 0], "C": [l / 2, h]},
        "members": [
            {"label": "AC", "force": f_ac, "tension": f_ac > 0},
            {"label": "BC", "force": f_bc, "tension": f_bc > 0},
            {"label": "AB", "force": f_ab, "tension": f_ab > 0},
        ],
        "reactions": {"A": [ax, ay], "B": [0, by]},
        "load": {"joint": "C", "force": [0, p]},
    }
    return result(
        f"Reactions: A_y = {fmt(ay)} N, B_y = {fmt(by)} N. Member forces: F_AC = {fmt(f_ac)} N, F_BC = {fmt(f_bc)} N, F_AB = {fmt(f_ab)} N (positive = tension, negative = compression).",
        formula="ΣFy = 0; ΣM_A = 0; method of joints at each pin",
        steps=[
            f"Reactions: B_y = |P|·(L/2)/L = {fmt(by)} N; A_y = |P| − B_y = {fmt(ay)} N.",
            f"At joint C: F_AC = P / sin(θ) = {fmt(f_ac)} N (compression).",
            f"By symmetry: F_BC = {fmt(f_bc)} N (compression).",
            f"At joint A: F_AB = −F_AC·cos(θ) = {fmt(f_ab)} N (tension).",
        ],
        table={"columns": ["Member", "Force (N)", "State"], "rows": [
            ["AC", fmt(f_ac), "Compression" if f_ac < 0 else "Tension"],
            ["BC", fmt(f_bc), "Compression" if f_bc < 0 else "Tension"],
            ["AB", fmt(f_ab), "Tension" if f_ab > 0 else "Compression"],
        ]},
        data={"reactions": {"Ax": ax, "Ay": ay, "Bx": 0.0, "By": by}, "members": {"AC": f_ac, "BC": f_bc, "AB": f_ab}, "span": l, "height": h, "load": p},
        assumptions=["Simple planar truss; pin joints; loads applied only at joints; weight of members neglected."],
        warnings=["Educational truss analysis only; not for structural design or safety certification."],
        visualization=visualization,
    )


@register(
    "eng-beam-analysis",
    domain=DOMAIN,
    level="advanced",
    category="structural",
    name="Beam Analysis — Reactions, Shear Force and Bending Moment",
    description="Computes support reactions, shear force, and bending moment for a simply supported beam with point loads.",
    fields=[
        ToolField("length", "Beam length L (m)", "number", required=True, default=6, min=1e-9),
        ToolField("loads", "Point loads (JSON array of {position, force, downward})", "json", required=True, default='[{"position":3,"force":10000,"downward":true}]'),
    ],
    has_visualization=True,
)
def beam_analysis(data: dict) -> dict:
    l = number(data, "length", required=True, min_value=1e-9)
    raw = text_input(data, "loads", required=True)
    try:
        loads = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Loads must be a valid JSON array.") from exc
    if not isinstance(loads, list) or len(loads) == 0:
        raise ToolInputError("Provide at least one load object.")
    total_load = 0.0
    moment_about_a = 0.0
    normalized = []
    for i, ld in enumerate(loads):
        try:
            pos = float(ld["position"]); force = float(ld["force"]); down = bool(ld.get("downward", True))
        except (KeyError, TypeError, ValueError) as exc:
            raise ToolInputError(f"Load {i} must have numeric position, force, and downward fields.") from exc
        if pos < 0 or pos > l:
            raise ToolInputError(f"Load {i} position {pos} is outside the beam [0, {l}].")
        signed = -force if down else force
        total_load += signed
        moment_about_a += pos * signed
        normalized.append({"position": pos, "force": signed, "downward": down})
    # Reactions: RB = M_A / L, RA = total_downward - RB
    rb = -moment_about_a / l
    ra = -total_load - rb
    # Shear and moment at key points
    points = sorted(set([0.0, l] + [ld["position"] for ld in normalized]))
    shear_points = []
    moment_points = []
    v = ra
    for i in range(len(points) - 1):
        x0 = points[i]; x1 = points[i + 1]
        # Apply loads at x0
        for ld in normalized:
            if abs(ld["position"] - x0) < 1e-9:
                v += ld["force"]
        shear_points.append({"x": x0, "v": v})
        m = ra * x0
        for ld in normalized:
            if ld["position"] <= x0 + 1e-9:
                m += ld["force"] * (x0 - ld["position"])
        moment_points.append({"x": x0, "m": m})
    # End moment should be ~0
    max_moment = max(abs(mp["m"]) for mp in moment_points)
    max_shear = max(abs(sp["v"]) for sp in shear_points)
    visualization = {
        "type": "beam_diagram",
        "length": l,
        "supports": [{"type": "pin", "x": 0, "reaction": ra}, {"type": "roller", "x": l, "reaction": rb}],
        "loads": [{"x": ld["position"], "force": ld["force"], "downward": ld["downward"]} for ld in normalized],
        "shear": [{"x": sp["x"], "v": sp["v"]} for sp in shear_points],
        "moment": [{"x": mp["x"], "m": mp["m"]} for mp in moment_points],
    }
    return result(
        f"Reactions: R_A = {fmt(ra)} N, R_B = {fmt(rb)} N. Max shear = {fmt(max_shear)} N; max moment = {fmt(max_moment)} N·m.",
        formula="ΣFy = 0; ΣM_A = 0; V(x) = R_A − ΣF_down; M(x) = R_A·x − ΣF·(x − a)",
        steps=[
            f"ΣM_A = 0: R_B × {fmt(l)} = Σ(F·a) → R_B = {fmt(rb)} N.",
            f"ΣFy = 0: R_A = ΣF − R_B = {fmt(ra)} N.",
            f"Shear and bending moment evaluated at {len(points)} stations along the beam.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["R_A", fmt(ra), "N"],
            ["R_B", fmt(rb), "N"],
            ["Max shear", fmt(max_shear), "N"],
            ["Max moment", fmt(max_moment), "N·m"],
        ]},
        data={"reactions": {"ra": ra, "rb": rb}, "max_shear": max_shear, "max_moment": max_moment, "shear_points": shear_points, "moment_points": moment_points, "length": l, "loads": normalized},
        assumptions=["Simply supported beam; static equilibrium; point loads only; self-weight neglected."],
        warnings=["Educational structural analysis only; not for structural design or safety certification."],
        visualization=visualization,
    )


@register(
    "eng-dc-circuit",
    domain=DOMAIN,
    level="advanced",
    category="electrical",
    name="DC Series and Parallel Circuit Solver",
    description="Computes equivalent resistance, total current, and branch currents/voltages for resistors in series or parallel.",
    fields=[
        ToolField("mode", "Circuit type", "select", required=True, default="series", options=[
            {"value": "series", "label": "Series circuit"},
            {"value": "parallel", "label": "Parallel circuit"},
        ]),
        ToolField("resistors", "Resistor values (Ω, comma-separated)", "text", required=True, default="100, 200, 300"),
        ToolField("voltage", "Source voltage (V)", "number", required=True, default=12, min=0),
    ],
    has_visualization=True,
)
def dc_circuit(data: dict) -> dict:
    mode = choose(data.get("mode"), ["series", "parallel"], label="Mode", default="series")
    raw = text_input(data, "resistors", required=True)
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    if len(parts) < 2:
        raise ToolInputError("Provide at least two resistor values.")
    try:
        resistors = [float(p) for p in parts]
    except ValueError as exc:
        raise ToolInputError("All resistor values must be numeric.") from exc
    require(all(r > 0 for r in resistors), "All resistances must be positive.")
    v = number(data, "voltage", required=True, min_value=0)
    if mode == "series":
        req = sum(resistors)
        itotal = v / req
        drops = [itotal * r for r in resistors]
        visualization = {
            "type": "circuit_diagram",
            "mode": "series",
            "source_voltage": v,
            "resistors": [{"value": r, "voltage_drop": drop, "current": itotal} for r, drop in zip(resistors, drops)],
            "total_resistance": req,
            "total_current": itotal,
        }
        summary = f"R_eq = {fmt(req)} Ω; I = {fmt(itotal)} A; voltage drops: " + ", ".join(f"{fmt(d)} V" for d in drops)
        formula = "R_eq = ΣRᵢ; I = V/R_eq; Vᵢ = I·Rᵢ"
    else:
        req = 1 / sum(1 / r for r in resistors)
        itotal = v / req
        branches = [v / r for r in resistors]
        visualization = {
            "type": "circuit_diagram",
            "mode": "parallel",
            "source_voltage": v,
            "resistors": [{"value": r, "voltage_drop": v, "current": branch} for r, branch in zip(resistors, branches)],
            "total_resistance": req,
            "total_current": itotal,
        }
        summary = f"R_eq = {fmt(req)} Ω; I_total = {fmt(itotal)} A; branch currents: " + ", ".join(f"{fmt(b)} A" for b in branches)
        formula = "1/R_eq = Σ(1/Rᵢ); I_total = V/R_eq; Iᵢ = V/Rᵢ"

    return result(
        summary,
        formula=formula,
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Source voltage", fmt(v), "V"],
            ["Equivalent resistance", fmt(req), "Ω"],
            ["Total current", fmt(itotal), "A"],
        ]},
        data={"mode": mode, "resistors": resistors, "voltage": v, "req": req, "itotal": itotal},
        assumptions=["Ideal resistors and source; steady-state DC."],
        warnings=["Educational circuit calculation only; not a substitute for certified electrical design."],
        visualization=visualization,
    )


@register(
    "eng-kcl-kvl",
    domain=DOMAIN,
    level="advanced",
    category="electrical",
    name="Kirchhoff's Current and Voltage Law Analyzer",
    description="Verifies KCL at a node (ΣI_in = ΣI_out) and KVL around a loop (ΣV = 0).",
    fields=[
        ToolField("mode", "Law to verify", "select", required=True, default="kcl", options=[
            {"value": "kcl", "label": "Kirchhoff's Current Law"},
            {"value": "kvl", "label": "Kirchhoff's Voltage Law"},
        ]),
        ToolField("values", "Values (JSON array of signed numbers)", "json", required=True, default='[5, -2, -3]'),
    ],
)
def kcl_kvl(data: dict) -> dict:
    mode = choose(data.get("mode"), ["kcl", "kvl"], label="Mode", default="kcl")
    raw = text_input(data, "values", required=True)
    try:
        values = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Values must be a valid JSON array of numbers.") from exc
    if not isinstance(values, list) or len(values) < 2:
        raise ToolInputError("Provide at least two numeric values.")
    try:
        values = [float(v) for v in values]
    except (TypeError, ValueError) as exc:
        raise ToolInputError("All values must be numeric.") from exc
    total = sum(values)
    tol = 1e-9
    satisfied = abs(total) < tol
    if mode == "kcl":
        summary = f"KCL: ΣI = {fmt(total)} A → {'satisfied' if satisfied else 'NOT satisfied'} (currents entering positive, leaving negative)."
        formula = "ΣI_in = ΣI_out  ⟺  ΣI = 0"
    else:
        summary = f"KVL: ΣV = {fmt(total)} V → {'satisfied' if satisfied else 'NOT satisfied'} (voltage rises positive, drops negative)."
        formula = "ΣV = 0 around a closed loop"

    return result(
        summary,
        formula=formula,
        table={"columns": ["Index", "Value", "Sign"], "rows": [
            [str(i + 1), fmt(v), "+" if v >= 0 else "−"] for i, v in enumerate(values)
        ] + [["Σ", fmt(total), "✓" if satisfied else "✗"]]},
        data={"mode": mode, "values": values, "sum": total, "satisfied": satisfied},
        assumptions=["Ideal circuit elements; all values referenced to the same sign convention."],
        warnings=["Educational circuit law verification only; not a substitute for certified electrical design."],
    )


# ---- Additional Advanced ------------------------------------------------------


@register(
    "eng-wheatstone-bridge",
    domain=DOMAIN,
    level="advanced",
    category="electrical",
    name="Wheatstone Bridge Calculator",
    description="Computes the unknown resistance in a balanced Wheatstone bridge: Rx = R2 · R3 / R1, and the bridge output voltage when unbalanced.",
    fields=[
        ToolField("r1", "Resistor R1 (Ω)", "number", required=True, default=1000, min=1e-9),
        ToolField("r2", "Resistor R2 (Ω)", "number", required=True, default=1000, min=1e-9),
        ToolField("r3", "Resistor R3 (Ω)", "number", required=True, default=1000, min=1e-9),
        ToolField("source_voltage", "Source voltage Vs (V)", "number", default=12, min=0),
        ToolField("rx", "Unknown resistor Rx (Ω, optional)", "number", required=False),
    ],
)
def wheatstone_bridge(data: dict) -> dict:
    r1 = number(data, "r1", required=True, min_value=1e-9)
    r2 = number(data, "r2", required=True, min_value=1e-9)
    r3 = number(data, "r3", required=True, min_value=1e-9)
    vs = number(data, "source_voltage", required=False, default=12, min_value=0)
    rx_raw = data.get("rx")
    rx = None
    if rx_raw is not None and str(rx_raw).strip() != "":
        rx = number(data, "rx", required=True, min_value=1e-9)
    if rx is None:
        # Solve for Rx given balanced bridge: Rx = R2 * R3 / R1
        rx = r2 * r3 / r1
        summary = f"Balanced bridge: unknown Rx = {fmt(rx, 3)} Ω (Rx = R2 · R3 / R1)."
        formula = "Rx = R2 · R3 / R1 (balanced)"
        data_out = {"r1": r1, "r2": r2, "r3": r3, "source_voltage": vs, "rx": rx, "balanced": True, "v_out": 0.0}
    else:
        # Unbalanced: V_out = Vs · (Rx/(R1+Rx) − R3/(R2+Rx)) depending on arrangement
        # Simplified: V_out = Vs · (R2/(R1+R2) − Rx/(R3+Rx))
        v_out = vs * (r2 / (r1 + r2) - rx / (r3 + rx))
        balanced = abs(v_out) < 1e-9
        summary = f"Unbalanced bridge: V_out = {fmt(v_out, 4)} V; Rx = {fmt(rx, 3)} Ω."
        formula = "V_out = Vs · (R2/(R1+R2) − Rx/(R3+Rx))"
        data_out = {"r1": r1, "r2": r2, "r3": r3, "source_voltage": vs, "rx": rx, "balanced": balanced, "v_out": v_out}

    return result(
        summary,
        formula=formula,
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["R1", fmt(r1), "Ω"],
            ["R2", fmt(r2), "Ω"],
            ["R3", fmt(r3), "Ω"],
            ["Source voltage", fmt(vs), "V"],
            ["Unknown Rx", fmt(rx, 3), "Ω"],
            ["Bridge output", fmt(data_out["v_out"], 4), "V"],
        ]},
        data=data_out,
        assumptions=["Ideal resistors; bridge drawn with Rx in one arm; high-impedance voltmeter."],
        warnings=["Educational circuit calculation only; not a substitute for certified electrical design."],
    )



# ---- Expert -----------------------------------------------------------------


@register(
    "eng-rc-transient",
    domain=DOMAIN,
    level="expert",
    category="electrical",
    name="RC Circuit Transient Simulator",
    description="Simulates the step response of a series RC circuit: V_c(t) = V_s·(1 − e^(−t/RC)) for charging.",
    fields=[
        ToolField("voltage", "Source voltage V_s (V)", "number", required=True, default=12, min=0),
        ToolField("resistance", "Resistance R (Ω)", "number", required=True, default=1000, min=1e-9),
        ToolField("capacitance", "Capacitance C (F)", "number", required=True, default=100e-6, min=1e-15),
        ToolField("time", "Time t (s)", "number", required=True, default=0.1, min=0),
        ToolField("mode", "Response type", "select", required=True, default="charging", options=[
            {"value": "charging", "label": "Charging"},
            {"value": "discharging", "label": "Discharging"},
        ]),
    ],
    has_visualization=True,
)
def rc_transient(data: dict) -> dict:
    vs = number(data, "voltage", required=True, min_value=0)
    r = number(data, "resistance", required=True, min_value=1e-9)
    c = number(data, "capacitance", required=True, min_value=1e-15)
    t = number(data, "time", required=True, min_value=0)
    mode = choose(data.get("mode"), ["charging", "discharging"], label="Mode", default="charging")
    tau = r * c
    if mode == "charging":
        vc = vs * (1 - math.exp(-t / tau))
        vr = vs - vc
        summary = f"At t = {fmt(t)} s: V_c = {fmt(vc, 4)} V, V_R = {fmt(vr, 4)} V, τ = {fmt(tau, 6)} s."
        formula = "V_c(t) = V_s·(1 − e^(−t/RC)); τ = RC"
    else:
        vc = vs * math.exp(-t / tau)
        vr = -vc
        summary = f"At t = {fmt(t)} s: V_c = {fmt(vc, 4)} V (discharging from {fmt(vs)} V), τ = {fmt(tau, 6)} s."
        formula = "V_c(t) = V₀·e^(−t/RC); τ = RC"
    # Generate curve points for visualization
    n_points = 25
    curve = []
    for i in range(n_points + 1):
        tt = t * i / n_points
        if mode == "charging":
            vv = vs * (1 - math.exp(-tt / tau))
        else:
            vv = vs * math.exp(-tt / tau)
        curve.append({"t": tt, "v_c": vv})
    visualization = {
        "type": "line_chart",
        "title": f"RC Circuit {mode.capitalize()} Response",
        "x_label": "Time (s)",
        "y_label": "Capacitor Voltage (V)",
        "series": [{"name": "V_c(t)", "points": curve, "color": "#1f6feb"}],
        "tau": tau,
        "final_voltage": vs,
    }
    return result(
        summary,
        formula=formula,
        steps=[
            f"Time constant τ = R·C = {fmt(r)} × {fmt(c, 6)} = {fmt(tau, 6)} s.",
            f"At t = {fmt(t)} s: t/τ = {fmt(t / tau, 4)}.",
            f"V_c = {fmt(vc, 4)} V.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Time constant τ", fmt(tau, 6), "s"],
            ["Capacitor voltage V_c", fmt(vc, 4), "V"],
            ["Resistor voltage V_R", fmt(vr, 4), "V"],
        ]},
        data={"voltage": vs, "resistance": r, "capacitance": c, "time": t, "tau": tau, "v_c": vc, "v_r": vr, "mode": mode, "curve": curve},
        assumptions=["Ideal RC circuit; step input at t = 0; no initial capacitor charge (charging) or fully charged (discharging)."],
        warnings=["Educational circuit simulation only; not a substitute for certified electrical design."],
        visualization=visualization,
    )


@register(
    "eng-three-phase-power",
    domain=DOMAIN,
    level="expert",
    category="electrical",
    name="Three-Phase Electrical Power Calculator",
    description="Computes total three-phase power P = √3·V_L·I_L·pf and per-phase quantities for balanced loads.",
    fields=[
        ToolField("line_voltage", "Line voltage V_L (V, RMS)", "number", required=True, default=400, min=1e-9),
        ToolField("line_current", "Line current I_L (A, RMS)", "number", required=True, default=10, min=0),
        ToolField("power_factor", "Power factor (0 to 1)", "number", required=True, default=0.85, min=0, max=1),
        ToolField("connection", "Connection type", "select", required=True, default="star", options=[
            {"value": "star", "label": "Star (Wye)"},
            {"value": "delta", "label": "Delta"},
        ]),
    ],
)
def three_phase_power(data: dict) -> dict:
    vl = number(data, "line_voltage", required=True, min_value=1e-9)
    il = number(data, "line_current", required=True, min_value=0)
    pf = number(data, "power_factor", required=True, min_value=0, max_value=1)
    connection = choose(data.get("connection"), ["star", "delta"], label="Connection", default="star")
    sqrt3 = math.sqrt(3)
    p_total = sqrt3 * vl * il * pf
    s_total = sqrt3 * vl * il
    q_total = math.sqrt(max(0.0, s_total ** 2 - p_total ** 2))
    if connection == "star":
        v_phase = vl / sqrt3
        i_phase = il
    else:
        v_phase = vl
        i_phase = il / sqrt3
    summary = f"P = {fmt(p_total, 3)} W ({fmt(p_total / 1000, 3)} kW); Q = {fmt(q_total, 3)} var; S = {fmt(s_total, 3)} VA."
    return result(
        summary,
        formula="P = √3·V_L·I_L·pf; S = √3·V_L·I_L; Q = √(S² − P²)",
        steps=[
            f"Apparent power S = √3 × {fmt(vl)} × {fmt(il)} = {fmt(s_total, 3)} VA.",
            f"Real power P = S × {fmt(pf)} = {fmt(p_total, 3)} W.",
            f"Reactive power Q = √(S² − P²) = {fmt(q_total, 3)} var.",
            f"Phase values ({connection}): V_phase = {fmt(v_phase, 3)} V, I_phase = {fmt(i_phase, 3)} A.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Line voltage", fmt(vl), "V"],
            ["Line current", fmt(il), "A"],
            ["Power factor", fmt(pf), "—"],
            ["Real power P", fmt(p_total, 3), "W"],
            ["Apparent power S", fmt(s_total, 3), "VA"],
            ["Reactive power Q", fmt(q_total, 3), "var"],
        ]},
        data={"line_voltage": vl, "line_current": il, "power_factor": pf, "connection": connection, "p_total": p_total, "s_total": s_total, "q_total": q_total, "v_phase": v_phase, "i_phase": i_phase},
        assumptions=["Balanced three-phase load; sinusoidal steady-state; RMS values."],
        warnings=["Educational power calculation only; not for power-system design or protection settings."],
    )


@register(
    "eng-pipe-head-loss",
    domain=DOMAIN,
    level="expert",
    category="fluids",
    name="Pipe Head Loss and Pump Power Calculator",
    description="Computes Darcy–Weisbach head loss h_f = f(L/D)(v²/2g) and required pump power P = ρ·g·Q·H.",
    fields=[
        ToolField("diameter", "Pipe diameter D (m)", "number", required=True, default=0.1, min=1e-9),
        ToolField("length", "Pipe length L (m)", "number", required=True, default=100, min=1e-9),
        ToolField("velocity", "Flow velocity v (m/s)", "number", required=True, default=2, min=0),
        ToolField("friction_factor", "Darcy friction factor f", "number", required=True, default=0.02, min=1e-6, max=1),
        ToolField("density", "Fluid density ρ (kg/m³)", "number", required=True, default=1000, min=1e-9),
        ToolField("flow_rate", "Volumetric flow rate Q (m³/s)", "number", required=True, default=0.0157, min=1e-12),
        ToolField("head", "Pump head H (m)", "number", required=True, default=30, min=0),
        ToolField("gravity", "Gravity g (m/s²)", "number", required=True, default=9.80665, min=1e-9),
    ],
)
def pipe_head_loss(data: dict) -> dict:
    d = number(data, "diameter", required=True, min_value=1e-9)
    l = number(data, "length", required=True, min_value=1e-9)
    v = number(data, "velocity", required=True, min_value=0)
    f = number(data, "friction_factor", required=True, min_value=1e-6, max_value=1)
    rho = number(data, "density", required=True, min_value=1e-9)
    q = number(data, "flow_rate", required=True, min_value=1e-12)
    h_pump = number(data, "head", required=True, min_value=0)
    g = number(data, "gravity", required=True, min_value=1e-9)
    hf = f * (l / d) * (v ** 2 / (2 * g))
    pressure_drop = rho * g * hf
    pump_power = rho * g * q * h_pump
    summary = f"Head loss h_f = {fmt(hf, 4)} m; pressure drop = {fmt(pressure_drop, 3)} Pa; pump power = {fmt(pump_power, 3)} W ({fmt(pump_power / 1000, 4)} kW)."
    return result(
        summary,
        formula="h_f = f·(L/D)·(v²/2g); ΔP = ρ·g·h_f; P_pump = ρ·g·Q·H",
        steps=[
            f"Velocity head v²/2g = {fmt(v ** 2 / (2 * g), 6)} m.",
            f"h_f = {fmt(f)} × ({fmt(l)} / {fmt(d)}) × {fmt(v ** 2 / (2 * g), 6)} = {fmt(hf, 4)} m.",
            f"ΔP = {fmt(rho)} × {fmt(g)} × {fmt(hf, 4)} = {fmt(pressure_drop, 3)} Pa.",
            f"P_pump = {fmt(rho)} × {fmt(g)} × {fmt(q)} × {fmt(h_pump)} = {fmt(pump_power, 3)} W.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Head loss h_f", fmt(hf, 4), "m"],
            ["Pressure drop ΔP", fmt(pressure_drop, 3), "Pa"],
            ["Pump power", fmt(pump_power, 3), "W"],
            ["Pump power", fmt(pump_power / 1000, 4), "kW"],
        ]},
        data={"diameter": d, "length": l, "velocity": v, "friction_factor": f, "density": rho, "flow_rate": q, "head": h_pump, "gravity": g, "head_loss": hf, "pressure_drop": pressure_drop, "pump_power": pump_power},
        assumptions=["Steady incompressible flow; constant friction factor; minor losses neglected."],
        warnings=["Educational fluid mechanics only; not for pump or piping system design."],
    )


@register(
    "eng-control-first-order",
    domain=DOMAIN,
    level="expert",
    category="control_systems",
    name="First-Order Control System Response Simulator",
    description="Simulates the step response of a first-order system y(t) = K·(1 − e^(−t/τ)) with time constant and settling time.",
    fields=[
        ToolField("gain", "DC gain K", "number", required=True, default=1, min=0),
        ToolField("time_constant", "Time constant τ (s)", "number", required=True, default=5, min=1e-9),
        ToolField("time", "Time t (s)", "number", required=True, default=10, min=0),
        ToolField("step_magnitude", "Step input magnitude", "number", required=True, default=1, min=0),
    ],
    has_visualization=True,
)
def control_first_order(data: dict) -> dict:
    k = number(data, "gain", required=True, min_value=0)
    tau = number(data, "time_constant", required=True, min_value=1e-9)
    t = number(data, "time", required=True, min_value=0)
    step = number(data, "step_magnitude", required=True, min_value=0)
    y = k * step * (1 - math.exp(-t / tau))
    settling_2pct = 4 * tau
    settling_5pct = 3 * tau
    y_final = k * step
    summary = f"At t = {fmt(t)} s: y(t) = {fmt(y, 4)} (final value {fmt(y_final, 4)}, τ = {fmt(tau, 3)} s)."
    formula = "y(t) = K·M·(1 − e^(−t/τ)); t_s(2%) ≈ 4τ"
    curve = []
    n_points = 50
    for i in range(n_points + 1):
        tt = settling_2pct * i / n_points
        yy = k * step * (1 - math.exp(-tt / tau))
        curve.append({"t": tt, "y": yy})
    visualization = {
        "type": "line_chart",
        "title": "First-Order Step Response",
        "x_label": "Time (s)",
        "y_label": "Output y(t)",
        "series": [
            {"name": "y(t)", "points": curve, "color": "#1f6feb"},
            {"name": "Final value", "points": [{"t": 0, "y": y_final}, {"t": settling_2pct, "y": y_final}], "color": "#dc2626", "dashed": True},
        ],
        "tau": tau,
        "final_value": y_final,
        "settling_time_2pct": settling_2pct,
    }
    return result(
        summary,
        formula=formula,
        steps=[
            f"Time constant τ = {fmt(tau, 3)} s.",
            f"Final value y(∞) = K × M = {fmt(k)} × {fmt(step)} = {fmt(y_final, 4)}.",
            f"At t = {fmt(t)} s: y = {fmt(y_final, 4)} × (1 − e^(−{fmt(t / tau, 4)})) = {fmt(y, 4)}.",
            f"2% settling time t_s ≈ 4τ = {fmt(settling_2pct, 3)} s.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["DC gain K", fmt(k), "—"],
            ["Time constant τ", fmt(tau, 3), "s"],
            ["Final value", fmt(y_final, 4), "—"],
            ["Output at t", fmt(y, 4), "—"],
            ["2% settling time", fmt(settling_2pct, 3), "s"],
        ]},
        data={"gain": k, "time_constant": tau, "time": t, "step_magnitude": step, "final_value": y_final, "output": y, "settling_time_2pct": settling_2pct, "curve": curve},
        assumptions=["Linear time-invariant first-order system; unit step input; zero initial conditions."],
        warnings=["Educational control-systems model only; not for controller design or safety-critical systems."],
        visualization=visualization,
    )


