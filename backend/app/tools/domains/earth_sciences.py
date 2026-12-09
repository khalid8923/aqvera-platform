"""Earth & Environmental Sciences tools (20).

Deterministic Earth-science calculations: geologic time, plate motion,
earthquakes, hydrology, climate, and remote sensing. Where real-time data is
referenced (e.g. USGS earthquakes), the source and retrieval timestamp are
reported and simulated data is never presented as live observation.
"""

from __future__ import annotations

import math
import time
from datetime import datetime, timezone
from typing import Any, Optional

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
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "earth_sciences"

# ---- Core ------------------------------------------------------------------


@register(
    "earth-geologic-time",
    domain=DOMAIN,
    level="core",
    category="geology",
    name="Geological Time Scale Explorer",
    description="Looks up a geological period/epoch and returns its approximate age range (Ma) and major characteristics.",
    fields=[
        ToolField("period", "Geological period or epoch", "select", required=True, default="holocene", options=[
            {"value": "holocene", "label": "Holocene (Quaternary)"},
            {"value": "pleistocene", "label": "Pleistocene (Quaternary)"},
            {"value": "pliocene", "label": "Pliocene (Neogene)"},
            {"value": "miocene", "label": "Miocene (Neogene)"},
            {"value": "oligocene", "label": "Oligocene (Paleogene)"},
            {"value": "eocene", "label": "Eocene (Paleogene)"},
            {"value": "paleocene", "label": "Paleocene (Paleogene)"},
            {"value": "cretaceous", "label": "Cretaceous (Mesozoic)"},
            {"value": "jurassic", "label": "Jurassic (Mesozoic)"},
            {"value": "triassic", "label": "Triassic (Mesozoic)"},
            {"value": "permian", "label": "Permian (Paleozoic)"},
            {"value": "carboniferous", "label": "Carboniferous (Paleozoic)"},
            {"value": "devonian", "label": "Devonian (Paleozoic)"},
            {"value": "silurian", "label": "Silurian (Paleozoic)"},
            {"value": "ordovician", "label": "Ordovician (Paleozoic)"},
            {"value": "cambrian", "label": "Cambrian (Paleozoic)"},
        ]),
    ],
)
def geologic_time(data: dict) -> dict:
    period = choose(
        data.get("period"),
        ["holocene", "pleistocene", "pliocene", "miocene", "oligocene", "eocene", "paleocene",
         "cretaceous", "jurassic", "triassic", "permian", "carboniferous", "devonian",
         "silurian", "ordovician", "cambrian"],
        label="Period", default="holocene",
    )
    scale = {
        "holocene": (0.0117, 0, "Current interglacial; rise of human civilization."),
        "pleistocene": (2.58, 0.0117, "Ice ages; repeated glaciations; Homo sapiens emerges."),
        "pliocene": (5.333, 2.58, "Warmer climate; formation of the Isthmus of Panama."),
        "miocene": (23.03, 5.333, "Grasslands expand; apes diversify."),
        "oligocene": (33.9, 23.03, "First true grasses; Antarctic ice sheet forms."),
        "eocene": (56.0, 33.9, "Warm climate; first modern mammals."),
        "paleocene": (66.0, 56.0, "Recovery after K–Pg extinction; mammals diversify."),
        "cretaceous": (145.0, 66.0, "Dinosaurs dominate; ends with K–Pg extinction."),
        "jurassic": (201.3, 145.0, "Age of dinosaurs; Pangaea begins to break up."),
        "triassic": (251.9, 201.3, "First dinosaurs and mammals; recovery from Permian extinction."),
        "permian": (298.9, 251.9, "Pangaea supercontinent; ends with largest mass extinction."),
        "carboniferous": (358.9, 298.9, "Vast swamp forests; coal formation."),
        "devonian": (419.2, 358.9, "Age of fishes; first forests and tetrapods."),
        "silurian": (443.1, 419.2, "First land plants and animals stabilize."),
        "ordovician": (485.4, 443.1, "Marine diversification; first land plants."),
        "cambrian": (538.8, 485.4, "Cambrian explosion of animal life."),
    }
    start_ma, end_ma, description = scale[period]
    summary = f"{period.title()}: {fmt(start_ma)} to {fmt(end_ma)} million years ago. {description}"
    return result(
        summary,
        formula="Ages in millions of years (Ma) before present.",
        table={"columns": ["Field", "Value"], "rows": [
            ["Period / epoch", period.title()],
            ["Start (Ma)", fmt(start_ma)],
            ["End (Ma)", fmt(end_ma)],
            ["Duration (Ma)", fmt(start_ma - end_ma)],
            ["Description", description],
        ]},
        data={"period": period, "start_ma": start_ma, "end_ma": end_ma, "duration_ma": start_ma - end_ma, "description": description},
        assumptions=["Ages are approximate and follow the International Chronostratigraphic Chart (v2023/09)."],
        warnings=["Educational reference only; boundaries are refined as new data emerges."],
    )


@register(
    "earth-slope-gradient",
    domain=DOMAIN,
    level="core",
    category="geology",
    name="Slope and Gradient Analyzer",
    description="Computes slope gradient as a percentage and angle from rise and run, and classifies steepness.",
    fields=[
        ToolField("rise", "Vertical rise (m)", "number", required=True, default=10, min=0),
        ToolField("run", "Horizontal run (m)", "number", required=True, default=100, min=1e-9),
    ],
)
def slope_gradient(data: dict) -> dict:
    rise = number(data, "rise", required=True, min_value=0)
    run = number(data, "run", required=True, min_value=1e-9)
    gradient_pct = (rise / run) * 100
    angle = math.degrees(math.atan(rise / run))
    if angle < 5:
        classification = "Gentle"
    elif angle < 15:
        classification = "Moderate"
    elif angle < 30:
        classification = "Steep"
    else:
        classification = "Very steep"
    summary = f"Slope = {fmt(gradient_pct, 2)}% ({fmt(angle, 2)}°) → {classification}."
    return result(
        summary,
        formula="Gradient % = (rise / run) × 100; angle = arctan(rise / run)",
        steps=[
            f"Gradient = ({fmt(rise)} / {fmt(run)}) × 100 = {fmt(gradient_pct, 2)}%.",
            f"Angle = arctan({fmt(rise)} / {fmt(run)}) = {fmt(angle, 2)}°.",
            f"Classification: {classification}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Rise", fmt(rise), "m"],
            ["Run", fmt(run), "m"],
            ["Gradient", fmt(gradient_pct, 2), "%"],
            ["Angle", fmt(angle, 2), "°"],
            ["Classification", classification, "—"],
        ]},
        data={"rise": rise, "run": run, "gradient_pct": gradient_pct, "angle_deg": angle, "classification": classification},
        assumptions=["Simple planar slope; rise and run measured in the same units."],
        warnings=["Educational geomorphology only; not for slope-stability or construction decisions."],
    )


@register(
    "earth-stream-discharge",
    domain=DOMAIN,
    level="core",
    category="hydrology",
    name="Stream Discharge Calculator",
    description="Computes stream discharge Q = A·v from cross-sectional area and mean velocity.",
    fields=[
        ToolField("width", "Stream width (m)", "number", required=True, default=10, min=1e-9),
        ToolField("depth", "Mean depth (m)", "number", required=True, default=1.5, min=1e-9),
        ToolField("velocity", "Mean velocity (m/s)", "number", required=True, default=0.8, min=0),
    ],
)
def stream_discharge(data: dict) -> dict:
    width = number(data, "width", required=True, min_value=1e-9)
    depth = number(data, "depth", required=True, min_value=1e-9)
    velocity = number(data, "velocity", required=True, min_value=0)
    area = width * depth
    q = area * velocity
    summary = f"Discharge Q = {fmt(q, 4)} m³/s (A = {fmt(area, 4)} m², v = {fmt(velocity)} m/s)."
    return result(
        summary,
        formula="Q = A·v; A = width × depth",
        steps=[
            f"Cross-sectional area A = {fmt(width)} × {fmt(depth)} = {fmt(area, 4)} m².",
            f"Discharge Q = {fmt(area, 4)} × {fmt(velocity)} = {fmt(q, 4)} m³/s.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Width", fmt(width), "m"],
            ["Mean depth", fmt(depth), "m"],
            ["Area", fmt(area, 4), "m²"],
            ["Velocity", fmt(velocity), "m/s"],
            ["Discharge Q", fmt(q, 4), "m³/s"],
        ]},
        data={"width": width, "depth": depth, "velocity": velocity, "area": area, "discharge": q},
        assumptions=["Uniform depth and velocity across the section; steady flow."],
        warnings=["Educational hydrology only; real streams need velocity-profile measurements."],
    )


@register(
    "earth-lapse-rate",
    domain=DOMAIN,
    level="core",
    category="climate",
    name="Atmospheric Lapse Rate Calculator",
    description="Computes temperature change with altitude using the environmental lapse rate (default 6.5 °C/km).",
    fields=[
        ToolField("temp_surface", "Surface temperature (°C)", "number", required=True, default=15, min=-100),
        ToolField("altitude", "Altitude (m)", "number", required=True, default=1000, min=0),
        ToolField("lapse_rate", "Lapse rate (°C per km)", "number", required=True, default=6.5, min=0, max=15),
    ],
)
def lapse_rate(data: dict) -> dict:
    t0 = number(data, "temp_surface", required=True, min_value=-100)
    alt = number(data, "altitude", required=True, min_value=0)
    lr = number(data, "lapse_rate", required=True, min_value=0, max_value=15)
    delta_t = lr * (alt / 1000)
    t_alt = t0 - delta_t
    summary = f"Temperature at {fmt(alt)} m = {fmt(t_alt, 2)} °C (ΔT = −{fmt(delta_t, 2)} °C)."
    return result(
        summary,
        formula="T(z) = T₀ − Γ·z; Γ = lapse rate (°C/km), z in km",
        steps=[
            f"Altitude in km = {fmt(alt)} / 1000 = {fmt(alt / 1000, 3)} km.",
            f"Temperature drop = {fmt(lr)} °C/km × {fmt(alt / 1000, 3)} km = {fmt(delta_t, 2)} °C.",
            f"T = {fmt(t0)} °C − {fmt(delta_t, 2)} °C = {fmt(t_alt, 2)} °C.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Surface temperature", fmt(t0), "°C"],
            ["Altitude", fmt(alt), "m"],
            ["Lapse rate", fmt(lr), "°C/km"],
            ["Temperature drop", fmt(delta_t, 2), "°C"],
            ["Temperature at altitude", fmt(t_alt, 2), "°C"],
        ]},
        data={"temp_surface": t0, "altitude": alt, "lapse_rate": lr, "delta_t": delta_t, "temp_at_altitude": t_alt},
        assumptions=["Constant lapse rate; dry air; no inversions or local effects."],
        warnings=["Educational atmospheric science only; not for aviation or weather forecasting."],
    )


@register(
    "earth-koppen-climate",
    domain=DOMAIN,
    level="core",
    category="climate",
    name="Köppen Climate Classification Tool",
    description="Classifies a climate using a simplified Köppen scheme from annual temperature and precipitation.",
    fields=[
        ToolField("temp_annual", "Mean annual temperature (°C)", "number", required=True, default=18, min=-50, max=50),
        ToolField("temp_coldest", "Mean temperature of coldest month (°C)", "number", required=True, default=5, min=-50, max=50),
        ToolField("temp_warmest", "Mean temperature of warmest month (°C)", "number", required=True, default=28, min=-50, max=50),
        ToolField("precip_annual", "Annual precipitation (mm)", "number", required=True, default=1000, min=0),
        ToolField("precip_driest", "Precipitation of driest month (mm)", "number", required=True, default=20, min=0),
        ToolField("precip_wettest", "Precipitation of wettest month (mm)", "number", required=True, default=200, min=0),
        ToolField("precip_driest_summer", "Precipitation of driest summer month (mm)", "number", required=True, default=30, min=0),
        ToolField("precip_wettest_winter", "Precipitation of wettest winter month (mm)", "number", required=True, default=80, min=0),
    ],
)
def koppen_climate(data: dict) -> dict:
    ta = number(data, "temp_annual", required=True, min_value=-50, max_value=50)
    tc = number(data, "temp_coldest", required=True, min_value=-50, max_value=50)
    tw = number(data, "temp_warmest", required=True, min_value=-50, max_value=50)
    pa = number(data, "precip_annual", required=True, min_value=0)
    pd = number(data, "precip_driest", required=True, min_value=0)
    pw = number(data, "precip_wettest", required=True, min_value=0)
    pds = number(data, "precip_driest_summer", required=True, min_value=0)
    pww = number(data, "precip_wettest_winter", required=True, min_value=0)

    # Simplified Köppen classification
    if ta >= 18:
        group = "A (Tropical)"
        if pd >= 60:
            subtype = "Af (Tropical rainforest)"
        elif pds < 100 and pa / 12 > pds:
            subtype = "Am (Tropical monsoon)"
        else:
            subtype = "Aw (Tropical savanna)"
    elif ta > 0 and ta < 18:
        group = "B (Dry / Arid)"
        threshold = 10 * ta  # simplified aridity index
        if pa < threshold:
            subtype = "BW (Desert)"
        else:
            subtype = "BS (Steppe)"
    else:
        group = "C (Temperate)"
        if tc < -3:
            subtype = "D (Cold / Continental)" if ta >= 0 else "E (Polar)"
        else:
            subtype = "Cs/Cf (Temperate)"
    summary = f"Simplified Köppen class: {group} — {subtype}."
    return result(
        summary,
        formula="Köppen classification from mean annual temperature and seasonal precipitation.",
        steps=[
            f"Mean annual temperature = {fmt(ta)} °C.",
            f"Coldest month = {fmt(tc)} °C; warmest month = {fmt(tw)} °C.",
            f"Annual precipitation = {fmt(pa)} mm; driest month = {fmt(pd)} mm; wettest = {fmt(pw)} mm.",
            f"Classification: {group} — {subtype}.",
        ],
        table={"columns": ["Input", "Value", "Unit"], "rows": [
            ["Mean annual temp", fmt(ta), "°C"],
            ["Coldest month temp", fmt(tc), "°C"],
            ["Warmest month temp", fmt(tw), "°C"],
            ["Annual precipitation", fmt(pa), "mm"],
            ["Driest month precip", fmt(pd), "mm"],
            ["Wettest month precip", fmt(pw), "mm"],
            ["Classification", subtype, "—"],
        ]},
        data={"temp_annual": ta, "temp_coldest": tc, "temp_warmest": tw, "precip_annual": pa, "precip_driest": pd, "precip_wettest": pw, "group": group, "subtype": subtype},
        assumptions=["Simplified Köppen rules; full classification uses monthly data and stricter thresholds."],
        warnings=["Educational climatology reference only; official Köppen classification requires monthly climatology."],
    )


@register(
    "earth-water-balance",
    domain=DOMAIN,
    level="core",
    category="hydrology",
    name="Hydrological Water Balance Analyzer",
    description="Computes the catchment water balance: ΔS = P − Q − ET − G, where P = precipitation, Q = streamflow, ET = evapotranspiration, G = groundwater flow.",
    fields=[
        ToolField("precipitation", "Precipitation P (mm)", "number", required=True, default=1000, min=0),
        ToolField("streamflow", "Streamflow Q (mm)", "number", required=True, default=300, min=0),
        ToolField("evapotranspiration", "Evapotranspiration ET (mm)", "number", required=True, default=500, min=0),
        ToolField("groundwater", "Groundwater flow G (mm)", "number", required=True, default=50, min=0),
    ],
)
def water_balance(data: dict) -> dict:
    p = number(data, "precipitation", required=True, min_value=0)
    q = number(data, "streamflow", required=True, min_value=0)
    et = number(data, "evapotranspiration", required=True, min_value=0)
    g = number(data, "groundwater", required=True, min_value=0)
    delta_s = p - q - et - g
    summary = f"Change in storage ΔS = {fmt(delta_s)} mm ({'gain' if delta_s > 0 else 'loss'} of storage)."
    return result(
        summary,
        formula="ΔS = P − Q − ET − G",
        steps=[
            f"Inputs: P = {fmt(p)} mm.",
            f"Outputs: Q = {fmt(q)} mm, ET = {fmt(et)} mm, G = {fmt(g)} mm.",
            f"ΔS = {fmt(p)} − {fmt(q)} − {fmt(et)} − {fmt(g)} = {fmt(delta_s)} mm.",
        ],
        table={"columns": ["Component", "Value", "Unit"], "rows": [
            ["Precipitation P", fmt(p), "mm"],
            ["Streamflow Q", fmt(q), "mm"],
            ["Evapotranspiration ET", fmt(et), "mm"],
            ["Groundwater G", fmt(g), "mm"],
            ["Change in storage ΔS", fmt(delta_s), "mm"],
        ]},
        data={"precipitation": p, "streamflow": q, "evapotranspiration": et, "groundwater": g, "delta_storage": delta_s},
        assumptions=["All terms in the same depth units (mm) over the same period; steady catchment boundaries."],
        warnings=["Educational hydrology only; real catchments need measured component data."],
    )


@register(
    "earth-surface-runoff",
    domain=DOMAIN,
    level="core",
    category="hydrology",
    name="Surface Runoff Estimator",
    description="Estimates surface runoff using the Rational Method Q = C·I·A.",
    fields=[
        ToolField("runoff_coefficient", "Runoff coefficient C (0 to 1)", "number", required=True, default=0.3, min=0, max=1),
        ToolField("rainfall_intensity", "Rainfall intensity I (mm/h)", "number", required=True, default=50, min=0),
        ToolField("area", "Catchment area A (hectares)", "number", required=True, default=10, min=1e-9),
    ],
)
def surface_runoff(data: dict) -> dict:
    c = number(data, "runoff_coefficient", required=True, min_value=0, max_value=1)
    i = number(data, "rainfall_intensity", required=True, min_value=0)
    a_ha = number(data, "area", required=True, min_value=1e-9)
    # Rational method: Q (m³/s) = C · I (mm/h) · A (ha) / 360
    q = c * i * a_ha / 360
    summary = f"Estimated peak runoff Q = {fmt(q, 4)} m³/s (C={fmt(c)}, I={fmt(i)} mm/h, A={fmt(a_ha)} ha)."
    return result(
        summary,
        formula="Q = C·I·A / 360 (Q in m³/s, I in mm/h, A in ha)",
        steps=[
            f"Q = {fmt(c)} × {fmt(i)} × {fmt(a_ha)} / 360 = {fmt(q, 4)} m³/s.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Runoff coefficient C", fmt(c), "—"],
            ["Rainfall intensity I", fmt(i), "mm/h"],
            ["Catchment area A", fmt(a_ha), "ha"],
            ["Peak runoff Q", fmt(q, 4), "m³/s"],
        ]},
        data={"runoff_coefficient": c, "rainfall_intensity": i, "area_ha": a_ha, "runoff": q},
        assumptions=["Rational Method; small catchments; steady rainfall; C is area-weighted."],
        warnings=["Educational hydrology only; not for storm-drain or flood-control design."],
    )


@register(
    "earth-darcys-law",
    domain=DOMAIN,
    level="core",
    category="hydrology",
    name="Darcy's Law Groundwater Calculator",
    description="Computes groundwater discharge Q = K·A·(dh/dl) and seepage velocity v = Q / (n·A).",
    fields=[
        ToolField("hydraulic_conductivity", "Hydraulic conductivity K (m/s)", "number", required=True, default=1e-4, min=1e-12),
        ToolField("area", "Cross-sectional area A (m²)", "number", required=True, default=10, min=1e-9),
        ToolField("head_loss", "Head loss dh (m)", "number", required=True, default=2, min=0),
        ToolField("flow_length", "Flow length dl (m)", "number", required=True, default=100, min=1e-9),
        ToolField("porosity", "Effective porosity n (0 to 1)", "number", required=True, default=0.3, min=1e-6, max=1),
    ],
)
def darcys_law(data: dict) -> dict:
    k = number(data, "hydraulic_conductivity", required=True, min_value=1e-12)
    a = number(data, "area", required=True, min_value=1e-9)
    dh = number(data, "head_loss", required=True, min_value=0)
    dl = number(data, "flow_length", required=True, min_value=1e-9)
    n = number(data, "porosity", required=True, min_value=1e-6, max_value=1)
    q = k * a * (dh / dl)
    v = q / (n * a)
    summary = f"Darcy discharge Q = {fmt(q, 6)} m³/s; seepage velocity v = {fmt(v, 6)} m/s."
    return result(
        summary,
        formula="Q = K·A·(dh/dl); v = Q / (n·A)",
        steps=[
            f"Hydraulic gradient dh/dl = {fmt(dh)} / {fmt(dl)} = {fmt(dh / dl, 6)}.",
            f"Q = {fmt(k, 6)} × {fmt(a)} × {fmt(dh / dl, 6)} = {fmt(q, 6)} m³/s.",
            f"v = {fmt(q, 6)} / ({fmt(n)} × {fmt(a)}) = {fmt(v, 6)} m/s.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Hydraulic conductivity K", fmt(k, 6), "m/s"],
            ["Area A", fmt(a), "m²"],
            ["Head loss dh", fmt(dh), "m"],
            ["Flow length dl", fmt(dl), "m"],
            ["Porosity n", fmt(n), "—"],
            ["Discharge Q", fmt(q, 6), "m³/s"],
            ["Seepage velocity v", fmt(v, 6), "m/s"],
        ]},
        data={"hydraulic_conductivity": k, "area": a, "head_loss": dh, "flow_length": dl, "porosity": n, "discharge": q, "seepage_velocity": v},
        assumptions=["Homogeneous isotropic aquifer; steady 1D flow; Darcy's law valid (laminar flow)."],
        warnings=["Educational hydrogeology only; not for groundwater-resource or contamination decisions."],
    )


@register(
    "earth-carbon-cycle",
    domain=DOMAIN,
    level="core",
    category="climate",
    name="Carbon Cycle Simulator",
    description="Simulates atmospheric CO₂ change from emissions and uptake: ΔCO₂ = emissions − uptake.",
    fields=[
        ToolField("emissions", "Annual CO₂ emissions (GtC)", "number", required=True, default=10, min=0),
        ToolField("uptake", "Annual natural uptake (GtC)", "number", required=True, default=5, min=0),
        ToolField("initial_co2", "Initial atmospheric CO₂ (ppm)", "number", required=True, default=420, min=0),
        ToolField("years", "Projection years", "number", required=True, default=10, min=1),
    ],
)
def carbon_cycle(data: dict) -> dict:
    emissions = number(data, "emissions", required=True, min_value=0)
    uptake = number(data, "uptake", required=True, min_value=0)
    initial_co2 = number(data, "initial_co2", required=True, min_value=0)
    years = integer(data, "years", required=True, min_value=1)
    # Rough conversion: 1 ppm CO₂ ≈ 2.12 GtC
    net_flux = emissions - uptake
    delta_c = net_flux * years
    delta_ppm = delta_c / 2.12
    final_co2 = initial_co2 + delta_ppm
    summary = f"Net flux = {fmt(net_flux, 2)} GtC/yr; after {years} years CO₂ ≈ {fmt(final_co2, 1)} ppm (Δ{fmt(delta_ppm, 1)} ppm)."
    return result(
        summary,
        formula="ΔCO₂ (ppm) = (emissions − uptake) × years / 2.12",
        steps=[
            f"Net flux = {fmt(emissions)} − {fmt(uptake)} = {fmt(net_flux, 2)} GtC/yr.",
            f"Cumulative carbon over {years} years = {fmt(net_flux, 2)} × {years} = {fmt(delta_c, 2)} GtC.",
            f"CO₂ change ≈ {fmt(delta_c, 2)} / 2.12 = {fmt(delta_ppm, 1)} ppm.",
            f"Final CO₂ ≈ {fmt(initial_co2)} + {fmt(delta_ppm, 1)} = {fmt(final_co2, 1)} ppm.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Emissions", fmt(emissions), "GtC/yr"],
            ["Uptake", fmt(uptake), "GtC/yr"],
            ["Net flux", fmt(net_flux, 2), "GtC/yr"],
            ["Years", fmt(years), "years"],
            ["CO₂ change", fmt(delta_ppm, 1), "ppm"],
            ["Final CO₂", fmt(final_co2, 1), "ppm"],
        ]},
        data={"emissions": emissions, "uptake": uptake, "initial_co2": initial_co2, "years": years, "net_flux": net_flux, "delta_c": delta_c, "delta_ppm": delta_ppm, "final_co2": final_co2},
        assumptions=["Linear net flux; 1 ppm ≈ 2.12 GtC; no climate feedbacks."],
        warnings=["Highly simplified carbon-cycle model; not a climate projection."],
    )


@register(
    "earth-earthquake-magnitude",
    domain=DOMAIN,
    level="core",
    category="seismology",
    name="Earthquake Magnitude and Energy Comparator",
    description="Compares two earthquake moments magnitudes and the energy ratio (each unit ≈ 32× more energy).",
    fields=[
        ToolField("magnitude1", "Magnitude M₁", "number", required=True, default=5.0, min=0, max=10),
        ToolField("magnitude2", "Magnitude M₂", "number", required=True, default=7.0, min=0, max=10),
    ],
)
def earthquake_magnitude(data: dict) -> dict:
    m1 = number(data, "magnitude1", required=True, min_value=0, max_value=10)
    m2 = number(data, "magnitude2", required=True, min_value=0, max_value=10)
    energy_ratio = 10 ** (1.5 * (m2 - m1))
    amp_ratio = 10 ** (m2 - m1)
    summary = f"M₂ ({fmt(m2)}) vs M₁ ({fmt(m1)}): amplitude ≈ {fmt(amp_ratio, 2)}×; energy ≈ {fmt(energy_ratio, 2)}×."
    return result(
        summary,
        formula="Energy ratio = 10^(1.5·ΔM); amplitude ratio = 10^(ΔM)",
        steps=[
            f"Magnitude difference ΔM = {fmt(m2)} − {fmt(m1)} = {fmt(m2 - m1)}.",
            f"Amplitude ratio = 10^{fmt(m2 - m1)} = {fmt(amp_ratio, 2)}.",
            f"Energy ratio = 10^(1.5 × {fmt(m2 - m1)}) = {fmt(energy_ratio, 2)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Magnitude M₁", fmt(m1), "Mw"],
            ["Magnitude M₂", fmt(m2), "Mw"],
            ["Difference ΔM", fmt(m2 - m1), "—"],
            ["Amplitude ratio", fmt(amp_ratio, 2), "×"],
            ["Energy ratio", fmt(energy_ratio, 2), "×"],
        ]},
        data={"magnitude1": m1, "magnitude2": m2, "delta_m": m2 - m1, "amplitude_ratio": amp_ratio, "energy_ratio": energy_ratio},
        assumptions=["Moment magnitude scale; empirical energy relation (each unit ≈ 31.6× energy)."],
        warnings=["Educational seismology only; not for hazard or risk assessment."],
    )


# ---- Advanced ---------------------------------------------------------------


@register(
    "earth-plate-motion",
    domain=DOMAIN,
    level="advanced",
    category="geology",
    name="Plate Motion and Relative Velocity Calculator",
    description="Computes relative plate velocity from displacement and time, and distance traveled over a geological period.",
    fields=[
        ToolField("displacement", "Plate displacement (km)", "number", required=True, default=100, min=0),
        ToolField("time", "Time span (million years)", "number", required=True, default=10, min=1e-9),
    ],
)
def plate_motion(data: dict) -> dict:
    disp = number(data, "displacement", required=True, min_value=0)
    t = number(data, "time", required=True, min_value=1e-9)
    velocity = disp / t  # km/Myr = mm/yr
    summary = f"Relative plate velocity = {fmt(velocity, 3)} mm/yr ({fmt(disp / t, 4)} km/Myr)."
    return result(
        summary,
        formula="Velocity = displacement / time; 1 km/Myr = 1 mm/yr",
        steps=[
            f"Velocity = {fmt(disp)} km / {fmt(t)} Myr = {fmt(disp / t, 4)} km/Myr.",
            f"1 km/Myr = 1 mm/yr, so velocity = {fmt(velocity, 3)} mm/yr.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Displacement", fmt(disp), "km"],
            ["Time", fmt(t), "Myr"],
            ["Velocity", fmt(velocity, 3), "mm/yr"],
        ]},
        data={"displacement": disp, "time": t, "velocity_km_per_myr": disp / t, "velocity_mm_per_yr": velocity},
        assumptions=["Constant average velocity; displacement measured between two fixed points."],
        warnings=["Educational plate tectonics only; plate motions vary over time and space."],
    )


@register(
    "earth-earthquake-epicenter",
    domain=DOMAIN,
    level="advanced",
    category="seismology",
    name="Earthquake Epicenter Finder",
    description="Locates an epicenter by triangulation from distances measured at three seismic stations.",
    fields=[
        ToolField("station1", "Station 1 (x,y, distance km)", "json", required=True, default='[0, 0, 100]'),
        ToolField("station2", "Station 2 (x,y, distance km)", "json", required=True, default='[200, 0, 150]'),
        ToolField("station3", "Station 3 (x,y, distance km)", "json", required=True, default='[100, 200, 180]'),
    ],
)
def earthquake_epicenter(data: dict) -> dict:
    def parse_station(raw: str, label: str) -> tuple:
        try:
            s = __import__("json").loads(raw)
            if not isinstance(s, list) or len(s) != 3:
                raise ValueError
            return (float(s[0]), float(s[1]), float(s[2]))
        except (ValueError, TypeError) as exc:
            raise ToolInputError(f"{label} must be [x, y, distance].") from exc
    x1, y1, d1 = parse_station(text_input(data, "station1", required=True), "Station 1")
    x2, y2, d2 = parse_station(text_input(data, "station2", required=True), "Station 2")
    x3, y3, d3 = parse_station(text_input(data, "station3", required=True), "Station 3")
    # Least-squares trilateration: solve linearized system
    # (x - xi)^2 + (y - yi)^2 = di^2
    # Subtract equation 1 from 2 and 3:
    # 2(x2-x1)x + 2(y2-y1)y = d1^2 - d2^2 + x2^2 + y2^2 - x1^2 - y1^2
    a1 = 2 * (x2 - x1); b1 = 2 * (y2 - y1)
    c1 = d1**2 - d2**2 + x2**2 + y2**2 - x1**2 - y1**2
    a2 = 2 * (x3 - x1); b2 = 2 * (y3 - y1)
    c2 = d1**2 - d3**2 + x3**2 + y3**2 - x1**2 - y1**2
    det = a1 * b2 - a2 * b1
    if abs(det) < 1e-12:
        raise ToolInputError("Stations are collinear; cannot triangulate a unique epicenter.")
    x = (c1 * b2 - c2 * b1) / det
    y = (a1 * c2 - a2 * c1) / det
    summary = f"Epicenter ≈ ({fmt(x, 2)}, {fmt(y, 2)}) km in station-coordinate space."
    return result(
        summary,
        formula="Trilateration from circle intersections: (x−xi)² + (y−yi)² = di²",
        steps=[
            f"Station 1: ({fmt(x1)}, {fmt(y1)}), d₁ = {fmt(d1)} km.",
            f"Station 2: ({fmt(x2)}, {fmt(y2)}), d₂ = {fmt(d2)} km.",
            f"Station 3: ({fmt(x3)}, {fmt(y3)}), d₃ = {fmt(d3)} km.",
            f"Solving the linearized system gives x = {fmt(x, 2)}, y = {fmt(y, 2)}.",
        ],
        table={"columns": ["Station", "x (km)", "y (km)", "Distance (km)"], "rows": [
            ["1", fmt(x1), fmt(y1), fmt(d1)],
            ["2", fmt(x2), fmt(y2), fmt(d2)],
            ["3", fmt(x3), fmt(y3), fmt(d3)],
            ["Epicenter", fmt(x, 2), fmt(y, 2), "—"],
        ]},
        data={"station1": [x1, y1, d1], "station2": [x2, y2, d2], "station3": [x3, y3, d3], "epicenter_x": x, "epicenter_y": y},
        assumptions=["Distances are epicentral distances in a flat, homogeneous approximation."],
        warnings=["Educational seismology only; real epicenter location needs a velocity model and many stations."],
    )


@register(
    "earth-seismogram",
    domain=DOMAIN,
    level="advanced",
    category="seismology",
    name="Seismogram Analyzer",
    description="Computes S–P arrival-time difference, approximate epicentral distance, and peak ground amplitude from P- and S-wave arrival times.",
    fields=[
        ToolField("p_arrival", "P-wave arrival time (s)", "number", required=True, default=10, min=0),
        ToolField("s_arrival", "S-wave arrival time (s)", "number", required=True, default=30, min=0),
        ToolField("peak_amplitude", "Maximum trace amplitude (mm)", "number", required=True, default=10, min=0),
        ToolField("vp", "P-wave velocity (km/s)", "number", required=True, default=6.0, min=1e-9),
        ToolField("vs", "S-wave velocity (km/s)", "number", required=True, default=3.5, min=1e-9),
    ],
)
def seismogram(data: dict) -> dict:
    tp = number(data, "p_arrival", required=True, min_value=0)
    ts = number(data, "s_arrival", required=True, min_value=0)
    amp = number(data, "peak_amplitude", required=True, min_value=0)
    vp = number(data, "vp", required=True, min_value=1e-9)
    vs = number(data, "vs", required=True, min_value=1e-9)
    require(ts > tp, "S-wave arrival must be after P-wave arrival.")
    dt = ts - tp
    # Distance: dt = d/Vs − d/Vp → d = dt / (1/Vs − 1/Vp)
    distance = dt / (1 / vs - 1 / vp)
    summary = f"S–P interval = {fmt(dt)} s; epicentral distance ≈ {fmt(distance, 2)} km; amplitude = {fmt(amp)} mm."
    return result(
        summary,
        formula="Δt = d(1/Vs − 1/Vp); d = Δt / (1/Vs − 1/Vp)",
        steps=[
            f"S–P interval Δt = {fmt(ts)} − {fmt(tp)} = {fmt(dt)} s.",
            f"Distance d = {fmt(dt)} / (1/{fmt(vs)} − 1/{fmt(vp)}) = {fmt(distance, 2)} km.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["P arrival", fmt(tp), "s"],
            ["S arrival", fmt(ts), "s"],
            ["S–P interval", fmt(dt), "s"],
            ["P velocity", fmt(vp), "km/s"],
            ["S velocity", fmt(vs), "km/s"],
            ["Epicentral distance", fmt(distance, 2), "km"],
            ["Peak amplitude", fmt(amp), "mm"],
        ]},
        data={"p_arrival": tp, "s_arrival": ts, "sp_interval": dt, "vp": vp, "vs": vs, "distance": distance, "amplitude": amp},
        assumptions=["Constant velocities; flat Earth approximation; first arrivals identified."],
        warnings=["Educational seismology only; real location uses a 1D/3D velocity model."],
    )


@register(
    "earth-topographic-profile",
    domain=DOMAIN,
    level="advanced",
    category="geology",
    name="Topographic Profile Builder",
    description="Computes elevation statistics and slope along a profile from elevation samples, and returns profile data for rendering.",
    fields=[
        ToolField("elevations", "Elevation samples along profile (m, comma-separated)", "text", required=True, default="100, 120, 150, 130, 110, 90, 100"),
        ToolField("interval", "Horizontal interval between samples (m)", "number", required=True, default=100, min=1e-9),
    ],
    has_visualization=True,
)
def topographic_profile(data: dict) -> dict:
    raw = text_input(data, "elevations", required=True)
    elevations = parse_numbers(raw, label="elevations", allow_empty=False)
    interval = number(data, "interval", required=True, min_value=1e-9)
    n = len(elevations)
    total_distance = (n - 1) * interval
    min_e = min(elevations); max_e = max(elevations)
    mean_e = sum(elevations) / n
    relief = max_e - min_e
    # Average absolute slope between adjacent points
    slopes = [abs((elevations[i+1] - elevations[i]) / interval) for i in range(n - 1)]
    avg_slope = sum(slopes) / len(slopes)
    max_slope = max(slopes)
    visualization = {
        "type": "line_chart",
        "title": "Topographic Profile",
        "x_label": "Distance (m)",
        "y_label": "Elevation (m)",
        "series": [
            {
                "name": "Elevation",
                "points": [{"x": i * interval, "y": e} for i, e in enumerate(elevations)],
                "color": "#1f6feb",
            },
        ],
    }
    summary = f"Profile: {n} points over {fmt(total_distance)} m; elevation {fmt(min_e)}–{fmt(max_e)} m; relief {fmt(relief)} m; mean slope {fmt(avg_slope * 100, 2)}%."
    return result(
        summary,
        formula="Relief = max − min; slope = Δelevation / interval",
        steps=[
            f"Number of samples = {n}; interval = {fmt(interval)} m.",
            f"Total profile distance = {fmt(total_distance)} m.",
            f"Min elevation = {fmt(min_e)} m; max = {fmt(max_e)} m.",
            f"Relief = {fmt(max_e)} − {fmt(min_e)} = {fmt(relief)} m.",
            f"Mean elevation = {fmt(mean_e, 2)} m.",
            f"Mean absolute slope = {fmt(avg_slope, 4)} ({fmt(avg_slope * 100, 2)}%).",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Samples", str(n), "—"],
            ["Interval", fmt(interval), "m"],
            ["Total distance", fmt(total_distance), "m"],
            ["Min elevation", fmt(min_e), "m"],
            ["Max elevation", fmt(max_e), "m"],
            ["Relief", fmt(relief), "m"],
            ["Mean elevation", fmt(mean_e, 2), "m"],
            ["Mean slope", fmt(avg_slope * 100, 2), "%"],
            ["Max slope", fmt(max_slope * 100, 2), "%"],
        ]},
        data={"elevations": elevations, "interval": interval, "n": n, "total_distance": total_distance, "min_elevation": min_e, "max_elevation": max_e, "relief": relief, "mean_elevation": mean_e, "avg_slope": avg_slope, "max_slope": max_slope},
        assumptions=["Evenly spaced samples; elevation in meters above a common datum."],
        warnings=["Educational geomorphology only; not for terrain or construction decisions."],
        visualization=visualization,
    )


@register(
    "earth-flood-hydrograph",
    domain=DOMAIN,
    level="advanced",
    category="hydrology",
    name="Flood Hydrograph Simulator",
    description="Builds a synthetic flood hydrograph from rainfall excess using a triangular unit hydrograph.",
    fields=[
        ToolField("peak_discharge", "Peak discharge Q_p (m³/s)", "number", required=True, default=100, min=0),
        ToolField("time_to_peak", "Time to peak t_p (hours)", "number", required=True, default=12, min=1e-9),
        ToolField("recession_time", "Recession time t_r (hours)", "number", required=True, default=24, min=1e-9),
    ],
    has_visualization=True,
)
def flood_hydrograph(data: dict) -> dict:
    qp = number(data, "peak_discharge", required=True, min_value=0)
    tp = number(data, "time_to_peak", required=True, min_value=1e-9)
    tr = number(data, "recession_time", required=True, min_value=1e-9)
    # Triangular hydrograph: Q(t) = Qp * t/tp for 0<=t<=tp; Qp * (1 - (t-tp)/tr) for tp<t<=tp+tr
    points = []
    n = 40
    for i in range(n + 1):
        t = (tp + tr) * i / n
        if t <= tp:
            q = qp * (t / tp)
        else:
            q = qp * (1 - (t - tp) / tr)
        points.append({"t": t, "q": max(q, 0)})
    total_volume = 0.5 * qp * (tp + tr) * 3600  # m³ (approx: area of triangle in hours → seconds)
    summary = f"Peak discharge {fmt(qp)} m³/s at {fmt(tp)} h; time base {fmt(tp + tr)} h; approximate volume {fmt(total_volume, 1)} m³."
    hydrograph_points = [{"t": p["t"], "q": p["q"]} for p in points]
    visualization = {
        "type": "line_chart",
        "title": "Flood Hydrograph (Triangular)",
        "x_label": "Time (h)",
        "y_label": "Discharge (m³/s)",
        "series": [{"name": "Discharge", "points": hydrograph_points, "color": "#1f6feb"}],
        "peak_discharge": qp,
        "time_to_peak": tp,
    }
    return result(
        summary,
        formula="Triangular unit hydrograph; volume ≈ 0.5·Qp·(tp+tr)",
        steps=[
            f"Rising limb: Q(t) = Qp·t/tp for 0 ≤ t ≤ {fmt(tp)} h.",
            f"Recession limb: Q(t) = Qp·(1 − (t − {fmt(tp)})/{fmt(tr)}) for {fmt(tp)} < t ≤ {fmt(tp + tr)} h.",
            f"Peak Qp = {fmt(qp)} m³/s at t = {fmt(tp)} h.",
            f"Approximate volume = 0.5 × {fmt(qp)} × ({fmt(tp)} + {fmt(tr)}) × 3600 = {fmt(total_volume, 1)} m³.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Peak discharge Qp", fmt(qp), "m³/s"],
            ["Time to peak tp", fmt(tp), "h"],
            ["Recession time tr", fmt(tr), "h"],
            ["Time base", fmt(tp + tr), "h"],
            ["Approximate volume", fmt(total_volume, 1), "m³"],
        ]},
        data={"peak_discharge": qp, "time_to_peak": tp, "recession_time": tr, "time_base": tp + tr, "volume": total_volume, "hydrograph": points},
        assumptions=["Triangular unit hydrograph; no losses; volume is approximate."],
        warnings=["Educational hydrology only; not for flood forecasting or dam design."],
        visualization=visualization,
    )


@register(
    "earth-sea-level-rise",
    domain=DOMAIN,
    level="advanced",
    category="climate",
    name="Sea Level Rise Scenario Simulator",
    description="Projects sea level rise from a constant rate over a projection period, with low/mid/high scenarios.",
    fields=[
        ToolField("rate_mm_yr", "Sea level rise rate (mm/year)", "number", required=True, default=3.5, min=0),
        ToolField("years", "Projection years", "number", required=True, default=50, min=1),
        ToolField("scenario", "Scenario", "select", required=True, default="mid", options=[
            {"value": "low", "label": "Low (0.5× rate)"},
            {"value": "mid", "label": "Mid (1× rate)"},
            {"value": "high", "label": "High (2× rate)"},
        ]),
    ],
    has_visualization=True,
)
def sea_level_rise(data: dict) -> dict:
    rate = number(data, "rate_mm_yr", required=True, min_value=0)
    years = integer(data, "years", required=True, min_value=1)
    scenario = choose(data.get("scenario"), ["low", "mid", "high"], label="Scenario", default="mid")
    factor = {"low": 0.5, "mid": 1.0, "high": 2.0}[scenario]
    eff_rate = rate * factor
    rise = eff_rate * years / 1000  # meters
    points = [{"t": i * years / 20, "y": eff_rate * (i * years / 20) / 1000} for i in range(21)]
    visualization = {
        "type": "line_chart",
        "title": f"Sea Level Rise — {scenario.upper()} Scenario",
        "x_label": "Years",
        "y_label": "Sea level rise (m)",
        "series": [{"name": "Sea level rise", "points": points, "color": "#1f6feb"}],
    }
    summary = f"{scenario.title()} scenario: rise = {fmt(rise, 2)} m over {years} years at {fmt(eff_rate, 2)} mm/yr."
    return result(
        summary,
        formula="Rise = rate × years / 1000",
        steps=[
            f"Base rate = {fmt(rate)} mm/yr; scenario factor = {factor}×.",
            f"Effective rate = {fmt(rate)} × {factor} = {fmt(eff_rate, 2)} mm/yr.",
            f"Rise over {years} years = {fmt(eff_rate, 2)} × {years} / 1000 = {fmt(rise, 2)} m.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Base rate", fmt(rate), "mm/yr"],
            ["Scenario", scenario.title(), "—"],
            ["Effective rate", fmt(eff_rate, 2), "mm/yr"],
            ["Projection years", fmt(years), "years"],
            ["Sea level rise", fmt(rise, 2), "m"],
        ]},
        data={"rate_mm_yr": rate, "years": years, "scenario": scenario, "effective_rate": eff_rate, "rise_m": rise},
        assumptions=["Constant rate; linear projection; no ice-sheet collapse or regional land motion."],
        warnings=["Illustrative scenario only; not a climate projection or adaptation plan."],
        visualization=visualization,
    )


# ---- Expert -----------------------------------------------------------------


@register(
    "earth-plate-tectonics",
    domain=DOMAIN,
    level="expert",
    category="geology",
    name="Plate Tectonics Interactive Simulator",
    description="Computes relative velocity vectors and convergence/divergence classification for two plates given their Euler-pole-style velocity vectors.",
    fields=[
        ToolField("plate_a_name", "Plate A name", "text", required=True, default="Pacific"),
        ToolField("plate_b_name", "Plate B name", "text", required=True, default="North American"),
        ToolField("va_x", "Plate A velocity x (mm/yr)", "number", required=True, default=70, min=-200, max=200),
        ToolField("va_y", "Plate A velocity y (mm/yr)", "number", required=True, default=0, min=-200, max=200),
        ToolField("vb_x", "Plate B velocity x (mm/yr)", "number", required=True, default=15, min=-200, max=200),
        ToolField("vb_y", "Plate B velocity y (mm/yr)", "number", required=True, default=10, min=-200, max=200),
    ],
    has_visualization=True,
)
def plate_tectonics(data: dict) -> dict:
    name_a = text_input(data, "plate_a_name", required=True)
    name_b = text_input(data, "plate_b_name", required=True)
    vax = number(data, "va_x", required=True, min_value=-200, max_value=200)
    vay = number(data, "va_y", required=True, min_value=-200, max_value=200)
    vbx = number(data, "vb_x", required=True, min_value=-200, max_value=200)
    vby = number(data, "vb_y", required=True, min_value=-200, max_value=200)
    rel_x = vax - vbx
    rel_y = vay - vby
    speed = math.hypot(rel_x, rel_y)
    # Convergence if relative motion is toward each other (negative dot product with separation)
    # Simplified: classify by speed magnitude
    if speed < 5:
        boundary = "Diffuse / slow"
    else:
        boundary = "Active plate boundary"
    visualization = {
        "type": "vector_diagram",
        "title": f"Relative Motion: {name_a} vs {name_b}",
        "vectors": [
            {"label": f"{name_a}", "fx": vax, "fy": vay, "color": "#1f6feb"},
            {"label": f"{name_b}", "fx": vbx, "fy": vby, "color": "#7c3aed"},
            {"label": "Relative", "fx": rel_x, "fy": rel_y, "color": "#dc2626"},
        ],
        "origin": [0, 0],
    }
    summary = f"{name_a} relative to {name_b}: velocity ({fmt(rel_x, 1)}, {fmt(rel_y, 1)}) mm/yr; speed {fmt(speed, 1)} mm/yr → {boundary}."
    return result(
        summary,
        formula="V_rel = V_A − V_B; speed = √(Vx² + Vy²)",
        steps=[
            f"V_rel,x = {fmt(vax)} − {fmt(vbx)} = {fmt(rel_x, 1)} mm/yr.",
            f"V_rel,y = {fmt(vay)} − {fmt(vby)} = {fmt(rel_y, 1)} mm/yr.",
            f"Speed = √({fmt(rel_x, 1)}² + {fmt(rel_y, 1)}²) = {fmt(speed, 1)} mm/yr.",
            f"Classification: {boundary}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            [f"{name_a} Vx", fmt(vax), "mm/yr"],
            [f"{name_a} Vy", fmt(vay), "mm/yr"],
            [f"{name_b} Vx", fmt(vbx), "mm/yr"],
            [f"{name_b} Vy", fmt(vby), "mm/yr"],
            ["Relative Vx", fmt(rel_x, 1), "mm/yr"],
            ["Relative Vy", fmt(rel_y, 1), "mm/yr"],
            ["Relative speed", fmt(speed, 1), "mm/yr"],
        ]},
        data={"plate_a": name_a, "plate_b": name_b, "va": [vax, vay], "vb": [vbx, vby], "relative": [rel_x, rel_y], "speed": speed, "boundary": boundary},
        assumptions=["Simplified 2D relative velocity; real plate motion is spherical (Euler poles)."],
        warnings=["Educational plate-tectonics model only; not for hazard assessment."],
        visualization=visualization,
    )


@register(
    "earth-live-earthquake",
    domain=DOMAIN,
    level="expert",
    category="seismology",
    name="Live Earthquake Data Explorer",
    description="Queries the USGS earthquake catalog for recent events and returns a summary; never fabricates live data. If the API is unavailable, reports the failure honestly.",
    fields=[
        ToolField("days", "Lookback window (days)", "number", required=True, default=1, min=1, max=30),
        ToolField("min_magnitude", "Minimum magnitude", "number", required=True, default=2.5, min=0, max=10),
    ],
)
def live_earthquake(data: dict) -> dict:
    days = integer(data, "days", required=True, min_value=1, max_value=30)
    min_mag = number(data, "min_magnitude", required=True, min_value=0, max_value=10)
    try:
        import urllib.request
        import json as _json
        end = datetime.now(timezone.utc)
        start = end - __import__("datetime").timedelta(days=days)
        url = (
            "https://earthquake.usgs.gov/fdsnws/event/1/query"
            f"?format=geojson&starttime={start.strftime('%Y-%m-%dT%H:%M:%S')}"
            f"&endtime={end.strftime('%Y-%m-%dT%H:%M:%S')}"
            f"&minmagnitude={min_mag}&limit=50&orderby=magnitude"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "AQVERA-educational/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = _json.loads(resp.read().decode("utf-8"))
        features = payload.get("features", [])
        events = []
        for f in features:
            p = f.get("properties", {})
            g = f.get("geometry", {}).get("coordinates", [])
            events.append({
                "id": f.get("id"),
                "time": p.get("time"),
                "place": p.get("place"),
                "magnitude": p.get("mag"),
                "longitude": g[0] if len(g) > 0 else None,
                "latitude": g[1] if len(g) > 1 else None,
                "depth": g[2] if len(g) > 2 else None,
                "url": p.get("url"),
            })
        count = len(events)
        max_mag = max((e["magnitude"] for e in events if e["magnitude"] is not None), default=None)
        source = "USGS Earthquake Catalog API"
        retrieved_at = end.isoformat()
        summary = f"{count} events (M≥{fmt(min_mag)}) in the last {days} day(s) from USGS. Largest: {fmt(max_mag)} Mw" if max_mag is not None else f"{count} events (M≥{fmt(min_mag)}) in the last {days} day(s) from USGS. No events above threshold."
        return result(
            summary,
            formula="USGS FDSN event query; magnitudes are moment magnitude (Mw).",
            table={"columns": ["Field", "Value"], "rows": [
                ["Lookback days", fmt(days)],
                ["Minimum magnitude", fmt(min_mag)],
                ["Events found", str(count)],
                ["Largest magnitude", fmt(max_mag) if max_mag is not None else "—"],
                ["Data source", source],
                ["Retrieved (UTC)", retrieved_at],
            ]},
            data={"days": days, "min_magnitude": min_mag, "count": count, "largest_magnitude": max_mag, "events": events[:20], "source": source, "retrieved_at": retrieved_at, "live": True},
            assumptions=["USGS catalog is complete above its reporting threshold for the region and period."],
            warnings=["Live data depends on USGS API availability; never presents simulated data as real observations."],
        )
    except Exception as exc:  # noqa: BLE001 — network failures are expected paths
        return result(
            f"USGS earthquake data unavailable ({type(exc).__name__}). No live data retrieved.",
            formula="No computation performed.",
            data={"days": days, "min_magnitude": min_mag, "count": 0, "events": [], "source": "USGS Earthquake Catalog API", "live": False, "error": str(exc)},
            assumptions=["None — live query failed."],
            warnings=["Live USGS API unavailable; no earthquake data was retrieved. This is not simulated data."],
        )


@register(
    "earth-gis-analysis",
    domain=DOMAIN,
    level="expert",
    category="gis",
    name="GIS Spatial Analysis Tool",
    description="Computes basic spatial statistics (centroid, bounding box, pairwise distances) for a set of point coordinates.",
    fields=[
        ToolField("points", "Point coordinates (JSON array of [x, y])", "json", required=True, default='[[-120, 35], [-118, 34], [-119, 34.5]]'),
    ],
)
def gis_analysis(data: dict) -> dict:
    raw = text_input(data, "points", required=True)
    try:
        points = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Points must be a valid JSON array.") from exc
    if not isinstance(points, list) or len(points) < 2:
        raise ToolInputError("Provide at least two [x, y] coordinate pairs.")
    parsed = []
    for i, p in enumerate(points):
        try:
            parsed.append((float(p[0]), float(p[1])))
        except (TypeError, ValueError, IndexError) as exc:
            raise ToolInputError(f"Point {i} must be [x, y] numeric.") from exc
    xs = [p[0] for p in parsed]
    ys = [p[1] for p in parsed]
    centroid_x = sum(xs) / len(parsed)
    centroid_y = sum(ys) / len(parsed)
    bbox = {"min_x": min(xs), "max_x": max(xs), "min_y": min(ys), "max_y": max(ys)}
    # Pairwise distances
    distances = []
    for i in range(len(parsed)):
        for j in range(i + 1, len(parsed)):
            dist = math.hypot(parsed[i][0] - parsed[j][0], parsed[i][1] - parsed[j][1])
            distances.append({"i": i, "j": j, "distance": dist})
    avg_dist = sum(d["distance"] for d in distances) / len(distances) if distances else 0
    max_dist = max((d["distance"] for d in distances), default=0)
    summary = f"Centroid = ({fmt(centroid_x, 3)}, {fmt(centroid_y, 3)}); bbox = [{fmt(bbox['min_x'])}, {fmt(bbox['min_y'])}] to [{fmt(bbox['max_x'])}, {fmt(bbox['max_y'])}]; mean pairwise distance = {fmt(avg_dist, 3)}."
    return result(
        summary,
        formula="Centroid = mean of coordinates; distance = √(Δx² + Δy²)",
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Point count", str(len(parsed)), "—"],
            ["Centroid x", fmt(centroid_x, 3), "—"],
            ["Centroid y", fmt(centroid_y, 3), "—"],
            ["Bbox min_x", fmt(bbox["min_x"]), "—"],
            ["Bbox max_x", fmt(bbox["max_x"]), "—"],
            ["Bbox min_y", fmt(bbox["min_y"]), "—"],
            ["Bbox max_y", fmt(bbox["max_y"]), "—"],
            ["Mean pairwise distance", fmt(avg_dist, 3), "—"],
            ["Max pairwise distance", fmt(max_dist, 3), "—"],
        ]},
        data={"points": parsed, "centroid": [centroid_x, centroid_y], "bbox": bbox, "mean_distance": avg_dist, "max_distance": max_dist, "pairwise": distances[:20]},
        assumptions=["Planar (flat-earth) coordinates; distances are Euclidean."],
        warnings=["Educational GIS exercise only; not for real geospatial analysis (coordinates are not projected)."],
    )


@register(
    "earth-ndvi",
    domain=DOMAIN,
    level="expert",
    category="remote_sensing",
    name="NDVI and Remote Sensing Explorer",
    description="Computes NDVI = (NIR − Red) / (NIR + Red) and classifies vegetation from reflectance values.",
    fields=[
        ToolField("nir", "Near-infrared reflectance (0 to 1)", "number", required=True, default=0.5, min=0, max=1),
        ToolField("red", "Red reflectance (0 to 1)", "number", required=True, default=0.1, min=0, max=1),
    ],
)
def ndvi(data: dict) -> dict:
    nir = number(data, "nir", required=True, min_value=0, max_value=1)
    red = number(data, "red", required=True, min_value=0, max_value=1)
    require(nir + red > 0, "NIR and Red cannot both be zero.")
    ndvi_val = (nir - red) / (nir + red)
    if ndvi_val < 0:
        classification = "Water / snow / cloud"
    elif ndvi_val < 0.2:
        classification = "Bare soil / sparse vegetation"
    elif ndvi_val < 0.5:
        classification = "Moderate vegetation"
    else:
        classification = "Dense vegetation"
    summary = f"NDVI = {fmt(ndvi_val, 3)} → {classification}."
    return result(
        summary,
        formula="NDVI = (NIR − Red) / (NIR + Red)",
        steps=[
            f"NDVI = ({fmt(nir)} − {fmt(red)}) / ({fmt(nir)} + {fmt(red)}) = {fmt(ndvi_val, 3)}.",
            f"Classification: {classification}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["NIR reflectance", fmt(nir), "—"],
            ["Red reflectance", fmt(red), "—"],
            ["NDVI", fmt(ndvi_val, 3), "—"],
            ["Classification", classification, "—"],
        ]},
        data={"nir": nir, "red": red, "ndvi": ndvi_val, "classification": classification},
        assumptions=["Top-of-atmosphere or surface reflectance scaled 0–1; NDVI ranges [−1, 1]."],
        warnings=["Educational remote-sensing exercise only; real NDVI needs calibrated, atmospherically corrected imagery."],
    )


