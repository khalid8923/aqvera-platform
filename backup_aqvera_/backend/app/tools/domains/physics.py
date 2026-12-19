"""Physics tools (40).

Deterministic mechanics, electricity, waves, thermodynamics, optics, and modern
physics. Calculations use SI units unless a field explicitly says otherwise.
Numerical models (for example projectile motion with quadratic drag) are
labelled as educational approximations.
"""

from __future__ import annotations

import math
import re
from typing import Any, Optional

import numpy as np
from scipy import constants as const
from scipy import special

from app.tools.helpers import (
    boolean,
    choose,
    fmt,
    integer,
    number,
    numbers_input,
    require,
    result,
    text_input,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "physics"
G = 9.80665
SOUND_SPEED = 343.0
WATER_DENSITY = 1000.0
I0 = 1e-12
WIEN_B = 2.897771955e-3


def _radians(degrees: float) -> float:
    return math.radians(degrees)


@register(
    "phys-projectile-motion",
    domain=DOMAIN,
    level="core",
    category="mechanics",
    name="Projectile Motion",
    description="Computes range, maximum height, flight time, and velocity components for ideal projectile motion.",
    fields=[
        ToolField("speed", "Initial speed v₀ (m/s)", "number", required=True, default=20, min=0),
        ToolField("angle", "Launch angle (°)", "number", required=True, default=45, min=-90, max=90),
        ToolField("height", "Initial height (m)", "number", default=0, min=0),
        ToolField("gravity", "Gravity g (m/s²)", "number", default=G, min=1e-6),
    ],
    has_visualization=True,
)
def projectile_motion(data: dict) -> dict:
    speed = number(data, "speed", required=True, min_value=0)
    angle = number(data, "angle", required=True, min_value=-90, max_value=90)
    height = number(data, "height", default=0, min_value=0)
    gravity = number(data, "gravity", default=G, min_value=1e-6)
    radians = _radians(angle)
    vx = speed * math.cos(radians)
    vy = speed * math.sin(radians)
    discriminant = vy ** 2 + 2 * gravity * height
    flight_time = (vy + math.sqrt(max(0.0, discriminant))) / gravity
    range_value = vx * flight_time
    max_height = height + (vy ** 2) / (2 * gravity) if vy > 0 else height
    impact_speed = math.hypot(vx, vy - gravity * flight_time)
    return result(
        f"Range {fmt(range_value, 4)} m, max height {fmt(max_height, 4)} m, flight time {fmt(flight_time, 4)} s.",
        formula="x = v₀cosθ·t; y = h + v₀sinθ·t − ½gt²; R = v₀cosθ·t_flight",
        steps=[
            f"Components: vₓ = {fmt(vx, 4)} m/s, v_y = {fmt(vy, 4)} m/s.",
            f"Flight time from y = 0: t = {fmt(flight_time, 4)} s.",
            f"Horizontal range: R = vₓ·t = {fmt(range_value, 4)} m.",
            f"Impact speed: {fmt(impact_speed, 4)} m/s.",
        ],
        data={"range": range_value, "max_height": max_height, "flight_time": flight_time, "vx": vx, "vy": vy, "impact_speed": impact_speed},
        assumptions=["Air resistance is ignored and gravity is constant.", "The launch and landing surface may differ in height."],
        visualization={"type": "trajectory", "v0": speed, "angle": angle, "h0": height, "g": gravity},
    )


@register(
    "phys-kinematics",
    domain=DOMAIN,
    level="core",
    category="mechanics",
    name="Kinematics Solver",
    description="Solves uniform-acceleration motion when any three of u, v, a, t, and s are supplied.",
    fields=[
        ToolField("u", "Initial velocity u (m/s)", "number", default=0),
        ToolField("v", "Final velocity v (m/s)", "number"),
        ToolField("a", "Acceleration a (m/s²)", "number", default=2),
        ToolField("t", "Time t (s)", "number", default=3),
        ToolField("s", "Displacement s (m)", "number"),
    ],
)
def kinematics(data: dict) -> dict:
    supplied = {
        key: number(data, key, required=False) if data.get(key) not in (None, "") else None
        for key in ("u", "v", "a", "t", "s")
    }
    known = {key: value for key, value in supplied.items() if value is not None}
    if len(known) < 3:
        raise ToolInputError("Provide at least three of u, v, a, t, and s.")
    if len(known) > 3:
        raise ToolInputError("Provide exactly three known values so the remaining two can be solved.")
    unknown = [key for key in supplied if key not in known]
    import sympy as sp

    symbols = {key: sp.Symbol(key) for key in ("u", "v", "a", "t", "s")}
    equations = [
        sp.Eq(symbols["v"], symbols["u"] + symbols["a"] * symbols["t"]),
        sp.Eq(symbols["s"], symbols["u"] * symbols["t"] + sp.Rational(1, 2) * symbols["a"] * symbols["t"] ** 2),
        sp.Eq(symbols["v"] ** 2, symbols["u"] ** 2 + 2 * symbols["a"] * symbols["s"]),
        sp.Eq(symbols["s"], (symbols["u"] + symbols["v"]) * symbols["t"] / 2),
    ]
    substitutions = {symbols[key]: value for key, value in known.items()}
    try:
        solutions = sp.solve([equation.subs(substitutions) for equation in equations], [symbols[key] for key in unknown], dict=True)
    except Exception as exc:
        raise ToolInputError(f"The values could not be solved consistently: {exc}") from exc
    if not solutions:
        raise ToolInputError("These values are inconsistent under uniform acceleration.")
    solution = solutions[0]
    values = {}
    for key in unknown:
        value = solution.get(symbols[key])
        if value is None:
            raise ToolInputError("The system did not determine every missing value.")
        numeric = float(sp.N(value))
        if not math.isfinite(numeric):
            raise ToolInputError("The solution is not finite; check the supplied values.")
        values[key] = numeric
    merged = {**known, **values}
    return result(
        "; ".join(f"{key} = {fmt(value, 6)}" for key, value in values.items()) + ".",
        formula="v = u + at; s = ut + ½at²; v² = u² + 2as; s = (u+v)t/2",
        table={"columns": ["Variable", "Value"], "rows": [[key, fmt(value, 6)] for key, value in merged.items()]},
        data=merged,
        assumptions=["Acceleration is constant and motion is one-dimensional."],
    )


@register(
    "phys-newton-laws",
    domain=DOMAIN,
    level="core",
    category="mechanics",
    name="Newton's Laws",
    description="Computes net force, acceleration, friction, or the force on an incline.",
    fields=[
        ToolField("mode", "Mode", "select", default="force", options=[
            {"value": "force", "label": "F = ma"},
            {"value": "friction", "label": "Friction"},
            {"value": "incline", "label": "Inclined plane"},
        ]),
        ToolField("mass", "Mass (kg)", "number", required=True, default=10, min=1e-9),
        ToolField("acceleration", "Acceleration (m/s²)", "number", default=2),
        ToolField("force", "Applied force (N)", "number", default=50),
        ToolField("friction", "Friction coefficient μ", "number", default=0.3, min=0),
        ToolField("angle", "Incline angle (°)", "number", default=30),
        ToolField("gravity", "Gravity g (m/s²)", "number", default=G, min=1e-6),
    ],
)
def newton_laws(data: dict) -> dict:
    mode = choose(data.get("mode"), ["force", "friction", "incline"], label="Mode", default="force")
    mass = number(data, "mass", required=True, min_value=1e-9)
    gravity = number(data, "gravity", default=G, min_value=1e-6)
    if mode == "force":
        acceleration = number(data, "acceleration", default=2)
        force = mass * acceleration
        return result(
            f"F = {fmt(force, 6)} N for m = {fmt(mass)} kg and a = {fmt(acceleration)} m/s².",
            formula="F = ma",
            data={"force": force, "mass": mass, "acceleration": acceleration},
            assumptions=["Net force is assumed to be the only force acting along the motion direction."],
        )
    if mode == "friction":
        coefficient = number(data, "friction", default=0.3, min_value=0)
        normal = mass * gravity
        friction_force = coefficient * normal
        acceleration = friction_force / mass
        return result(
            f"Normal force {fmt(normal, 4)} N; friction {fmt(friction_force, 4)} N; deceleration {fmt(acceleration, 4)} m/s².",
            formula="N = mg; f = μN; a = f/m",
            data={"normal": normal, "friction": friction_force, "deceleration": acceleration},
            assumptions=["The surface is horizontal and kinetic friction is used."],
        )
    angle = number(data, "angle", default=30)
    radians = _radians(angle)
    parallel = mass * gravity * math.sin(radians)
    normal = mass * gravity * math.cos(radians)
    coefficient = number(data, "friction", default=0, min_value=0)
    friction_force = coefficient * normal
    net = parallel - friction_force
    acceleration = net / mass
    return result(
        f"Component along incline {fmt(parallel, 4)} N; normal {fmt(normal, 4)} N; net acceleration {fmt(acceleration, 4)} m/s².",
        formula="F∥ = mg sinθ; N = mg cosθ; f = μN; a = (F∥ − f)/m",
        data={"parallel": parallel, "normal": normal, "friction": friction_force, "acceleration": acceleration},
        assumptions=["The incline is frictionless unless μ > 0 is supplied."],
    )


@register(
    "phys-work-energy",
    domain=DOMAIN,
    level="core",
    category="energy",
    name="Work & Energy",
    description="Computes work, kinetic energy, gravitational potential energy, or power.",
    fields=[
        ToolField("mode", "Mode", "select", default="work", options=[
            {"value": "work", "label": "Work"},
            {"value": "kinetic", "label": "Kinetic energy"},
            {"value": "potential", "label": "Potential energy"},
            {"value": "power", "label": "Power"},
        ]),
        ToolField("force", "Force (N)", "number", default=50),
        ToolField("distance", "Distance (m)", "number", default=10),
        ToolField("angle", "Force angle (°)", "number", default=0),
        ToolField("mass", "Mass (kg)", "number", default=10, min=0),
        ToolField("velocity", "Velocity (m/s)", "number", default=5),
        ToolField("height", "Height (m)", "number", default=3),
        ToolField("time", "Time (s)", "number", default=2, min=1e-9),
        ToolField("gravity", "Gravity g (m/s²)", "number", default=G, min=1e-6),
    ],
)
def work_energy(data: dict) -> dict:
    mode = choose(data.get("mode"), ["work", "kinetic", "potential", "power"], label="Mode", default="work")
    if mode == "work":
        force = number(data, "force", default=50)
        distance = number(data, "distance", default=10)
        angle = number(data, "angle", default=0)
        work = force * distance * math.cos(_radians(angle))
        return result(f"W = {fmt(work, 6)} J.", formula="W = Fd cosθ", data={"work": work})
    if mode == "kinetic":
        mass = number(data, "mass", default=10, min_value=0)
        velocity = number(data, "velocity", default=5)
        energy = 0.5 * mass * velocity ** 2
        return result(f"KE = {fmt(energy, 6)} J.", formula="KE = ½mv²", data={"kinetic_energy": energy})
    if mode == "potential":
        mass = number(data, "mass", default=10, min_value=0)
        height = number(data, "height", default=3)
        gravity = number(data, "gravity", default=G, min_value=1e-6)
        energy = mass * gravity * height
        return result(f"PE = {fmt(energy, 6)} J.", formula="PE = mgh", data={"potential_energy": energy})
    force = number(data, "force", default=50)
    distance = number(data, "distance", default=10)
    time = number(data, "time", default=2, min_value=1e-9)
    power = force * distance / time
    return result(f"P = {fmt(power, 6)} W.", formula="P = W/t = Fd/t", data={"power": power})


@register(
    "phys-momentum",
    domain=DOMAIN,
    level="core",
    category="mechanics",
    name="Momentum & Collisions",
    description="Computes momentum and solves one-dimensional elastic or perfectly inelastic collisions.",
    fields=[
        ToolField("mode", "Mode", "select", default="elastic", options=[
            {"value": "momentum", "label": "Momentum only"},
            {"value": "elastic", "label": "Elastic collision"},
            {"value": "inelastic", "label": "Perfectly inelastic collision"},
        ]),
        ToolField("mass1", "Mass 1 (kg)", "number", required=True, default=2, min=1e-9),
        ToolField("velocity1", "Velocity 1 (m/s)", "number", required=True, default=3),
        ToolField("mass2", "Mass 2 (kg)", "number", default=3, min=1e-9),
        ToolField("velocity2", "Velocity 2 (m/s)", "number", default=-2),
    ],
)
def momentum(data: dict) -> dict:
    mode = choose(data.get("mode"), ["momentum", "elastic", "inelastic"], label="Mode", default="elastic")
    m1 = number(data, "mass1", required=True, min_value=1e-9)
    u1 = number(data, "velocity1", required=True)
    if mode == "momentum":
        p = m1 * u1
        return result(f"p = {fmt(p, 6)} kg·m/s.", formula="p = mv", data={"momentum": p})
    m2 = number(data, "mass2", default=3, min_value=1e-9)
    u2 = number(data, "velocity2", default=-2)
    if mode == "elastic":
        v1 = ((m1 - m2) * u1 + 2 * m2 * u2) / (m1 + m2)
        v2 = ((m2 - m1) * u2 + 2 * m1 * u1) / (m1 + m2)
    else:
        v1 = v2 = (m1 * u1 + m2 * u2) / (m1 + m2)
    initial_ke = 0.5 * m1 * u1 ** 2 + 0.5 * m2 * u2 ** 2
    final_ke = 0.5 * m1 * v1 ** 2 + 0.5 * m2 * v2 ** 2
    return result(
        f"Final velocities: v₁ = {fmt(v1, 6)} m/s, v₂ = {fmt(v2, 6)} m/s; energy lost {fmt(initial_ke - final_ke, 6)} J.",
        formula="p_i = p_f; elastic: KE_i = KE_f; inelastic: common final velocity",
        table={"columns": ["Quantity", "Initial", "Final"], "rows": [["Velocity 1", fmt(u1, 6), fmt(v1, 6)], ["Velocity 2", fmt(u2, 6), fmt(v2, 6)], ["Kinetic energy", fmt(initial_ke, 6), fmt(final_ke, 6)]]},
        data={"v1": v1, "v2": v2, "energy_lost": initial_ke - final_ke},
        assumptions=["Collision is one-dimensional and external forces are negligible."],
    )


@register(
    "phys-circular-motion",
    domain=DOMAIN,
    level="core",
    category="mechanics",
    name="Circular Motion",
    description="Computes angular velocity, centripetal acceleration/force, and period for circular motion.",
    fields=[
        ToolField("radius", "Radius r (m)", "number", required=True, default=2, min=1e-9),
        ToolField("speed", "Tangential speed v (m/s)", "number", default=6, min=0),
        ToolField("mass", "Mass m (kg)", "number", default=1, min=1e-9),
        ToolField("period", "Period T (s, optional)", "number", min=1e-9),
    ],
)
def circular_motion(data: dict) -> dict:
    radius = number(data, "radius", required=True, min_value=1e-9)
    mass = number(data, "mass", default=1, min_value=1e-9)
    period_raw = data.get("period")
    if period_raw not in (None, ""):
        period = number(data, "period", min_value=1e-9)
        speed = 2 * math.pi * radius / period
    else:
        speed = number(data, "speed", default=6, min_value=0)
        period = 2 * math.pi * radius / speed if speed > 0 else float("inf")
    acceleration = speed ** 2 / radius
    force = mass * acceleration
    omega = speed / radius if radius else 0.0
    return result(
        f"v = {fmt(speed, 4)} m/s, a_c = {fmt(acceleration, 4)} m/s², F_c = {fmt(force, 4)} N, T = {fmt(period, 4)} s.",
        formula="a_c = v²/r; F_c = mv²/r; ω = v/r; T = 2πr/v",
        data={"speed": speed, "acceleration": acceleration, "force": force, "period": period, "omega": omega},
        assumptions=["Uniform circular motion with constant speed."],
    )


@register(
    "phys-gravitation",
    domain=DOMAIN,
    level="core",
    category="gravitation",
    name="Gravitation",
    description="Computes gravitational force, orbital speed/period, or escape velocity.",
    fields=[
        ToolField("mode", "Mode", "select", default="force", options=[
            {"value": "force", "label": "Newtonian force"},
            {"value": "orbit", "label": "Orbital speed & period"},
            {"value": "escape", "label": "Escape velocity"},
        ]),
        ToolField("mass1", "Mass 1 / central mass (kg)", "number", required=True, default=5.972e24, min=1e-9),
        ToolField("mass2", "Mass 2 (kg)", "number", default=70, min=1e-9),
        ToolField("distance", "Separation / orbital radius (m)", "number", required=True, default=6.771e6, min=1e-9),
    ],
)
def gravitation(data: dict) -> dict:
    mode = choose(data.get("mode"), ["force", "orbit", "escape"], label="Mode", default="force")
    mass1 = number(data, "mass1", required=True, min_value=1e-9)
    distance = number(data, "distance", required=True, min_value=1e-9)
    if mode == "force":
        mass2 = number(data, "mass2", default=70, min_value=1e-9)
        force = const.G * mass1 * mass2 / distance ** 2
        return result(f"F = {fmt(force, 6)} N.", formula="F = Gm₁m₂/r²", data={"force": force, "G": const.G})
    if mode == "orbit":
        speed = math.sqrt(const.G * mass1 / distance)
        period = 2 * math.pi * distance / speed
        return result(f"Orbital speed {fmt(speed, 4)} m/s; period {fmt(period, 4)} s ({fmt(period / 3600, 4)} h).", formula="v = √(GM/r); T = 2πr/v", data={"speed": speed, "period": period})
    escape = math.sqrt(2 * const.G * mass1 / distance)
    return result(f"Escape velocity = {fmt(escape, 4)} m/s ({fmt(escape / 1000, 4)} km/s).", formula="v_esc = √(2GM/r)", data={"escape_velocity": escape})


@register(
    "phys-ohm-law",
    domain=DOMAIN,
    level="core",
    category="electricity",
    name="Ohm's Law",
    description="Solves V = IR, computes power, and combines resistors in series or parallel.",
    fields=[
        ToolField("mode", "Mode", "select", default="basic", options=[
            {"value": "basic", "label": "V = IR"},
            {"value": "series", "label": "Series resistors"},
            {"value": "parallel", "label": "Parallel resistors"},
            {"value": "power", "label": "Electrical power"},
        ]),
        ToolField("voltage", "Voltage V (V)", "number", default=12),
        ToolField("current", "Current I (A)", "number", default=2),
        ToolField("resistance", "Resistance R (Ω)", "number", default=6, min=1e-12),
        ToolField("resistances", "Resistor list (Ω)", "text", default="4, 6, 12"),
    ],
)
def ohm_law(data: dict) -> dict:
    mode = choose(data.get("mode"), ["basic", "series", "parallel", "power"], label="Mode", default="basic")
    if mode == "basic":
        voltage = number(data, "voltage", default=12)
        current = number(data, "current", default=2)
        resistance = voltage / current if current != 0 else float("inf")
        return result(f"R = {fmt(resistance, 6)} Ω; P = {fmt(voltage * current, 6)} W.", formula="V = IR; P = VI", data={"resistance": resistance, "power": voltage * current})
    if mode == "power":
        voltage = number(data, "voltage", default=12)
        current = number(data, "current", default=2)
        resistance = number(data, "resistance", default=6, min_value=1e-12)
        return result(
            f"P = {fmt(voltage * current, 6)} W; also V²/R = {fmt(voltage ** 2 / resistance, 6)} W and I²R = {fmt(current ** 2 * resistance, 6)} W.",
            formula="P = VI = V²/R = I²R",
            data={"power_vi": voltage * current, "power_v2r": voltage ** 2 / resistance, "power_i2r": current ** 2 * resistance},
        )
    values = numbers_input(data, "resistances", min_items=1, max_items=100)
    require(all(value > 0 for value in values), "Resistances must be positive.")
    if mode == "series":
        total = sum(values)
        formula = "R_eq = R₁ + R₂ + …"
    else:
        total = 1 / sum(1 / value for value in values)
        formula = "1/R_eq = 1/R₁ + 1/R₂ + …"
    return result(
        f"Equivalent resistance = {fmt(total, 6)} Ω.",
        formula=formula,
        table={"columns": ["Resistor", "Ω"], "rows": [[i + 1, fmt(value, 6)] for i, value in enumerate(values)]},
        data={"equivalent_resistance": total, "mode": mode},
    )


@register(
    "phys-electric-power",
    domain=DOMAIN,
    level="core",
    category="electricity",
    name="Electric Energy Cost",
    description="Computes electrical energy use and cost from power, time, and a tariff.",
    fields=[
        ToolField("power", "Power (W)", "number", required=True, default=1500, min=0),
        ToolField("hours", "Hours per day", "number", required=True, default=2, min=0, max=24),
        ToolField("days", "Number of days", "number", default=30, min=0, max=3660),
        ToolField("rate", "Tariff per kWh", "number", default=0.15, min=0),
    ],
)
def electric_power(data: dict) -> dict:
    power = number(data, "power", required=True, min_value=0)
    hours = number(data, "hours", required=True, min_value=0, max_value=24)
    days = number(data, "days", default=30, min_value=0, max_value=3660)
    rate = number(data, "rate", default=0.15, min_value=0)
    kwh = power * hours * days / 1000
    cost = kwh * rate
    return result(
        f"{fmt(kwh, 4)} kWh over {fmt(days, 0)} day(s); cost {fmt(cost, 2)} at {fmt(rate, 4)} per kWh.",
        formula="E(kWh) = P(W)·h·days/1000; cost = E·rate",
        data={"kwh": kwh, "cost": cost, "power": power, "hours": hours, "days": days},
    )


@register(
    "phys-waves",
    domain=DOMAIN,
    level="core",
    category="waves",
    name="Wave Calculator",
    description="Solves v = fλ and reports period, angular frequency, and wave number from any two quantities.",
    fields=[
        ToolField("speed", "Wave speed v (m/s)", "number", default=343, min=0),
        ToolField("frequency", "Frequency f (Hz)", "number", default=440, min=0),
        ToolField("wavelength", "Wavelength λ (m)", "number", min=0),
    ],
)
def waves(data: dict) -> dict:
    speed = number(data, "speed", required=False) if data.get("speed") not in (None, "") else None
    frequency = number(data, "frequency", required=False) if data.get("frequency") not in (None, "") else None
    wavelength = number(data, "wavelength", required=False) if data.get("wavelength") not in (None, "") else None
    provided = sum(value is not None for value in (speed, frequency, wavelength))
    if provided < 2:
        raise ToolInputError("Provide at least two of speed, frequency, and wavelength.")
    if provided > 2:
        raise ToolInputError("Provide exactly two values so the third can be calculated.")
    if speed is None:
        require(frequency is not None and wavelength is not None and frequency > 0, "Frequency must be positive.")
        speed = frequency * wavelength
    elif frequency is None:
        require(wavelength is not None and wavelength > 0, "Wavelength must be positive.")
        frequency = speed / wavelength
    else:
        require(frequency > 0, "Frequency must be positive.")
        wavelength = speed / frequency
    period = 1 / frequency if frequency else float("inf")
    return result(
        f"v = {fmt(speed, 6)} m/s, f = {fmt(frequency, 6)} Hz, λ = {fmt(wavelength, 6)} m, T = {fmt(period, 6)} s.",
        formula="v = fλ; T = 1/f; ω = 2πf; k = 2π/λ",
        data={"speed": speed, "frequency": frequency, "wavelength": wavelength, "period": period, "omega": 2 * math.pi * frequency, "wavenumber": 2 * math.pi / wavelength if wavelength else None},
    )


@register(
    "phys-sound-level",
    domain=DOMAIN,
    level="core",
    category="waves",
    name="Sound Level",
    description="Converts sound intensity to decibels, decibels to intensity, and combines levels.",
    fields=[
        ToolField("mode", "Mode", "select", default="intensity_to_db", options=[
            {"value": "intensity_to_db", "label": "Intensity → dB"},
            {"value": "db_to_intensity", "label": "dB → intensity"},
            {"value": "combine", "label": "Combine independent sources"},
        ]),
        ToolField("intensity", "Intensity (W/m²)", "number", default=1e-5, min=0),
        ToolField("decibels", "Decibels (dB)", "number", default=70),
        ToolField("levels", "Levels to combine (dB)", "text", default="60, 60, 60"),
    ],
)
def sound_level(data: dict) -> dict:
    mode = choose(data.get("mode"), ["intensity_to_db", "db_to_intensity", "combine"], label="Mode", default="intensity_to_db")
    if mode == "intensity_to_db":
        intensity = number(data, "intensity", default=1e-5, min_value=0)
        require(intensity > 0, "Intensity must be positive.")
        level = 10 * math.log10(intensity / I0)
        return result(f"{fmt(intensity, 3)} W/m² = {fmt(level, 4)} dB.", formula="L = 10 log₁₀(I/I₀), I₀ = 10⁻¹² W/m²", data={"decibels": level, "intensity": intensity})
    if mode == "db_to_intensity":
        level = number(data, "decibels", default=70)
        intensity = I0 * 10 ** (level / 10)
        return result(f"{fmt(level, 4)} dB = {fmt(intensity, 4)} W/m².", formula="I = I₀·10^(L/10)", data={"intensity": intensity, "decibels": level})
    levels = numbers_input(data, "levels", min_items=1, max_items=100)
    total_intensity = sum(I0 * 10 ** (level / 10) for level in levels)
    combined = 10 * math.log10(total_intensity / I0)
    return result(f"Combined level = {fmt(combined, 4)} dB from {len(levels)} source(s).", formula="L_total = 10 log₁₀(Σ10^(Lᵢ/10))", data={"combined_db": combined, "intensity": total_intensity}, assumptions=["Sources are incoherent and their intensities add directly."])


@register(
    "phys-thermal-expansion",
    domain=DOMAIN,
    level="core",
    category="thermodynamics",
    name="Thermal Expansion",
    description="Computes linear, area, or volume expansion for a temperature change.",
    fields=[
        ToolField("mode", "Mode", "select", default="linear", options=[
            {"value": "linear", "label": "Linear"},
            {"value": "area", "label": "Area"},
            {"value": "volume", "label": "Volume"},
        ]),
        ToolField("length", "Initial length/dimension (m)", "number", required=True, default=1, min=0),
        ToolField("alpha", "Linear expansion coefficient α (1/K)", "number", required=True, default=1.2e-5, min=0),
        ToolField("delta_t", "Temperature change ΔT (K)", "number", required=True, default=50),
    ],
)
def thermal_expansion(data: dict) -> dict:
    mode = choose(data.get("mode"), ["linear", "area", "volume"], label="Mode", default="linear")
    length = number(data, "length", required=True, min_value=0)
    alpha = number(data, "alpha", required=True, min_value=0)
    delta_t = number(data, "delta_t", required=True)
    if mode == "linear":
        change = alpha * length * delta_t
        formula = "ΔL = αL₀ΔT; L = L₀(1 + αΔT)"
    elif mode == "area":
        change = 2 * alpha * length * delta_t
        formula = "ΔA ≈ 2αA₀ΔT"
    else:
        change = 3 * alpha * length * delta_t
        formula = "ΔV ≈ 3αV₀ΔT"
    return result(
        f"Expansion = {fmt(change, 8)} ({'m' if mode == 'linear' else 'm²' if mode == 'area' else 'm³'}); new value {fmt(length + change, 8)}.",
        formula=formula,
        data={"change": change, "new_value": length + change, "mode": mode},
        assumptions=["The expansion coefficient is constant over the temperature range; area/volume factors assume isotropy."],
    )


@register(
    "phys-heat-transfer",
    domain=DOMAIN,
    level="core",
    category="thermodynamics",
    name="Heat Transfer",
    description="Computes sensible heat, latent heat, or final temperature for a mixture.",
    fields=[
        ToolField("mode", "Mode", "select", default="sensible", options=[
            {"value": "sensible", "label": "Q = mcΔT"},
            {"value": "latent", "label": "Latent heat"},
            {"value": "mixture", "label": "Final mixture temperature"},
        ]),
        ToolField("mass", "Mass (kg)", "number", required=True, default=2, min=0),
        ToolField("specific_heat", "Specific heat c (J/kg·K)", "number", default=4186, min=0),
        ToolField("delta_t", "Temperature change ΔT (K)", "number", default=20),
        ToolField("latent_heat", "Latent heat L (J/kg)", "number", default=334000, min=0),
        ToolField("mass_b", "Second mass (kg)", "number", default=1, min=0),
        ToolField("temperature_a", "Temperature A (°C)", "number", default=80),
        ToolField("temperature_b", "Temperature B (°C)", "number", default=20),
    ],
)
def heat_transfer(data: dict) -> dict:
    mode = choose(data.get("mode"), ["sensible", "latent", "mixture"], label="Mode", default="sensible")
    if mode == "sensible":
        mass = number(data, "mass", required=True, min_value=0)
        specific_heat = number(data, "specific_heat", default=4186, min_value=0)
        delta_t = number(data, "delta_t", default=20)
        heat = mass * specific_heat * delta_t
        return result(f"Q = {fmt(heat, 6)} J ({fmt(heat / 1000, 4)} kJ).", formula="Q = mcΔT", data={"heat": heat})
    if mode == "latent":
        mass = number(data, "mass", required=True, min_value=0)
        latent = number(data, "latent_heat", default=334000, min_value=0)
        heat = mass * latent
        return result(f"Q = {fmt(heat, 6)} J ({fmt(heat / 1000, 4)} kJ).", formula="Q = mL", data={"heat": heat}, assumptions=["The phase change occurs at a constant temperature."])
    mass_a = number(data, "mass", required=True, min_value=0)
    mass_b = number(data, "mass_b", default=1, min_value=0)
    temperature_a = number(data, "temperature_a", default=80)
    temperature_b = number(data, "temperature_b", default=20)
    specific_heat = number(data, "specific_heat", default=4186, min_value=0)
    require(mass_a + mass_b > 0, "Total mass must be positive.")
    final = (mass_a * specific_heat * temperature_a + mass_b * specific_heat * temperature_b) / ((mass_a + mass_b) * specific_heat)
    return result(f"Final temperature = {fmt(final, 4)} °C.", formula="T_f = (m₁c₁T₁ + m₂c₂T₂)/(m₁c₁ + m₂c₂)", data={"final_temperature": final}, assumptions=["Both samples are the same substance with the same specific heat and no heat is lost."])


@register(
    "phys-gas-law",
    domain=DOMAIN,
    level="core",
    category="thermodynamics",
    name="Ideal Gas Law",
    description="Solves PV = nRT or the combined gas law P₁V₁/T₁ = P₂V₂/T₂.",
    fields=[
        ToolField("mode", "Mode", "select", default="ideal", options=[
            {"value": "ideal", "label": "PV = nRT"},
            {"value": "combined", "label": "Combined gas law"},
        ]),
        ToolField("pressure", "Pressure P (Pa)", "number", default=101325),
        ToolField("volume", "Volume V (m³)", "number", default=0.024),
        ToolField("moles", "Moles n (mol)", "number", default=1),
        ToolField("temperature", "Temperature T (K)", "number", default=298),
        ToolField("pressure2", "Final pressure P₂ (Pa)", "number", default=202650),
        ToolField("volume2", "Final volume V₂ (m³)", "number", default=0.012),
        ToolField("temperature2", "Final temperature T₂ (K)", "number", default=298),
    ],
)
def gas_law(data: dict) -> dict:
    mode = choose(data.get("mode"), ["ideal", "combined"], label="Mode", default="ideal")
    if mode == "ideal":
        pressure = number(data, "pressure", default=101325)
        volume = number(data, "volume", default=0.024)
        moles = number(data, "moles", default=1)
        temperature = number(data, "temperature", default=298)
        require(temperature > 0, "Temperature must be above absolute zero.")
        require(pressure > 0 and volume > 0 and moles > 0, "P, V, and n must be positive.")
        computed = moles * const.R * temperature / pressure
        return result(
            f"PV = nRT with P = {fmt(pressure, 4)} Pa, V = {fmt(computed, 8)} m³, n = {fmt(moles, 4)} mol, T = {fmt(temperature, 4)} K.",
            formula="PV = nRT, R = 8.314462618 J/(mol·K)",
            data={"volume": computed, "pressure": pressure, "moles": moles, "temperature": temperature},
        )
    p1 = number(data, "pressure", default=101325)
    v1 = number(data, "volume", default=0.024)
    t1 = number(data, "temperature", default=298)
    p2 = number(data, "pressure2", default=202650)
    v2 = number(data, "volume2", default=0.012)
    t2 = number(data, "temperature2", default=298)
    require(t1 > 0 and t2 > 0 and p2 > 0, "Temperatures and final pressure must be positive.")
    solved_t2 = p2 * v2 * t1 / (p1 * v1)
    return result(
        f"P₁V₁/T₁ = {fmt(p1 * v1 / t1, 6)}; using the supplied P₂ and V₂ gives T₂ = {fmt(solved_t2, 6)} K.",
        formula="P₁V₁/T₁ = P₂V₂/T₂",
        data={"t2": solved_t2, "supplied_t2": t2, "ratio": p1 * v1 / t1},
    )


@register(
    "phys-thermodynamics",
    domain=DOMAIN,
    level="core",
    category="thermodynamics",
    name="Thermodynamics",
    description="Applies the first law, computes Carnot efficiency, or analyzes a heat engine.",
    fields=[
        ToolField("mode", "Mode", "select", default="first_law", options=[
            {"value": "first_law", "label": "First law ΔU = Q − W"},
            {"value": "carnot", "label": "Carnot efficiency"},
            {"value": "engine", "label": "Heat engine efficiency"},
        ]),
        ToolField("heat", "Heat Q (J)", "number", default=1000),
        ToolField("work", "Work W (J)", "number", default=400),
        ToolField("hot", "Hot reservoir T_H (K)", "number", default=600, min=1e-9),
        ToolField("cold", "Cold reservoir T_C (K)", "number", default=300, min=0),
        ToolField("input_heat", "Input heat Q_H (J)", "number", default=1000, min=1e-9),
    ],
)
def thermodynamics(data: dict) -> dict:
    mode = choose(data.get("mode"), ["first_law", "carnot", "engine"], label="Mode", default="first_law")
    if mode == "first_law":
        heat = number(data, "heat", default=1000)
        work = number(data, "work", default=400)
        change = heat - work
        return result(f"ΔU = {fmt(change, 6)} J.", formula="ΔU = Q − W", data={"delta_u": change, "heat": heat, "work": work}, assumptions=["Q is positive into the system and W is positive work done by the system."])
    hot = number(data, "hot", default=600, min_value=1e-9)
    cold = number(data, "cold", default=300, min_value=0)
    require(cold < hot, "The cold reservoir must be colder than the hot reservoir.")
    efficiency = 1 - cold / hot
    if mode == "carnot":
        return result(f"Carnot efficiency = {fmt(efficiency * 100, 4)}%.", formula="η_Carnot = 1 − T_C/T_H", data={"efficiency": efficiency}, assumptions=["Temperatures must be absolute (kelvin)."])
    input_heat = number(data, "input_heat", default=1000, min_value=1e-9)
    work = efficiency * input_heat
    rejected = input_heat - work
    return result(f"Maximum work = {fmt(work, 4)} J; rejected heat = {fmt(rejected, 4)} J.", formula="W_max = η_Carnot·Q_H; Q_C = Q_H − W", data={"work": work, "rejected": rejected, "efficiency": efficiency})


@register(
    "phys-optics",
    domain=DOMAIN,
    level="core",
    category="optics",
    name="Optics Calculator",
    description="Applies Snell's law, finds the critical angle, or solves the thin-lens/mirror equation.",
    fields=[
        ToolField("mode", "Mode", "select", default="snell", options=[
            {"value": "snell", "label": "Snell's law"},
            {"value": "critical", "label": "Critical angle"},
            {"value": "lens", "label": "Thin lens / mirror"},
        ]),
        ToolField("n1", "Refractive index n₁", "number", default=1.0, min=1e-9),
        ToolField("n2", "Refractive index n₂", "number", default=1.5, min=1e-9),
        ToolField("angle", "Incident angle θ₁ (°)", "number", default=30),
        ToolField("focal", "Focal length f (m)", "number", default=0.1),
        ToolField("object_distance", "Object distance d_o (m)", "number", default=0.3, min=1e-9),
    ],
)
def optics(data: dict) -> dict:
    mode = choose(data.get("mode"), ["snell", "critical", "lens"], label="Mode", default="snell")
    if mode in {"snell", "critical"}:
        n1 = number(data, "n1", default=1.0, min_value=1e-9)
        n2 = number(data, "n2", default=1.5, min_value=1e-9)
        if mode == "critical":
            require(n1 > n2, "Total internal reflection requires n₁ > n₂.")
            critical = math.degrees(math.asin(n2 / n1))
            return result(f"Critical angle = {fmt(critical, 4)}°.", formula="θ_c = arcsin(n₂/n₁)", data={"critical_angle": critical})
        angle = number(data, "angle", default=30)
        radians = _radians(angle)
        sine = n1 * math.sin(radians) / n2
        if abs(sine) > 1:
            raise ToolInputError("Total internal reflection occurs: no refracted angle exists.")
        refracted = math.degrees(math.asin(sine))
        return result(f"θ₂ = {fmt(refracted, 4)}°.", formula="n₁ sinθ₁ = n₂ sinθ₂", data={"refracted_angle": refracted, "sine": sine})
    focal = number(data, "focal", default=0.1)
    object_distance = number(data, "object_distance", default=0.3, min_value=1e-9)
    if abs(focal - object_distance) < 1e-12:
        raise ToolInputError("The object is at the focal point; the image is at infinity.")
    image_distance = 1 / (1 / focal - 1 / object_distance)
    magnification = -image_distance / object_distance
    nature = "real" if image_distance > 0 else "virtual"
    orientation = "inverted" if magnification < 0 else "upright"
    return result(
        f"Image distance {fmt(image_distance, 6)} m; magnification {fmt(magnification, 6)}; {nature}, {orientation}.",
        formula="1/f = 1/d_o + 1/d_i; m = −d_i/d_o",
        data={"image_distance": image_distance, "magnification": magnification, "nature": nature, "orientation": orientation},
        assumptions=["Thin-lens approximation with a sign convention where a positive image distance is real."],
    )


@register(
    "phys-density-pressure",
    domain=DOMAIN,
    level="core",
    category="fluids",
    name="Density & Pressure",
    description="Computes density, pressure from force/area, or hydrostatic pressure at a depth.",
    fields=[
        ToolField("mode", "Mode", "select", default="density", options=[
            {"value": "density", "label": "Density"},
            {"value": "pressure", "label": "Pressure"},
            {"value": "hydrostatic", "label": "Hydrostatic pressure"},
        ]),
        ToolField("mass", "Mass (kg)", "number", default=2, min=0),
        ToolField("volume", "Volume (m³)", "number", default=0.001, min=1e-12),
        ToolField("force", "Force (N)", "number", default=100),
        ToolField("area", "Area (m²)", "number", default=0.5, min=1e-12),
        ToolField("density", "Fluid density (kg/m³)", "number", default=1000, min=0),
        ToolField("depth", "Depth (m)", "number", default=5),
        ToolField("gravity", "Gravity g (m/s²)", "number", default=G, min=1e-6),
    ],
)
def density_pressure(data: dict) -> dict:
    mode = choose(data.get("mode"), ["density", "pressure", "hydrostatic"], label="Mode", default="density")
    if mode == "density":
        mass = number(data, "mass", default=2, min_value=0)
        volume = number(data, "volume", default=0.001, min_value=1e-12)
        density = mass / volume
        return result(f"ρ = {fmt(density, 6)} kg/m³.", formula="ρ = m/V", data={"density": density})
    if mode == "pressure":
        force = number(data, "force", default=100)
        area = number(data, "area", default=0.5, min_value=1e-12)
        pressure = force / area
        return result(f"P = {fmt(pressure, 6)} Pa.", formula="P = F/A", data={"pressure": pressure})
    density = number(data, "density", default=1000, min_value=0)
    depth = number(data, "depth", default=5)
    gravity = number(data, "gravity", default=G, min_value=1e-6)
    pressure = density * gravity * depth
    return result(f"Hydrostatic pressure = {fmt(pressure, 6)} Pa ({fmt(pressure / 1000, 4)} kPa).", formula="P = ρgh", data={"pressure": pressure}, assumptions=["Gauge pressure at the surface is zero; add atmospheric pressure for absolute pressure."])


@register(
    "phys-buoyancy",
    domain=DOMAIN,
    level="core",
    category="fluids",
    name="Buoyancy",
    description="Computes buoyant force, apparent weight, and whether an object floats.",
    fields=[
        ToolField("fluid_density", "Fluid density (kg/m³)", "number", required=True, default=1000, min=0),
        ToolField("volume", "Object volume (m³)", "number", required=True, default=0.002, min=0),
        ToolField("mass", "Object mass (kg)", "number", required=True, default=1.5, min=0),
        ToolField("gravity", "Gravity g (m/s²)", "number", default=G, min=1e-6),
    ],
)
def buoyancy(data: dict) -> dict:
    fluid_density = number(data, "fluid_density", required=True, min_value=0)
    volume = number(data, "volume", required=True, min_value=0)
    mass = number(data, "mass", required=True, min_value=0)
    gravity = number(data, "gravity", default=G, min_value=1e-6)
    buoyant = fluid_density * volume * gravity
    weight = mass * gravity
    apparent = weight - buoyant
    floats = buoyant > weight
    return result(
        f"Buoyant force {fmt(buoyant, 4)} N; weight {fmt(weight, 4)} N; object {'floats' if floats else 'sinks'}.",
        formula="F_b = ρ_fluid·V_displaced·g; apparent weight = mg − F_b",
        data={"buoyant_force": buoyant, "weight": weight, "apparent_weight": apparent, "floats": floats},
        assumptions=["The object is fully submerged; floating objects displace their own weight."],
    )


@register(
    "phys-simple-machines",
    domain=DOMAIN,
    level="core",
    category="mechanics",
    name="Simple Machines",
    description="Computes mechanical advantage for a lever, inclined plane, or pulley system.",
    fields=[
        ToolField("machine", "Machine", "select", required=True, default="lever", options=[
            {"value": "lever", "label": "Lever"},
            {"value": "incline", "label": "Inclined plane"},
            {"value": "pulley", "label": "Pulley system"},
        ]),
        ToolField("effort_arm", "Effort arm / length (m)", "number", required=True, default=2, min=1e-9),
        ToolField("load_arm", "Load arm / height (m)", "number", default=0.5, min=1e-9),
        ToolField("load", "Load force (N)", "number", default=200, min=0),
        ToolField("pulleys", "Number of supporting ropes", "number", default=3, min=1, max=100),
    ],
)
def simple_machines(data: dict) -> dict:
    machine = choose(data.get("machine"), ["lever", "incline", "pulley"], label="Machine", default="lever")
    load = number(data, "load", default=200, min_value=0)
    if machine == "lever":
        effort_arm = number(data, "effort_arm", required=True, min_value=1e-9)
        load_arm = number(data, "load_arm", default=0.5, min_value=1e-9)
        advantage = effort_arm / load_arm
        effort = load / advantage
        formula = "MA = effort arm / load arm; F_effort = F_load/MA"
    elif machine == "incline":
        length = number(data, "effort_arm", required=True, min_value=1e-9)
        height = number(data, "load_arm", default=0.5, min_value=1e-9)
        require(length >= height, "The incline length must be at least its height.")
        advantage = length / height
        effort = load * height / length
        formula = "MA = length / height; F_effort = F_load·h/L"
    else:
        count = integer(data, "pulleys", default=3, min_value=1, max_value=100)
        advantage = float(count)
        effort = load / advantage
        formula = "MA = number of supporting rope segments"
    return result(
        f"Mechanical advantage {fmt(advantage, 4)}; required effort {fmt(effort, 4)} N.",
        formula=formula,
        data={"mechanical_advantage": advantage, "effort": effort, "load": load},
        assumptions=["Ideal machine with no friction; real machines require more effort."],
    )


@register(
    "phys-units",
    domain=DOMAIN,
    level="core",
    category="measurement",
    name="Physics Unit Converter",
    description="Converts common physics units for force, energy, power, pressure, charge, and magnetic flux.",
    fields=[
        ToolField("category", "Category", "select", required=True, default="force", options=[
            {"value": "force", "label": "Force"},
            {"value": "energy", "label": "Energy"},
            {"value": "power", "label": "Power"},
            {"value": "pressure", "label": "Pressure"},
            {"value": "charge", "label": "Charge"},
            {"value": "flux", "label": "Magnetic flux"},
        ]),
        ToolField("value", "Value", "number", required=True, default=1),
        ToolField("from_unit", "From unit", "text", required=True, default="kN"),
        ToolField("to_unit", "To unit", "text", required=True, default="N"),
    ],
)
def physics_units(data: dict) -> dict:
    category = choose(data.get("category"), ["force", "energy", "power", "pressure", "charge", "flux"], label="Category", default="force")
    value = number(data, "value", required=True)
    from_unit = text_input(data, "from_unit", required=True).lower()
    to_unit = text_input(data, "to_unit", required=True).lower()
    tables = {
        "force": {"n": 1, "kn": 1000, "mn": 1e6, "dyn": 1e-5, "lbf": 4.4482216153},
        "energy": {"j": 1, "kj": 1000, "mj": 1e6, "cal": 4.184, "kcal": 4184, "ev": 1.602176634e-19, "kwh": 3.6e6},
        "power": {"w": 1, "kw": 1000, "mw": 1e6, "hp": 745.69987158},
        "pressure": {"pa": 1, "kpa": 1000, "mpa": 1e6, "bar": 1e5, "atm": 101325, "psi": 6894.757293},
        "charge": {"c": 1, "mc": 1e-3, "uc": 1e-6, "nc": 1e-9},
        "flux": {"wb": 1, "mwb": 1e-3, "maxwell": 1e-8},
    }
    factors = tables[category]
    if from_unit not in factors or to_unit not in factors:
        raise ToolInputError(f"Supported {category} units: {', '.join(sorted(factors))}.")
    converted = value * factors[from_unit] / factors[to_unit]
    return result(
        f"{fmt(value, 6)} {from_unit} = {fmt(converted, 8)} {to_unit}.",
        formula=f"converted = value × ({fmt(factors[from_unit])} / {fmt(factors[to_unit])})",
        data={"value": converted, "from": from_unit, "to": to_unit},
    )


# ---------------------------------------------------------------------------
# Advanced
# ---------------------------------------------------------------------------


@register(
    "phys-projectile-drag",
    domain=DOMAIN,
    level="advanced",
    category="mechanics",
    name="Projectile with Air Drag",
    description="Numerically integrates projectile motion with quadratic air drag and reports the trajectory.",
    fields=[
        ToolField("speed", "Initial speed v₀ (m/s)", "number", required=True, default=20, min=0),
        ToolField("angle", "Launch angle (°)", "number", required=True, default=45, min=0, max=90),
        ToolField("mass", "Mass (kg)", "number", required=True, default=0.5, min=1e-6),
        ToolField("drag_coefficient", "Drag coefficient × area factor", "number", default=0.0005, min=0),
        ToolField("height", "Initial height (m)", "number", default=0, min=0),
        ToolField("dt", "Time step (s)", "number", default=0.001, min=1e-5, max=0.1),
    ],
    has_visualization=True,
)
def projectile_drag(data: dict) -> dict:
    speed = number(data, "speed", required=True, min_value=0)
    angle = number(data, "angle", required=True, min_value=0, max_value=90)
    mass = number(data, "mass", required=True, min_value=1e-6)
    drag = number(data, "drag_coefficient", default=0.0005, min_value=0)
    height = number(data, "height", default=0, min_value=0)
    dt = number(data, "dt", default=0.001, min_value=1e-5, max_value=0.1)
    radians = _radians(angle)
    x, y = 0.0, height
    vx, vy = speed * math.cos(radians), speed * math.sin(radians)
    points = [[x, y]]
    time = 0.0
    while y >= 0 and time < 120:
        speed_now = math.hypot(vx, vy)
        ax = -drag * speed_now * vx / mass
        ay = -G - drag * speed_now * vy / mass
        vx += ax * dt
        vy += ay * dt
        x += vx * dt
        y += vy * dt
        time += dt
        if len(points) < 4000:
            points.append([x, y])
    max_height = max((point[1] for point in points), default=height)
    return result(
        f"Range {fmt(x, 4)} m; max height {fmt(max_height, 4)} m; flight time {fmt(time, 4)} s (with quadratic drag).",
        formula="a_x = −(k/m)v·v_x; a_y = −g − (k/m)v·v_y (Euler integration)",
        data={"range": x, "max_height": max_height, "flight_time": time, "points": points[:: max(1, len(points) // 200)]},
        assumptions=["Quadratic drag with a constant drag parameter; Euler integration error shrinks with a smaller time step.", "No wind or altitude-dependent air density."],
        visualization={"type": "trajectory", "points": points[:: max(1, len(points) // 200)]},
    )


@register(
    "phys-spring-mass",
    domain=DOMAIN,
    level="advanced",
    category="oscillations",
    name="Spring-Mass System",
    description="Computes period, frequency, maximum velocity/acceleration, and energy for a horizontal spring.",
    fields=[
        ToolField("mass", "Mass (kg)", "number", required=True, default=0.5, min=1e-9),
        ToolField("spring_constant", "Spring constant k (N/m)", "number", required=True, default=20, min=1e-9),
        ToolField("amplitude", "Amplitude (m)", "number", required=True, default=0.1, min=0),
    ],
    has_visualization=True,
)
def spring_mass(data: dict) -> dict:
    mass = number(data, "mass", required=True, min_value=1e-9)
    spring = number(data, "spring_constant", required=True, min_value=1e-9)
    amplitude = number(data, "amplitude", required=True, min_value=0)
    omega = math.sqrt(spring / mass)
    period = 2 * math.pi / omega
    frequency = 1 / period
    max_velocity = omega * amplitude
    max_acceleration = omega ** 2 * amplitude
    energy = 0.5 * spring * amplitude ** 2
    return result(
        f"T = {fmt(period, 6)} s, f = {fmt(frequency, 6)} Hz, v_max = {fmt(max_velocity, 6)} m/s, E = {fmt(energy, 6)} J.",
        formula="ω = √(k/m); T = 2π/ω; v_max = ωA; a_max = ω²A; E = ½kA²",
        data={"omega": omega, "period": period, "frequency": frequency, "max_velocity": max_velocity, "max_acceleration": max_acceleration, "energy": energy},
        assumptions=["Ideal mass-spring system with no damping and a horizontal surface."],
        visualization={"type": "oscillation", "amplitude": amplitude, "omega": omega},
    )


@register(
    "phys-pendulum",
    domain=DOMAIN,
    level="advanced",
    category="oscillations",
    name="Pendulum",
    description="Computes the small-angle and exact large-amplitude period of a simple pendulum.",
    fields=[
        ToolField("length", "Length L (m)", "number", required=True, default=1, min=1e-6),
        ToolField("gravity", "Gravity g (m/s²)", "number", default=G, min=1e-6),
        ToolField("amplitude", "Initial angle (°)", "number", default=10, min=0, max=179),
    ],
)
def pendulum(data: dict) -> dict:
    length = number(data, "length", required=True, min_value=1e-6)
    gravity = number(data, "gravity", default=G, min_value=1e-6)
    amplitude = number(data, "amplitude", default=10, min_value=0, max_value=179)
    small = 2 * math.pi * math.sqrt(length / gravity)
    theta0 = _radians(amplitude)
    k = math.sin(theta0 / 2)
    exact = 4 * math.sqrt(length / gravity) * float(special.ellipk(k ** 2))
    correction = exact / small
    return result(
        f"Small-angle period {fmt(small, 6)} s; large-amplitude period {fmt(exact, 6)} s (factor {fmt(correction, 6)}).",
        formula="T_small = 2π√(L/g); T_exact = 4√(L/g)·K(sin²(θ₀/2))",
        data={"small_angle_period": small, "exact_period": exact, "correction": correction},
        assumptions=["Simple pendulum with a point mass and massless string; the exact period uses the complete elliptic integral."],
    )


@register(
    "phys-collision-2d",
    domain=DOMAIN,
    level="advanced",
    category="mechanics",
    name="2D Collision",
    description="Solves a two-dimensional collision along the line of centers with a chosen restitution.",
    fields=[
        ToolField("mass1", "Mass 1 (kg)", "number", required=True, default=2, min=1e-9),
        ToolField("v1x", "v₁x (m/s)", "number", required=True, default=3),
        ToolField("v1y", "v₁y (m/s)", "number", required=True, default=1),
        ToolField("mass2", "Mass 2 (kg)", "number", required=True, default=3, min=1e-9),
        ToolField("v2x", "v₂x (m/s)", "number", required=True, default=-1),
        ToolField("v2y", "v₂y (m/s)", "number", required=True, default=0),
        ToolField("normal_angle", "Line-of-centers angle (°)", "number", default=0),
        ToolField("restitution", "Coefficient of restitution e", "number", default=1, min=0, max=1),
    ],
)
def collision_2d(data: dict) -> dict:
    m1 = number(data, "mass1", required=True, min_value=1e-9)
    m2 = number(data, "mass2", required=True, min_value=1e-9)
    v1 = np.array([number(data, "v1x", required=True), number(data, "v1y", required=True)])
    v2 = np.array([number(data, "v2x", required=True), number(data, "v2y", required=True)])
    angle = _radians(number(data, "normal_angle", default=0))
    restitution = number(data, "restitution", default=1, min_value=0, max_value=1)
    normal = np.array([math.cos(angle), math.sin(angle)])
    tangent = np.array([-normal[1], normal[0]])
    v1n, v1t = float(np.dot(v1, normal)), float(np.dot(v1, tangent))
    v2n, v2t = float(np.dot(v2, normal)), float(np.dot(v2, tangent))
    relative = v1n - v2n
    v1n_new = (m1 * v1n + m2 * v2n - m2 * restitution * relative) / (m1 + m2)
    v2n_new = (m1 * v1n + m2 * v2n + m1 * restitution * relative) / (m1 + m2)
    final1 = v1n_new * normal + v1t * tangent
    final2 = v2n_new * normal + v2t * tangent
    initial_ke = 0.5 * m1 * float(np.dot(v1, v1)) + 0.5 * m2 * float(np.dot(v2, v2))
    final_ke = 0.5 * m1 * float(np.dot(final1, final1)) + 0.5 * m2 * float(np.dot(final2, final2))
    return result(
        f"Final velocities: v₁ = ({fmt(float(final1[0]), 4)}, {fmt(float(final1[1]), 4)}) m/s; v₂ = ({fmt(float(final2[0]), 4)}, {fmt(float(final2[1]), 4)}) m/s.",
        formula="Decompose along the line of centers; apply 1D restitution; tangential components are unchanged.",
        data={"v1": final1.tolist(), "v2": final2.tolist(), "energy_lost": initial_ke - final_ke, "restitution": restitution},
        assumptions=["Frictionless collision with a specified line of centers and restitution coefficient."],
    )


@register(
    "phys-rotational-motion",
    domain=DOMAIN,
    level="advanced",
    category="mechanics",
    name="Rotational Motion",
    description="Computes moment of inertia, torque, angular acceleration, and rotational kinematics.",
    fields=[
        ToolField("shape", "Shape", "select", required=True, default="disk", options=[
            {"value": "point", "label": "Point mass"},
            {"value": "rod", "label": "Rod about center"},
            {"value": "disk", "label": "Solid disk"},
            {"value": "hoop", "label": "Hoop"},
            {"value": "sphere", "label": "Solid sphere"},
            {"value": "shell", "label": "Spherical shell"},
        ]),
        ToolField("mass", "Mass (kg)", "number", required=True, default=2, min=0),
        ToolField("radius", "Radius / length (m)", "number", required=True, default=0.5, min=1e-9),
        ToolField("force", "Applied tangential force (N)", "number", default=10),
        ToolField("omega0", "Initial angular velocity (rad/s)", "number", default=0),
        ToolField("time", "Time (s)", "number", default=2, min=0),
    ],
)
def rotational_motion(data: dict) -> dict:
    shape = choose(data.get("shape"), ["point", "rod", "disk", "hoop", "sphere", "shell"], label="Shape", default="disk")
    mass = number(data, "mass", required=True, min_value=0)
    radius = number(data, "radius", required=True, min_value=1e-9)
    if shape == "point":
        inertia = mass * radius ** 2
        formula = "I = mr²"
    elif shape == "rod":
        inertia = mass * radius ** 2 / 12
        formula = "I = mL²/12 about the center"
    elif shape == "disk":
        inertia = mass * radius ** 2 / 2
        formula = "I = ½mr²"
    elif shape == "hoop":
        inertia = mass * radius ** 2
        formula = "I = mr²"
    elif shape == "sphere":
        inertia = 2 / 5 * mass * radius ** 2
        formula = "I = (2/5)mr²"
    else:
        inertia = 2 / 3 * mass * radius ** 2
        formula = "I = (2/3)mr²"
    force = number(data, "force", default=10)
    torque = force * radius
    alpha = torque / inertia if inertia > 0 else 0.0
    omega0 = number(data, "omega0", default=0)
    time = number(data, "time", default=2, min_value=0)
    omega = omega0 + alpha * time
    theta = omega0 * time + 0.5 * alpha * time ** 2
    return result(
        f"I = {fmt(inertia, 6)} kg·m², τ = {fmt(torque, 6)} N·m, α = {fmt(alpha, 6)} rad/s², ω(t) = {fmt(omega, 6)} rad/s, θ = {fmt(theta, 6)} rad.",
        formula=f"{formula}; τ = Fr; α = τ/I; ω = ω₀ + αt; θ = ω₀t + ½αt²",
        data={"inertia": inertia, "torque": torque, "alpha": alpha, "omega": omega, "theta": theta},
        assumptions=["Rigid body rotating about a fixed axis with constant torque."],
    )


@register(
    "phys-rc-circuit",
    domain=DOMAIN,
    level="advanced",
    category="electronics",
    name="RC Circuit",
    description="Computes the time constant and charge/current during RC charging or discharging.",
    fields=[
        ToolField("resistance", "Resistance R (Ω)", "number", required=True, default=1000, min=1e-9),
        ToolField("capacitance", "Capacitance C (F)", "number", required=True, default=1e-3, min=1e-15),
        ToolField("voltage", "Supply voltage V₀ (V)", "number", default=5),
        ToolField("time", "Time t (s)", "number", default=1, min=0),
        ToolField("mode", "Mode", "select", default="charging", options=[{"value": "charging", "label": "Charging"}, {"value": "discharging", "label": "Discharging"}]),
    ],
)
def rc_circuit(data: dict) -> dict:
    resistance = number(data, "resistance", required=True, min_value=1e-9)
    capacitance = number(data, "capacitance", required=True, min_value=1e-15)
    voltage = number(data, "voltage", default=5)
    time = number(data, "time", default=1, min_value=0)
    mode = choose(data.get("mode"), ["charging", "discharging"], label="Mode", default="charging")
    tau = resistance * capacitance
    if mode == "charging":
        charge = capacitance * voltage * (1 - math.exp(-time / tau))
        current = voltage / resistance * math.exp(-time / tau)
        formula = "q(t) = CV(1 − e^(−t/RC)); i(t) = (V/R)e^(−t/RC)"
    else:
        charge = capacitance * voltage * math.exp(-time / tau)
        current = -voltage / resistance * math.exp(-time / tau)
        formula = "q(t) = CVe^(−t/RC); i(t) = −(V/R)e^(−t/RC)"
    return result(
        f"τ = {fmt(tau, 6)} s; q({fmt(time, 4)} s) = {fmt(charge, 8)} C; i = {fmt(current, 8)} A.",
        formula=formula,
        data={"tau": tau, "charge": charge, "current": current, "mode": mode},
        assumptions=["Ideal resistor and capacitor with a constant ideal voltage source."],
    )


@register(
    "phys-rl-circuit",
    domain=DOMAIN,
    level="advanced",
    category="electronics",
    name="RL & LC Circuits",
    description="Computes the RL time constant/current or the natural frequency of an LC oscillator.",
    fields=[
        ToolField("mode", "Mode", "select", default="rl", options=[
            {"value": "rl", "label": "RL current growth"},
            {"value": "lc", "label": "LC oscillation"},
        ]),
        ToolField("resistance", "Resistance R (Ω)", "number", default=10, min=1e-9),
        ToolField("inductance", "Inductance L (H)", "number", required=True, default=0.1, min=1e-12),
        ToolField("capacitance", "Capacitance C (F)", "number", default=1e-6, min=1e-15),
        ToolField("voltage", "Voltage V₀ (V)", "number", default=5),
        ToolField("time", "Time t (s)", "number", default=0.01, min=0),
    ],
)
def rl_circuit(data: dict) -> dict:
    mode = choose(data.get("mode"), ["rl", "lc"], label="Mode", default="rl")
    inductance = number(data, "inductance", required=True, min_value=1e-12)
    if mode == "rl":
        resistance = number(data, "resistance", default=10, min_value=1e-9)
        voltage = number(data, "voltage", default=5)
        time = number(data, "time", default=0.01, min_value=0)
        tau = inductance / resistance
        current = voltage / resistance * (1 - math.exp(-time / tau))
        return result(
            f"τ = {fmt(tau, 6)} s; i({fmt(time, 4)} s) = {fmt(current, 8)} A.",
            formula="τ = L/R; i(t) = (V/R)(1 − e^(−t/τ))",
            data={"tau": tau, "current": current},
            assumptions=["Ideal inductor with no resistance and a constant voltage source."],
        )
    capacitance = number(data, "capacitance", default=1e-6, min_value=1e-15)
    frequency = 1 / (2 * math.pi * math.sqrt(inductance * capacitance))
    period = 1 / frequency
    impedance = math.sqrt(inductance / capacitance)
    return result(
        f"LC natural frequency {fmt(frequency, 6)} Hz; period {fmt(period, 8)} s; characteristic impedance {fmt(impedance, 6)} Ω.",
        formula="f = 1/(2π√(LC)); T = 1/f; Z₀ = √(L/C)",
        data={"frequency": frequency, "period": period, "impedance": impedance},
        assumptions=["Ideal lossless LC circuit."],
    )


@register(
    "phys-lens-system",
    domain=DOMAIN,
    level="advanced",
    category="optics",
    name="Two-Lens System",
    description="Traces an object through two thin lenses and reports the final image position and magnification.",
    fields=[
        ToolField("focal1", "Focal length 1 (m)", "number", required=True, default=0.1),
        ToolField("focal2", "Focal length 2 (m)", "number", required=True, default=0.15),
        ToolField("separation", "Lens separation (m)", "number", required=True, default=0.3, min=0),
        ToolField("object_distance", "Object distance from lens 1 (m)", "number", required=True, default=0.25, min=1e-9),
    ],
)
def lens_system(data: dict) -> dict:
    f1 = number(data, "focal1", required=True)
    f2 = number(data, "focal2", required=True)
    separation = number(data, "separation", required=True, min_value=0)
    object_distance = number(data, "object_distance", required=True, min_value=1e-9)
    if abs(f1 - object_distance) < 1e-12:
        raise ToolInputError("The object is at the first focal point; the intermediate image is at infinity.")
    first_image = 1 / (1 / f1 - 1 / object_distance)
    first_magnification = -first_image / object_distance
    second_object = separation - first_image
    if abs(second_object) < 1e-12:
        raise ToolInputError("The intermediate image falls exactly on the second lens.")
    second_image = 1 / (1 / f2 - 1 / second_object)
    second_magnification = -second_image / second_object
    total = first_magnification * second_magnification
    final_position = separation + second_image
    return result(
        f"Intermediate image at {fmt(first_image, 6)} m; final image at {fmt(final_position, 6)} m from lens 1; total magnification {fmt(total, 6)}.",
        formula="1/f = 1/d_o + 1/d_i; m = −d_i/d_o; d_o2 = separation − d_i1",
        table={"columns": ["Stage", "Image distance", "Magnification"], "rows": [["Lens 1", fmt(first_image, 6), fmt(first_magnification, 6)], ["Lens 2", fmt(second_image, 6), fmt(second_magnification, 6)]]},
        data={"first_image": first_image, "second_image": second_image, "final_position": final_position, "magnification": total},
        assumptions=["Paraxial thin lenses with a common optical axis."],
    )


@register(
    "phys-doppler",
    domain=DOMAIN,
    level="advanced",
    category="waves",
    name="Doppler Effect",
    description="Computes the observed frequency for a moving source and/or observer.",
    fields=[
        ToolField("source_frequency", "Source frequency (Hz)", "number", required=True, default=500, min=0),
        ToolField("source_speed", "Source speed (m/s)", "number", default=0, min=0),
        ToolField("observer_speed", "Observer speed (m/s)", "number", default=0, min=0),
        ToolField("sound_speed", "Wave speed (m/s)", "number", default=SOUND_SPEED, min=1e-6),
        ToolField("direction", "Direction", "select", default="toward", options=[
            {"value": "toward", "label": "Source and observer approaching"},
            {"value": "away", "label": "Source and observer receding"},
            {"value": "source_toward", "label": "Source approaching observer"},
            {"value": "observer_toward", "label": "Observer approaching source"},
        ]),
    ],
)
def doppler(data: dict) -> dict:
    frequency = number(data, "source_frequency", required=True, min_value=0)
    source_speed = number(data, "source_speed", default=0, min_value=0)
    observer_speed = number(data, "observer_speed", default=0, min_value=0)
    wave_speed = number(data, "sound_speed", default=SOUND_SPEED, min_value=1e-6)
    direction = choose(data.get("direction"), ["toward", "away", "source_toward", "observer_toward"], label="Direction", default="toward")
    require(source_speed < wave_speed, "The source speed must be below the wave speed for this formula.")
    if direction in {"toward", "source_toward"}:
        numerator = wave_speed + (observer_speed if direction == "toward" else 0)
        denominator = wave_speed - source_speed
    else:
        numerator = wave_speed - (observer_speed if direction == "away" else 0)
        denominator = wave_speed + source_speed
    observed = frequency * numerator / denominator
    return result(
        f"Observed frequency = {fmt(observed, 4)} Hz (shift {fmt(observed - frequency, 4)} Hz).",
        formula="f' = f·(v ± v_o)/(v ∓ v_s)",
        data={"observed": observed, "shift": observed - frequency, "direction": direction},
        assumptions=["Classical Doppler effect for sound with speeds measured relative to the medium."],
    )


@register(
    "phys-interference",
    domain=DOMAIN,
    level="advanced",
    category="optics",
    name="Interference & Diffraction",
    description="Computes double-slit fringe spacing, angles, and diffraction-grating maxima.",
    fields=[
        ToolField("mode", "Mode", "select", default="double_slit", options=[
            {"value": "double_slit", "label": "Double slit"},
            {"value": "grating", "label": "Diffraction grating"},
        ]),
        ToolField("wavelength", "Wavelength (nm)", "number", required=True, default=550, min=1e-6),
        ToolField("separation", "Slit separation / grating spacing (µm)", "number", required=True, default=10, min=1e-9),
        ToolField("screen_distance", "Screen distance (m)", "number", default=2, min=1e-6),
        ToolField("order", "Order m", "number", default=3, min=0, max=100),
    ],
)
def interference(data: dict) -> dict:
    mode = choose(data.get("mode"), ["double_slit", "grating"], label="Mode", default="double_slit")
    wavelength = number(data, "wavelength", required=True, min_value=1e-6) * 1e-9
    spacing = number(data, "separation", required=True, min_value=1e-9) * 1e-6
    distance = number(data, "screen_distance", default=2, min_value=1e-6)
    order = integer(data, "order", default=3, min_value=0, max_value=100)
    sine = order * wavelength / spacing
    require(abs(sine) <= 1, "This order is not visible for the given wavelength and slit spacing.")
    angle = math.degrees(math.asin(sine))
    if mode == "double_slit":
        fringe = wavelength * distance / spacing
        position = order * fringe
        return result(
            f"Fringe spacing {fmt(fringe * 1000, 4)} mm; order {order} at {fmt(angle, 4)}° and y = {fmt(position * 1000, 4)} mm.",
            formula="Δy = λL/d; d sinθ = mλ; y = mλL/d",
            data={"fringe_spacing": fringe, "angle": angle, "position": position},
            assumptions=["Small-angle approximation for the screen position; the angle itself is exact."],
        )
    return result(
        f"Grating maximum order {order} at {fmt(angle, 4)}°.",
        formula="d sinθ = mλ",
        data={"angle": angle, "order": order, "sine": sine},
        assumptions=["Normal incidence and a transmission grating."],
    )


# ---------------------------------------------------------------------------
# Expert
# ---------------------------------------------------------------------------


@register(
    "phys-particle-in-box",
    domain=DOMAIN,
    level="expert",
    category="quantum",
    name="Particle in a Box",
    description="Computes energy levels, wavefunctions, and probabilities for a 1D infinite square well.",
    fields=[
        ToolField("length", "Box length L (nm)", "number", required=True, default=1, min=1e-6),
        ToolField("quantum_number", "Quantum number n", "number", required=True, default=1, min=1, max=100),
        ToolField("mass", "Particle mass (electron masses)", "number", default=1, min=1e-9),
        ToolField("position", "Position x (nm) for wavefunction", "number", default=0.5),
    ],
)
def particle_in_box(data: dict) -> dict:
    length_nm = number(data, "length", required=True, min_value=1e-6)
    n = integer(data, "quantum_number", required=True, min_value=1, max_value=100)
    mass_ratio = number(data, "mass", default=1, min_value=1e-9)
    position_nm = number(data, "position", default=0.5)
    length = length_nm * 1e-9
    mass = mass_ratio * const.m_e
    energy_j = n ** 2 * const.h ** 2 / (8 * mass * length ** 2)
    energy_ev = energy_j / const.e
    x = position_nm * 1e-9
    if not 0 <= x <= length:
        raise ToolInputError("Position must lie inside the box.")
    psi = math.sqrt(2 / length) * math.sin(n * math.pi * x / length)
    probability_density = psi ** 2
    probability = probability_density * (length / 1000)
    return result(
        f"E_{n} = {fmt(energy_ev, 8)} eV ({fmt(energy_j, 6)} J); ψ({fmt(position_nm, 4)} nm) = {fmt(psi, 6)} m^(−1/2).",
        formula="E_n = n²h²/(8mL²); ψ_n(x) = √(2/L)·sin(nπx/L)",
        data={"energy_j": energy_j, "energy_ev": energy_ev, "wavefunction": psi, "probability_density": probability_density, "probability_per_pm": probability},
        assumptions=["Infinite square well with impenetrable walls; the probability is approximated for a 1 pm slice."],
    )


@register(
    "phys-radioactive-decay",
    domain=DOMAIN,
    level="expert",
    category="nuclear",
    name="Radioactive Decay",
    description="Computes remaining nuclei, activity, and elapsed half-lives for exponential decay.",
    fields=[
        ToolField("initial", "Initial nuclei N₀", "number", required=True, default=1e12, min=0),
        ToolField("half_life", "Half-life (s)", "number", required=True, default=3600, min=1e-9),
        ToolField("time", "Elapsed time (s)", "number", required=True, default=7200, min=0),
    ],
)
def radioactive_decay(data: dict) -> dict:
    initial = number(data, "initial", required=True, min_value=0)
    half_life = number(data, "half_life", required=True, min_value=1e-9)
    time = number(data, "time", required=True, min_value=0)
    decay_constant = math.log(2) / half_life
    remaining = initial * math.exp(-decay_constant * time)
    activity = decay_constant * remaining
    elapsed = time / half_life
    return result(
        f"Remaining nuclei {fmt(remaining, 6)} after {fmt(elapsed, 4)} half-life(s); activity {fmt(activity, 6)} decays/s.",
        formula="N(t) = N₀e^(−λt); λ = ln2/T½; A = λN",
        data={"remaining": remaining, "activity": activity, "decay_constant": decay_constant, "half_lives": elapsed},
        assumptions=["Single decay mode with a constant half-life; activity units are decays per second."],
    )


@register(
    "phys-nuclear-binding",
    domain=DOMAIN,
    level="expert",
    category="nuclear",
    name="Nuclear Binding Energy",
    description="Computes mass defect and binding energy per nucleon from an atomic mass.",
    fields=[
        ToolField("protons", "Protons Z", "number", required=True, default=6, min=0, max=200),
        ToolField("neutrons", "Neutrons N", "number", required=True, default=6, min=0, max=300),
        ToolField("atomic_mass", "Atomic mass (u)", "number", required=True, default=12.0, min=1e-6),
    ],
)
def nuclear_binding(data: dict) -> dict:
    protons = integer(data, "protons", required=True, min_value=0, max_value=200)
    neutrons = integer(data, "neutrons", required=True, min_value=0, max_value=300)
    atomic_mass = number(data, "atomic_mass", required=True, min_value=1e-6)
    mass_number = protons + neutrons
    require(mass_number > 0, "The nucleus must contain at least one nucleon.")
    mass_defect = protons * 1.00782503207 + neutrons * 1.00866491588 - atomic_mass
    binding_mev = mass_defect * 931.49410242
    per_nucleon = binding_mev / mass_number
    return result(
        f"Mass defect {fmt(mass_defect, 8)} u; binding energy {fmt(binding_mev, 6)} MeV; {fmt(per_nucleon, 6)} MeV/nucleon.",
        formula="Δm = Zm_H + Nm_n − M_atom; E_b = Δm·931.494 MeV/u",
        data={"mass_defect": mass_defect, "binding_energy_mev": binding_mev, "binding_per_nucleon": per_nucleon, "mass_number": mass_number},
        assumptions=["Atomic masses are used with hydrogen-atom masses so electron binding is approximately cancelled."],
    )


@register(
    "phys-relativity",
    domain=DOMAIN,
    level="expert",
    category="relativity",
    name="Special Relativity",
    description="Computes Lorentz factor, time dilation, length contraction, relativistic energy, and momentum.",
    fields=[
        ToolField("mode", "Mode", "select", default="time", options=[
            {"value": "time", "label": "Time dilation"},
            {"value": "length", "label": "Length contraction"},
            {"value": "energy", "label": "Relativistic energy"},
            {"value": "momentum", "label": "Relativistic momentum"},
        ]),
        ToolField("velocity", "Speed (m/s)", "number", required=True, default=1.5e8, min=0),
        ToolField("rest_value", "Proper time (s) / proper length (m) / mass (kg)", "number", required=True, default=1, min=0),
    ],
)
def relativity(data: dict) -> dict:
    mode = choose(data.get("mode"), ["time", "length", "energy", "momentum"], label="Mode", default="time")
    velocity = number(data, "velocity", required=True, min_value=0)
    rest_value = number(data, "rest_value", required=True, min_value=0)
    require(velocity < const.c, "Speed must be below the speed of light.")
    beta = velocity / const.c
    gamma = 1 / math.sqrt(1 - beta ** 2)
    if mode == "time":
        dilated = rest_value * gamma
        summary = f"Proper time {fmt(rest_value, 6)} s → dilated {fmt(dilated, 6)} s (γ = {fmt(gamma, 6)})."
        formula = "Δt = γΔτ"
        data = {"dilated_time": dilated, "gamma": gamma}
    elif mode == "length":
        contracted = rest_value / gamma
        summary = f"Proper length {fmt(rest_value, 6)} m → contracted {fmt(contracted, 6)} m (γ = {fmt(gamma, 6)})."
        formula = "L = L₀/γ"
        data = {"contracted_length": contracted, "gamma": gamma}
    elif mode == "energy":
        rest_energy = rest_value * const.c ** 2
        total = gamma * rest_energy
        kinetic = total - rest_energy
        summary = f"Rest energy {fmt(rest_energy, 6)} J; total {fmt(total, 6)} J; kinetic {fmt(kinetic, 6)} J (γ = {fmt(gamma, 6)})."
        formula = "E = γmc²; K = (γ−1)mc²"
        data = {"rest_energy": rest_energy, "total_energy": total, "kinetic_energy": kinetic, "gamma": gamma}
    else:
        momentum = gamma * rest_value * velocity
        summary = f"Relativistic momentum {fmt(momentum, 6)} kg·m/s (γ = {fmt(gamma, 6)})."
        formula = "p = γmv"
        data = {"momentum": momentum, "gamma": gamma}
    return result(
        summary,
        formula=formula,
        data={"beta": beta, **data},
        assumptions=["Special relativity with flat spacetime and a constant relative velocity."],
    )


@register(
    "phys-photoelectric",
    domain=DOMAIN,
    level="expert",
    category="quantum",
    name="Photoelectric Effect",
    description="Computes photon energy, maximum photoelectron kinetic energy, stopping voltage, and threshold wavelength.",
    fields=[
        ToolField("wavelength", "Wavelength (nm)", "number", required=True, default=400, min=1e-6),
        ToolField("work_function", "Work function (eV)", "number", required=True, default=2.2, min=0),
    ],
)
def photoelectric(data: dict) -> dict:
    wavelength_nm = number(data, "wavelength", required=True, min_value=1e-6)
    work_function = number(data, "work_function", required=True, min_value=0)
    wavelength = wavelength_nm * 1e-9
    photon_energy = const.h * const.c / wavelength
    photon_ev = photon_energy / const.e
    max_kinetic = photon_ev - work_function
    threshold_nm = const.h * const.c / (work_function * const.e) * 1e9 if work_function > 0 else float("inf")
    stopping = max(0.0, max_kinetic)
    return result(
        f"Photon energy {fmt(photon_ev, 6)} eV; max kinetic energy {fmt(max_kinetic, 6)} eV; stopping voltage {fmt(stopping, 6)} V.",
        formula="E = hc/λ; K_max = E − φ; V_stop = K_max/e; λ_threshold = hc/φ",
        data={"photon_energy_ev": photon_ev, "max_kinetic_ev": max_kinetic, "stopping_voltage": stopping, "threshold_wavelength_nm": threshold_nm},
        assumptions=["A single-photon process with no surface losses."],
        warnings=["No photoelectrons are emitted when the photon energy is below the work function."] if max_kinetic < 0 else [],
    )


@register(
    "phys-blackbody",
    domain=DOMAIN,
    level="expert",
    category="thermodynamics",
    name="Blackbody Radiation",
    description="Computes peak wavelength, total emitted power, and spectral radiance for a blackbody.",
    fields=[
        ToolField("temperature", "Temperature (K)", "number", required=True, default=5778, min=1e-6),
        ToolField("area", "Surface area (m²)", "number", required=True, default=1, min=0),
        ToolField("emissivity", "Emissivity ε", "number", default=1, min=0, max=1),
    ],
)
def blackbody(data: dict) -> dict:
    temperature = number(data, "temperature", required=True, min_value=1e-6)
    area = number(data, "area", required=True, min_value=0)
    emissivity = number(data, "emissivity", default=1, min_value=0, max_value=1)
    peak_nm = WIEN_B / temperature * 1e9
    power = emissivity * const.sigma * area * temperature ** 4
    radiance = const.sigma * temperature ** 4
    return result(
        f"Peak wavelength {fmt(peak_nm, 4)} nm; emitted power {fmt(power, 6)} W; radiance {fmt(radiance, 6)} W/m².",
        formula="λ_max = b/T; P = εσAT⁴",
        data={"peak_wavelength_nm": peak_nm, "power": power, "radiance": radiance},
        assumptions=["The object radiates as a greybody with a constant emissivity."],
    )


@register(
    "phys-orbital-mechanics",
    domain=DOMAIN,
    level="expert",
    category="gravitation",
    name="Orbital Mechanics",
    description="Computes orbital speed, period, specific energy, and escape speed for a circular orbit.",
    fields=[
        ToolField("central_mass", "Central mass (kg)", "number", required=True, default=5.972e24, min=1e-9),
        ToolField("radius", "Orbital radius (m)", "number", required=True, default=6.771e6, min=1e-9),
        ToolField("satellite_mass", "Satellite mass (kg)", "number", default=1000, min=1e-9),
    ],
)
def orbital_mechanics(data: dict) -> dict:
    central = number(data, "central_mass", required=True, min_value=1e-9)
    radius = number(data, "radius", required=True, min_value=1e-9)
    satellite = number(data, "satellite_mass", default=1000, min_value=1e-9)
    mu = const.G * central
    speed = math.sqrt(mu / radius)
    period = 2 * math.pi * math.sqrt(radius ** 3 / mu)
    specific_energy = -mu / (2 * radius)
    escape = math.sqrt(2 * mu / radius)
    return result(
        f"Orbital speed {fmt(speed, 4)} m/s; period {fmt(period, 4)} s ({fmt(period / 3600, 4)} h); escape speed {fmt(escape, 4)} m/s.",
        formula="v = √(μ/r); T = 2π√(r³/μ); ε = −μ/(2r); v_esc = √(2μ/r), μ = GM",
        data={"speed": speed, "period": period, "specific_energy": specific_energy, "escape_speed": escape, "mu": mu, "satellite_mass": satellite},
        assumptions=["Circular orbit around a spherically symmetric central body."],
    )


@register(
    "phys-thermo-cycle",
    domain=DOMAIN,
    level="expert",
    category="thermodynamics",
    name="Thermodynamic Cycles",
    description="Computes Carnot, Otto, or Diesel cycle efficiency from reservoir temperatures or compression ratios.",
    fields=[
        ToolField("cycle", "Cycle", "select", required=True, default="carnot", options=[
            {"value": "carnot", "label": "Carnot"},
            {"value": "otto", "label": "Otto"},
            {"value": "diesel", "label": "Diesel"},
        ]),
        ToolField("hot", "Hot temperature T_H (K)", "number", default=600, min=1e-9),
        ToolField("cold", "Cold temperature T_C (K)", "number", default=300, min=0),
        ToolField("compression", "Compression ratio r", "number", default=8, min=1.0001),
        ToolField("cutoff", "Diesel cutoff ratio r_c", "number", default=2, min=1.0001),
        ToolField("gamma", "Heat capacity ratio γ", "number", default=1.4, min=1.0001),
    ],
)
def thermo_cycle(data: dict) -> dict:
    cycle = choose(data.get("cycle"), ["carnot", "otto", "diesel"], label="Cycle", default="carnot")
    if cycle == "carnot":
        hot = number(data, "hot", default=600, min_value=1e-9)
        cold = number(data, "cold", default=300, min_value=0)
        require(cold < hot, "The cold reservoir must be colder than the hot reservoir.")
        efficiency = 1 - cold / hot
        formula = "η = 1 − T_C/T_H"
    elif cycle == "otto":
        ratio = number(data, "compression", default=8, min_value=1.0001)
        gamma = number(data, "gamma", default=1.4, min_value=1.0001)
        efficiency = 1 - 1 / ratio ** (gamma - 1)
        formula = "η_Otto = 1 − 1/r^(γ−1)"
    else:
        ratio = number(data, "compression", default=8, min_value=1.0001)
        cutoff = number(data, "cutoff", default=2, min_value=1.0001)
        gamma = number(data, "gamma", default=1.4, min_value=1.0001)
        numerator = cutoff ** gamma - 1
        denominator = gamma * (cutoff - 1) * ratio ** (gamma - 1)
        efficiency = 1 - numerator / denominator
        formula = "η_Diesel = 1 − (r_c^γ − 1)/(γ(r_c − 1)r^(γ−1))"
    efficiency = max(0.0, min(1.0, efficiency))
    return result(
        f"{cycle.title()} efficiency = {fmt(efficiency * 100, 4)}%.",
        formula=formula,
        data={"efficiency": efficiency, "cycle": cycle},
        assumptions=["Ideal-air standard cycles with constant specific heats and no friction or heat loss."],
    )


@register(
    "phys-quantum-harmonic",
    domain=DOMAIN,
    level="expert",
    category="quantum",
    name="Quantum Harmonic Oscillator",
    description="Computes energy levels, zero-point energy, and classical turning points for a 1D oscillator.",
    fields=[
        ToolField("mass", "Mass (electron masses)", "number", required=True, default=1, min=1e-9),
        ToolField("angular_frequency", "Angular frequency ω (rad/s)", "number", required=True, default=1e15, min=1e-9),
        ToolField("quantum_number", "Quantum number n", "number", required=True, default=0, min=0, max=100),
    ],
)
def quantum_harmonic(data: dict) -> dict:
    mass_ratio = number(data, "mass", required=True, min_value=1e-9)
    omega = number(data, "angular_frequency", required=True, min_value=1e-9)
    n = integer(data, "quantum_number", required=True, min_value=0, max_value=100)
    mass = mass_ratio * const.m_e
    energy_j = (n + 0.5) * const.hbar * omega
    energy_ev = energy_j / const.e
    zero_point = 0.5 * const.hbar * omega / const.e
    turning = math.sqrt(2 * energy_j / (mass * omega ** 2))
    return result(
        f"E_{n} = {fmt(energy_ev, 8)} eV; zero-point energy {fmt(zero_point, 8)} eV; classical turning point {fmt(turning, 8)} m.",
        formula="E_n = (n + ½)ℏω; x_turn = √(2E/(mω²))",
        data={"energy_j": energy_j, "energy_ev": energy_ev, "zero_point_ev": zero_point, "turning_point": turning},
        assumptions=["Ideal one-dimensional harmonic oscillator with no anharmonic corrections."],
    )


@register(
    "phys-problem-solver",
    domain=DOMAIN,
    level="expert",
    category="workflow",
    name="Physics Problem Solver",
    description="Walks through a kinematics, force, energy, electrical, or wave problem with formulas and units.",
    fields=[
        ToolField("problem", "Problem type", "select", required=True, default="kinematics", options=[
            {"value": "kinematics", "label": "Kinematics"},
            {"value": "force", "label": "Force / Newton's second law"},
            {"value": "energy", "label": "Work & energy"},
            {"value": "electric", "label": "Ohm's law"},
            {"value": "wave", "label": "Wave speed"},
        ]),
        ToolField("a", "Value a", "number", default=10),
        ToolField("b", "Value b", "number", default=2),
        ToolField("c", "Value c", "number", default=5),
    ],
)
def physics_problem_solver(data: dict) -> dict:
    problem = choose(data.get("problem"), ["kinematics", "force", "energy", "electric", "wave"], label="Problem type", default="kinematics")
    a = number(data, "a", default=10)
    b = number(data, "b", default=2)
    c = number(data, "c", default=5)
    if problem == "kinematics":
        acceleration = (c - a) / b if b != 0 else 0.0
        displacement = a * b + 0.5 * acceleration * b ** 2
        return result(
            f"Acceleration {fmt(acceleration, 4)} m/s²; displacement {fmt(displacement, 4)} m.",
            steps=[
                f"1. Identify u = {fmt(a)} m/s, t = {fmt(b)} s, v = {fmt(c)} m/s.",
                f"2. a = (v − u)/t = {fmt(acceleration, 4)} m/s².",
                f"3. s = ut + ½at² = {fmt(displacement, 4)} m.",
            ],
            formula="a = (v−u)/t; s = ut + ½at²",
            data={"acceleration": acceleration, "displacement": displacement},
        )
    if problem == "force":
        force = a * b
        return result(
            f"F = {fmt(force, 4)} N.",
            steps=[f"1. Mass m = {fmt(a)} kg.", f"2. Acceleration a = {fmt(b)} m/s².", f"3. F = ma = {fmt(force, 4)} N."],
            formula="F = ma",
            data={"force": force},
        )
    if problem == "energy":
        energy = 0.5 * a * b ** 2
        return result(
            f"Kinetic energy = {fmt(energy, 4)} J.",
            steps=[f"1. Mass m = {fmt(a)} kg.", f"2. Speed v = {fmt(b)} m/s.", f"3. KE = ½mv² = {fmt(energy, 4)} J."],
            formula="KE = ½mv²",
            data={"kinetic_energy": energy},
        )
    if problem == "electric":
        require(b != 0, "Current cannot be zero.")
        resistance = a / b
        power = a * b
        return result(
            f"R = {fmt(resistance, 4)} Ω; P = {fmt(power, 4)} W.",
            steps=[f"1. Voltage V = {fmt(a)} V.", f"2. Current I = {fmt(b)} A.", f"3. R = V/I = {fmt(resistance, 4)} Ω.", f"4. P = VI = {fmt(power, 4)} W."],
            formula="V = IR; P = VI",
            data={"resistance": resistance, "power": power},
        )
    require(b != 0, "Frequency cannot be zero.")
    wavelength = a / b
    return result(
        f"Wavelength = {fmt(wavelength, 4)} m; period = {fmt(1 / b, 6)} s.",
        steps=[f"1. Wave speed v = {fmt(a)} m/s.", f"2. Frequency f = {fmt(b)} Hz.", f"3. λ = v/f = {fmt(wavelength, 4)} m."],
        formula="v = fλ",
        data={"wavelength": wavelength, "period": 1 / b},
    )
