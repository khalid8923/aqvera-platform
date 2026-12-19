"""Economics, Business & Finance tools (20).

Deterministic economics and finance calculations: supply/demand, elasticity,
break-even, interest, loan amortization, NPV/IRR, bonds, ratios, inventory,
and scenario analysis. All results are educational estimates and are not
financial advice.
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
    parse_numbers,
    pct,
    require,
    result,
    text_input,
)
from app.tools.registry import register
from app.tools.types import ToolField, ToolInputError

DOMAIN = "economics"

# ---- Core ------------------------------------------------------------------


@register(
    "econ-supply-demand",
    domain=DOMAIN,
    level="core",
    category="microeconomics",
    name="Supply and Demand Equilibrium Simulator",
    description="Computes the market equilibrium price and quantity from linear supply and demand curves.",
    fields=[
        ToolField("demand_intercept", "Demand curve intercept a (price at Q=0)", "number", required=True, default=100, min=0),
        ToolField("demand_slope", "Demand curve slope b (P = a − b·Q)", "number", required=True, default=2, min=1e-9),
        ToolField("supply_intercept", "Supply curve intercept c (price at Q=0)", "number", required=True, default=20, min=0),
        ToolField("supply_slope", "Supply curve slope d (P = c + d·Q)", "number", required=True, default=1, min=1e-9),
    ],
    has_visualization=True,
)
def supply_demand(data: dict) -> dict:
    a = number(data, "demand_intercept", required=True, min_value=0)
    b = number(data, "demand_slope", required=True, min_value=1e-9)
    c = number(data, "supply_intercept", required=True, min_value=0)
    d = number(data, "supply_slope", required=True, min_value=1e-9)
    # Equilibrium: a - bQ = c + dQ  →  Q = (a - c) / (b + d)
    if a <= c:
        raise ToolInputError("Demand intercept must exceed supply intercept for a positive equilibrium quantity.")
    q_star = (a - c) / (b + d)
    p_star = a - b * q_star
    consumer_surplus = 0.5 * (a - p_star) * q_star
    producer_surplus = 0.5 * (p_star - c) * q_star
    visualization = {
        "type": "line_chart",
        "title": "Supply and Demand Equilibrium",
        "x_label": "Quantity Q",
        "y_label": "Price P",
        "series": [
            {
                "name": "Demand P = a − bQ",
                "points": [
                    {"x": 0, "y": a},
                    {"x": q_star, "y": p_star},
                    {"x": q_star * 1.5, "y": max(0, a - b * q_star * 1.5)},
                ],
                "color": "#dc2626",
            },
            {
                "name": "Supply P = c + dQ",
                "points": [
                    {"x": 0, "y": c},
                    {"x": q_star, "y": p_star},
                    {"x": q_star * 1.5, "y": c + d * q_star * 1.5},
                ],
                "color": "#1f6feb",
            },
        ],
        "equilibrium": {"q": q_star, "p": p_star},
    }
    return result(
        f"Equilibrium: P* = {fmt(p_star, 3)}, Q* = {fmt(q_star, 3)}. Consumer surplus = {fmt(consumer_surplus, 3)}, producer surplus = {fmt(producer_surplus, 3)}.",
        formula="Q* = (a − c) / (b + d); P* = a − b·Q*",
        steps=[
            f"Set demand equal to supply: {fmt(a)} − {fmt(b)}Q = {fmt(c)} + {fmt(d)}Q.",
            f"Q* = ({fmt(a)} − {fmt(c)}) / ({fmt(b)} + {fmt(d)}) = {fmt(q_star, 3)}.",
            f"P* = {fmt(a)} − {fmt(b)} × {fmt(q_star, 3)} = {fmt(p_star, 3)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Equilibrium price P*", fmt(p_star, 3), "price"],
            ["Equilibrium quantity Q*", fmt(q_star, 3), "units"],
            ["Consumer surplus", fmt(consumer_surplus, 3), "—"],
            ["Producer surplus", fmt(producer_surplus, 3), "—"],
        ]},
        data={"demand_intercept": a, "demand_slope": b, "supply_intercept": c, "supply_slope": d, "eq_price": p_star, "eq_quantity": q_star, "consumer_surplus": consumer_surplus, "producer_surplus": producer_surplus},
        assumptions=["Linear supply and demand curves; no taxes, subsidies, or externalities; perfect competition."],
        warnings=["Educational microeconomics model only; not for market analysis or investment decisions."],
        visualization=visualization,
    )


@register(
    "econ-price-elasticity",
    domain=DOMAIN,
    level="core",
    category="microeconomics",
    name="Price Elasticity Calculator using the Midpoint Method",
    description="Computes price elasticity of demand using the midpoint (arc) method: E = (ΔQ / ((Q₁+Q₂)/2)) / (ΔP / ((P₁+P₂)/2)).",
    fields=[
        ToolField("p1", "Initial price P₁", "number", required=True, default=10, min=1e-9),
        ToolField("q1", "Initial quantity Q₁", "number", required=True, default=100, min=1e-9),
        ToolField("p2", "New price P₂", "number", required=True, default=12, min=1e-9),
        ToolField("q2", "New quantity Q₂", "number", required=True, default=80, min=1e-9),
    ],
)
def price_elasticity(data: dict) -> dict:
    p1 = number(data, "p1", required=True, min_value=1e-9)
    q1 = number(data, "q1", required=True, min_value=1e-9)
    p2 = number(data, "p2", required=True, min_value=1e-9)
    q2 = number(data, "q2", required=True, min_value=1e-9)
    midpoint_p = (p1 + p2) / 2
    midpoint_q = (q1 + q2) / 2
    pct_q = (q2 - q1) / midpoint_q
    pct_p = (p2 - p1) / midpoint_p
    elasticity = pct_q / pct_p
    abs_e = abs(elasticity)
    if abs_e > 1:
        classification = "Elastic"
    elif abs_e < 1:
        classification = "Inelastic"
    else:
        classification = "Unit elastic"
    summary = f"Price elasticity of demand E = {fmt(elasticity, 4)} → {classification} (|E| = {fmt(abs_e, 4)})."
    return result(
        summary,
        formula="E = (ΔQ / Q̄) / (ΔP / P̄); Q̄ = (Q₁+Q₂)/2; P̄ = (P₁+P₂)/2",
        steps=[
            f"Midpoint price P̄ = ({fmt(p1)} + {fmt(p2)}) / 2 = {fmt(midpoint_p, 3)}.",
            f"Midpoint quantity Q̄ = ({fmt(q1)} + {fmt(q2)}) / 2 = {fmt(midpoint_q, 3)}.",
            f"%ΔQ = ({fmt(q2)} − {fmt(q1)}) / {fmt(midpoint_q, 3)} = {fmt(pct_q * 100, 2)}%.",
            f"%ΔP = ({fmt(p2)} − {fmt(p1)}) / {fmt(midpoint_p, 3)} = {fmt(pct_p * 100, 2)}%.",
            f"E = {fmt(pct_q, 4)} / {fmt(pct_p, 4)} = {fmt(elasticity, 4)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Initial price P₁", fmt(p1), "price"],
            ["Initial quantity Q₁", fmt(q1), "units"],
            ["New price P₂", fmt(p2), "price"],
            ["New quantity Q₂", fmt(q2), "units"],
            ["Elasticity E", fmt(elasticity, 4), "—"],
            ["Classification", classification, "—"],
        ]},
        data={"p1": p1, "q1": q1, "p2": p2, "q2": q2, "elasticity": elasticity, "abs_elasticity": abs_e, "classification": classification},
        assumptions=["Midpoint (arc) elasticity; ceteris paribus (all other factors constant)."],
        warnings=["Educational economics calculation only; not for pricing or business decisions."],
    )


@register(
    "econ-revenue-cost-profit",
    domain=DOMAIN,
    level="core",
    category="business",
    name="Revenue, Cost and Profit Analyzer",
    description="Computes total revenue, total cost (fixed + variable), and profit for a given output level and price.",
    fields=[
        ToolField("price", "Selling price per unit P", "number", required=True, default=50, min=0),
        ToolField("quantity", "Output quantity Q", "number", required=True, default=1000, min=0),
        ToolField("fixed_cost", "Fixed cost FC", "number", required=True, default=10000, min=0),
        ToolField("variable_cost", "Variable cost per unit VC", "number", required=True, default=20, min=0),
    ],
    has_visualization=True,
)
def revenue_cost_profit(data: dict) -> dict:
    p = number(data, "price", required=True, min_value=0)
    q = number(data, "quantity", required=True, min_value=0)
    fc = number(data, "fixed_cost", required=True, min_value=0)
    vc = number(data, "variable_cost", required=True, min_value=0)
    tr = p * q
    tvc = vc * q
    tc = fc + tvc
    profit = tr - tc
    avg_cost = tc / q if q > 0 else 0
    visualization = {
        "type": "line_chart",
        "title": "Revenue, Cost, and Profit vs Quantity",
        "x_label": "Quantity Q",
        "y_label": "Currency",
        "series": [
            {
                "name": "Total Revenue TR = P·Q",
                "points": [{"x": 0, "y": 0}, {"x": q, "y": tr}, {"x": q * 1.5, "y": p * q * 1.5}],
                "color": "#059669",
            },
            {
                "name": "Total Cost TC = FC + VC·Q",
                "points": [{"x": 0, "y": fc}, {"x": q, "y": tc}, {"x": q * 1.5, "y": fc + vc * q * 1.5}],
                "color": "#dc2626",
            },
        ],
        "breakeven_q": fc / (p - vc) if p > vc else None,
    }
    return result(
        f"TR = {fmt(tr)}; TC = {fmt(tc)}; Profit = {fmt(profit)}. Average cost = {fmt(avg_cost)} per unit.",
        formula="TR = P·Q; TC = FC + VC·Q; Profit = TR − TC",
        steps=[
            f"Total revenue TR = {fmt(p)} × {fmt(q)} = {fmt(tr)}.",
            f"Total variable cost TVC = {fmt(vc)} × {fmt(q)} = {fmt(tvc)}.",
            f"Total cost TC = {fmt(fc)} + {fmt(tvc)} = {fmt(tc)}.",
            f"Profit = {fmt(tr)} − {fmt(tc)} = {fmt(profit)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Price P", fmt(p), "currency/unit"],
            ["Quantity Q", fmt(q), "units"],
            ["Total revenue TR", fmt(tr), "currency"],
            ["Total cost TC", fmt(tc), "currency"],
            ["Profit", fmt(profit), "currency"],
            ["Average cost", fmt(avg_cost), "currency/unit"],
        ]},
        data={"price": p, "quantity": q, "fixed_cost": fc, "variable_cost": vc, "total_revenue": tr, "total_cost": tc, "profit": profit, "avg_cost": avg_cost},
        assumptions=["Constant price and variable cost per unit; fixed cost is independent of output."],
        warnings=["Educational business calculation only; not financial advice."],
        visualization=visualization,
    )


@register(
    "econ-breakeven",
    domain=DOMAIN,
    level="core",
    category="business",
    name="Break-Even Analysis",
    description="Computes the break-even quantity where total revenue equals total cost, and the break-even revenue.",
    fields=[
        ToolField("price", "Selling price per unit P", "number", required=True, default=50, min=0),
        ToolField("fixed_cost", "Fixed cost FC", "number", required=True, default=10000, min=0),
        ToolField("variable_cost", "Variable cost per unit VC", "number", required=True, default=20, min=0),
    ],
    has_visualization=True,
)
def breakeven(data: dict) -> dict:
    p = number(data, "price", required=True, min_value=0)
    fc = number(data, "fixed_cost", required=True, min_value=0)
    vc = number(data, "variable_cost", required=True, min_value=0)
    require(p > vc, "Price must exceed variable cost per unit for a finite break-even point.")
    contribution = p - vc
    q_be = fc / contribution
    revenue_be = p * q_be
    visualization = {
        "type": "line_chart",
        "title": "Break-Even Analysis",
        "x_label": "Quantity Q",
        "y_label": "Currency",
        "series": [
            {
                "name": "Total Revenue TR = P·Q",
                "points": [{"x": 0, "y": 0}, {"x": q_be, "y": revenue_be}, {"x": q_be * 1.5, "y": p * q_be * 1.5}],
                "color": "#059669",
            },
            {
                "name": "Total Cost TC = FC + VC·Q",
                "points": [{"x": 0, "y": fc}, {"x": q_be, "y": revenue_be}, {"x": q_be * 1.5, "y": fc + vc * q_be * 1.5}],
                "color": "#dc2626",
            },
            {
                "name": "Break-even point",
                "points": [{"x": q_be, "y": 0}, {"x": q_be, "y": revenue_be}],
                "color": "#d97706",
                "dashed": True,
            },
        ],
    }
    return result(
        f"Break-even quantity = {fmt(q_be, 3)} units; break-even revenue = {fmt(revenue_be)}. Contribution margin per unit = {fmt(contribution)}.",
        formula="Q_BE = FC / (P − VC); Revenue_BE = P·Q_BE",
        steps=[
            f"Contribution margin per unit = {fmt(p)} − {fmt(vc)} = {fmt(contribution)}.",
            f"Q_BE = {fmt(fc)} / {fmt(contribution)} = {fmt(q_be, 3)} units.",
            f"Break-even revenue = {fmt(p)} × {fmt(q_be, 3)} = {fmt(revenue_be)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Price P", fmt(p), "currency/unit"],
            ["Variable cost VC", fmt(vc), "currency/unit"],
            ["Contribution margin", fmt(contribution), "currency/unit"],
            ["Fixed cost FC", fmt(fc), "currency"],
            ["Break-even quantity", fmt(q_be, 3), "units"],
            ["Break-even revenue", fmt(revenue_be), "currency"],
        ]},
        data={"price": p, "fixed_cost": fc, "variable_cost": vc, "contribution_margin": contribution, "breakeven_quantity": q_be, "breakeven_revenue": revenue_be},
        assumptions=["Linear cost and revenue; constant price and unit variable cost."],
        warnings=["Educational business calculation only; not financial advice."],
        visualization=visualization,
    )


@register(
    "econ-contribution-margin",
    domain=DOMAIN,
    level="core",
    category="business",
    name="Contribution Margin and Target Profit Calculator",
    description="Computes contribution margin, contribution margin ratio, and the quantity needed to reach a target profit.",
    fields=[
        ToolField("price", "Selling price per unit P", "number", required=True, default=50, min=0),
        ToolField("variable_cost", "Variable cost per unit VC", "number", required=True, default=20, min=0),
        ToolField("fixed_cost", "Fixed cost FC", "number", required=True, default=10000, min=0),
        ToolField("target_profit", "Target profit", "number", required=True, default=5000, min=0),
    ],
)
def contribution_margin(data: dict) -> dict:
    p = number(data, "price", required=True, min_value=0)
    vc = number(data, "variable_cost", required=True, min_value=0)
    fc = number(data, "fixed_cost", required=True, min_value=0)
    target = number(data, "target_profit", required=True, min_value=0)
    require(p > vc, "Price must exceed variable cost per unit.")
    cm = p - vc
    cm_ratio = cm / p
    q_be = fc / cm
    q_target = (fc + target) / cm
    summary = f"Contribution margin = {fmt(cm)} per unit ({pct(cm_ratio)} ratio). Target profit quantity = {fmt(q_target, 3)} units."
    return result(
        summary,
        formula="CM = P − VC; CM ratio = CM / P; Q_target = (FC + Target Profit) / CM",
        steps=[
            f"Contribution margin per unit = {fmt(p)} − {fmt(vc)} = {fmt(cm)}.",
            f"CM ratio = {fmt(cm)} / {fmt(p)} = {pct(cm_ratio)}.",
            f"Break-even quantity = {fmt(fc)} / {fmt(cm)} = {fmt(q_be, 3)} units.",
            f"Target profit quantity = ({fmt(fc)} + {fmt(target)}) / {fmt(cm)} = {fmt(q_target, 3)} units.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Price P", fmt(p), "currency/unit"],
            ["Variable cost VC", fmt(vc), "currency/unit"],
            ["Contribution margin", fmt(cm), "currency/unit"],
            ["CM ratio", pct(cm_ratio), "—"],
            ["Fixed cost FC", fmt(fc), "currency"],
            ["Target profit", fmt(target), "currency"],
            ["Target profit quantity", fmt(q_target, 3), "units"],
        ]},
        data={"price": p, "variable_cost": vc, "fixed_cost": fc, "target_profit": target, "contribution_margin": cm, "cm_ratio": cm_ratio, "breakeven_quantity": q_be, "target_quantity": q_target},
        assumptions=["Constant price, unit variable cost, and fixed cost."],
        warnings=["Educational business calculation only; not financial advice."],
    )


@register(
    "econ-simple-compound-interest",
    domain=DOMAIN,
    level="core",
    category="finance",
    name="Simple and Compound Interest Calculator",
    description="Computes simple interest I = P·r·t and compound interest A = P(1 + r/n)^(nt).",
    fields=[
        ToolField("principal", "Principal P", "number", required=True, default=1000, min=0),
        ToolField("rate", "Annual interest rate r (decimal, e.g. 0.05 for 5%)", "number", required=True, default=0.05, min=0, max=1),
        ToolField("time", "Time t (years)", "number", required=True, default=3, min=0),
        ToolField("compounding", "Compounding frequency n per year", "select", required=True, default="annually", options=[
            {"value": "annually", "label": "Annually (n=1)"},
            {"value": "semiannually", "label": "Semiannually (n=2)"},
            {"value": "quarterly", "label": "Quarterly (n=4)"},
            {"value": "monthly", "label": "Monthly (n=12)"},
            {"value": "daily", "label": "Daily (n=365)"},
        ]),
    ],
    has_visualization=True,
)
def simple_compound_interest(data: dict) -> dict:
    p = number(data, "principal", required=True, min_value=0)
    r = number(data, "rate", required=True, min_value=0, max_value=1)
    t = number(data, "time", required=True, min_value=0)
    freq_map = {"annually": 1, "semiannually": 2, "quarterly": 4, "monthly": 12, "daily": 365}
    n = freq_map[choose(data.get("compounding"), ["annually", "semiannually", "quarterly", "monthly", "daily"], label="Compounding", default="annually")]
    simple_i = p * r * t
    simple_a = p + simple_i
    compound_a = p * (1 + r / n) ** (n * t)
    compound_i = compound_a - p
    visualization = {
        "type": "line_chart",
        "title": "Simple vs Compound Interest Growth",
        "x_label": "Time (years)",
        "y_label": "Amount",
        "series": [
            {
                "name": "Simple interest",
                "points": [{"x": i * t / 20, "y": p + p * r * (i * t / 20)} for i in range(21)],
                "color": "#1f6feb",
            },
            {
                "name": "Compound interest",
                "points": [{"x": i * t / 20, "y": p * (1 + r / n) ** (n * (i * t / 20))} for i in range(21)],
                "color": "#059669",
            },
        ],
    }
    return result(
        f"Simple: I = {fmt(simple_i)}, A = {fmt(simple_a)}. Compound ({n}/yr): A = {fmt(compound_a)}, I = {fmt(compound_i)}.",
        formula="Simple: I = P·r·t; Compound: A = P(1 + r/n)^(nt)",
        steps=[
            f"Simple interest I = {fmt(p)} × {fmt(r)} × {fmt(t)} = {fmt(simple_i)}.",
            f"Simple amount A = {fmt(p)} + {fmt(simple_i)} = {fmt(simple_a)}.",
            f"Compound amount A = {fmt(p)} × (1 + {fmt(r)}/{fmt(n)})^({fmt(n)}×{fmt(t)}) = {fmt(compound_a)}.",
            f"Compound interest I = {fmt(compound_a)} − {fmt(p)} = {fmt(compound_i)}.",
        ],
        table={"columns": ["Method", "Interest", "Total Amount", "Unit"], "rows": [
            ["Simple interest", fmt(simple_i), fmt(simple_a), "currency"],
            [f"Compound interest ({n}/yr)", fmt(compound_i), fmt(compound_a), "currency"],
        ]},
        data={"principal": p, "rate": r, "time": t, "compounding_n": n, "simple_interest": simple_i, "simple_amount": simple_a, "compound_interest": compound_i, "compound_amount": compound_a},
        assumptions=["Constant annual rate; no additional deposits or withdrawals."],
        warnings=["Educational finance calculation only; not financial or investment advice."],
        visualization=visualization,
    )


@register(
    "econ-gdp",
    domain=DOMAIN,
    level="core",
    category="macroeconomics",
    name="GDP Calculator",
    description="Computes GDP using the expenditure approach: GDP = C + I + G + (X − M).",
    fields=[
        ToolField("consumption", "Consumption C", "number", required=True, default=5000, min=0),
        ToolField("investment", "Investment I", "number", required=True, default=1500, min=0),
        ToolField("government", "Government spending G", "number", required=True, default=1200, min=0),
        ToolField("exports", "Exports X", "number", required=True, default=800, min=0),
        ToolField("imports", "Imports M", "number", required=True, default=600, min=0),
    ],
)
def gdp(data: dict) -> dict:
    c = number(data, "consumption", required=True, min_value=0)
    i = number(data, "investment", required=True, min_value=0)
    g = number(data, "government", required=True, min_value=0)
    x = number(data, "exports", required=True, min_value=0)
    m = number(data, "imports", required=True, min_value=0)
    nx = x - m
    gdp_val = c + i + g + nx
    summary = f"GDP = {fmt(gdp_val)} (C={fmt(c)}, I={fmt(i)}, G={fmt(g)}, NX={fmt(nx)}). Net exports = {fmt(nx)}."
    return result(
        summary,
        formula="GDP = C + I + G + (X − M)",
        steps=[
            f"Net exports NX = {fmt(x)} − {fmt(m)} = {fmt(nx)}.",
            f"GDP = {fmt(c)} + {fmt(i)} + {fmt(g)} + {fmt(nx)} = {fmt(gdp_val)}.",
        ],
        table={"columns": ["Component", "Value", "Unit"], "rows": [
            ["Consumption C", fmt(c), "currency"],
            ["Investment I", fmt(i), "currency"],
            ["Government spending G", fmt(g), "currency"],
            ["Exports X", fmt(x), "currency"],
            ["Imports M", fmt(m), "currency"],
            ["Net exports NX", fmt(nx), "currency"],
            ["GDP", fmt(gdp_val), "currency"],
        ]},
        data={"consumption": c, "investment": i, "government": g, "exports": x, "imports": m, "net_exports": nx, "gdp": gdp_val},
        assumptions=["Expenditure approach; values at current prices (nominal GDP)."],
        warnings=["Educational macroeconomics calculation only; not for economic policy analysis."],
    )


@register(
    "econ-cpi-inflation",
    domain=DOMAIN,
    level="core",
    category="macroeconomics",
    name="CPI and Inflation Calculator",
    description="Computes the inflation rate from CPI values and adjusts a nominal value for inflation.",
    fields=[
        ToolField("cpi_base", "CPI in base period", "number", required=True, default=100, min=1e-9),
        ToolField("cpi_current", "CPI in current period", "number", required=True, default=110, min=1e-9),
        ToolField("nominal_value", "Nominal value in base-period currency", "number", required=True, default=1000, min=0),
    ],
)
def cpi_inflation(data: dict) -> dict:
    cpi_b = number(data, "cpi_base", required=True, min_value=1e-9)
    cpi_c = number(data, "cpi_current", required=True, min_value=1e-9)
    nominal = number(data, "nominal_value", required=True, min_value=0)
    inflation = (cpi_c - cpi_b) / cpi_b
    real_value = nominal * (cpi_b / cpi_c)
    summary = f"Inflation rate = {pct(inflation)}. Real value = {fmt(real_value)} (base-period purchasing power)."
    return result(
        summary,
        formula="Inflation = (CPI_curr − CPI_base) / CPI_base; Real = Nominal × CPI_base / CPI_curr",
        steps=[
            f"Inflation = ({fmt(cpi_c)} − {fmt(cpi_b)}) / {fmt(cpi_b)} = {fmt(inflation, 4)} = {pct(inflation)}.",
            f"Real value = {fmt(nominal)} × {fmt(cpi_b)} / {fmt(cpi_c)} = {fmt(real_value)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["CPI base", fmt(cpi_b), "index"],
            ["CPI current", fmt(cpi_c), "index"],
            ["Inflation rate", pct(inflation), "—"],
            ["Nominal value", fmt(nominal), "currency"],
            ["Real value", fmt(real_value), "currency"],
        ]},
        data={"cpi_base": cpi_b, "cpi_current": cpi_c, "nominal_value": nominal, "inflation_rate": inflation, "real_value": real_value},
        assumptions=["CPI measures the cost of a fixed basket of goods and services."],
        warnings=["Educational macroeconomics calculation only; not for wage or contract indexation."],
    )


@register(
    "econ-depreciation",
    domain=DOMAIN,
    level="core",
    category="accounting",
    name="Depreciation Calculator",
    description="Computes straight-line depreciation: (Cost − Salvage) / Useful life, with yearly schedule.",
    fields=[
        ToolField("cost", "Asset cost", "number", required=True, default=10000, min=0),
        ToolField("salvage", "Salvage value", "number", required=True, default=1000, min=0),
        ToolField("life", "Useful life (years)", "number", required=True, default=5, min=1),
    ],
)
def depreciation(data: dict) -> dict:
    cost = number(data, "cost", required=True, min_value=0)
    salvage = number(data, "salvage", required=True, min_value=0)
    life = integer(data, "life", required=True, min_value=1)
    require(cost > salvage, "Cost must exceed salvage value.")
    annual = (cost - salvage) / life
    book_values = []
    remaining = cost
    for year in range(1, int(life) + 1):
        remaining -= annual
        book_values.append({"year": year, "depreciation": annual, "book_value": max(remaining, salvage)})
    summary = f"Annual depreciation = {fmt(annual)} per year for {life} years; book value after life = {fmt(salvage)}."
    return result(
        summary,
        formula="Annual depreciation = (Cost − Salvage) / Useful life",
        steps=[
            f"Depreciable base = {fmt(cost)} − {fmt(salvage)} = {fmt(cost - salvage)}.",
            f"Annual depreciation = {fmt(cost - salvage)} / {life} = {fmt(annual)} per year.",
        ],
        table={"columns": ["Year", "Depreciation", "Book value", "Unit"], "rows": [
            [str(bv["year"]), fmt(bv["depreciation"]), fmt(bv["book_value"]), "currency"] for bv in book_values
        ]},
        data={"cost": cost, "salvage": salvage, "life": life, "annual_depreciation": annual, "schedule": book_values},
        assumptions=["Straight-line method; depreciation is equal each year."],
        warnings=["Educational accounting calculation only; not for tax or financial reporting."],
    )


@register(
    "econ-eoq",
    domain=DOMAIN,
    level="core",
    category="operations",
    name="Economic Order Quantity and Inventory Optimization",
    description="Computes the EOQ that minimizes total inventory cost: EOQ = √(2·D·S / H).",
    fields=[
        ToolField("demand", "Annual demand D (units/year)", "number", required=True, default=10000, min=1e-9),
        ToolField("order_cost", "Ordering cost S per order", "number", required=True, default=50, min=0),
        ToolField("holding_cost", "Holding cost H per unit per year", "number", required=True, default=2, min=1e-9),
    ],
)
def eoq(data: dict) -> dict:
    d = number(data, "demand", required=True, min_value=1e-9)
    s = number(data, "order_cost", required=True, min_value=0)
    h = number(data, "holding_cost", required=True, min_value=1e-9)
    eoq_val = math.sqrt(2 * d * s / h)
    orders_per_year = d / eoq_val
    avg_inventory = eoq_val / 2
    ordering_cost = orders_per_year * s
    holding_cost = avg_inventory * h
    total_cost = ordering_cost + holding_cost
    summary = f"EOQ = {fmt(eoq_val, 3)} units; {fmt(orders_per_year, 2)} orders/year; total inventory cost = {fmt(total_cost)}."
    return result(
        summary,
        formula="EOQ = √(2·D·S/H); TC = (D/Q)·S + (Q/2)·H",
        steps=[
            f"EOQ = √(2 × {fmt(d)} × {fmt(s)} / {fmt(h)}) = {fmt(eoq_val, 3)} units.",
            f"Orders per year = {fmt(d)} / {fmt(eoq_val, 3)} = {fmt(orders_per_year, 2)}.",
            f"Annual ordering cost = {fmt(orders_per_year, 2)} × {fmt(s)} = {fmt(ordering_cost)}.",
            f"Annual holding cost = ({fmt(eoq_val, 3)} / 2) × {fmt(h)} = {fmt(holding_cost)}.",
            f"Total cost = {fmt(ordering_cost)} + {fmt(holding_cost)} = {fmt(total_cost)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Annual demand D", fmt(d), "units/year"],
            ["Ordering cost S", fmt(s), "currency/order"],
            ["Holding cost H", fmt(h), "currency/unit/year"],
            ["EOQ", fmt(eoq_val, 3), "units"],
            ["Orders per year", fmt(orders_per_year, 2), "orders/year"],
            ["Total inventory cost", fmt(total_cost), "currency/year"],
        ]},
        data={"demand": d, "order_cost": s, "holding_cost": h, "eoq": eoq_val, "orders_per_year": orders_per_year, "total_cost": total_cost},
        assumptions=["Constant demand and costs; no stockouts; instantaneous replenishment."],
        warnings=["Educational operations management calculation only; not for supply chain decisions."],
    )


# ---- Advanced ---------------------------------------------------------------


@register(
    "econ-loan-amortization",
    domain=DOMAIN,
    level="advanced",
    category="finance",
    name="Loan Amortization Simulator",
    description="Computes the fixed monthly payment and amortization schedule for a fixed-rate loan.",
    fields=[
        ToolField("principal", "Loan principal P", "number", required=True, default=200000, min=1e-9),
        ToolField("annual_rate", "Annual interest rate (decimal)", "number", required=True, default=0.05, min=0, max=1),
        ToolField("years", "Loan term (years)", "number", required=True, default=30, min=1),
    ],
    has_visualization=True,
)
def loan_amortization(data: dict) -> dict:
    p = number(data, "principal", required=True, min_value=1e-9)
    r_annual = number(data, "annual_rate", required=True, min_value=0, max_value=1)
    years = number(data, "years", required=True, min_value=1)
    r = r_annual / 12
    n = years * 12
    if r == 0:
        pmt = p / n
    else:
        pmt = p * r / (1 - (1 + r) ** -n)
    total_paid = pmt * n
    total_interest = total_paid - p
    schedule = []
    balance = p
    for month in range(1, min(int(n), 60) + 1):  # first 60 months for display
        interest = balance * r
        principal_paid = pmt - interest
        balance -= principal_paid
        schedule.append({"month": month, "payment": pmt, "principal": principal_paid, "interest": interest, "balance": max(balance, 0)})
    visualization = {
        "type": "line_chart",
        "title": "Loan Amortization: Balance Over Time",
        "x_label": "Month",
        "y_label": "Remaining Balance",
        "series": [
            {
                "name": "Remaining balance",
                "points": [{"x": s["month"], "y": s["balance"]} for s in schedule],
                "color": "#dc2626",
            },
        ],
    }
    return result(
        f"Monthly payment = {fmt(pmt, 2)}. Total paid = {fmt(total_paid, 2)}; total interest = {fmt(total_interest, 2)} over {years} years.",
        formula="M = P·r·(1+r)^n / ((1+r)^n − 1); r = annual_rate/12; n = years·12",
        steps=[
            f"Monthly rate r = {fmt(r_annual)} / 12 = {fmt(r, 6)}.",
            f"Number of payments n = {fmt(years)} × 12 = {int(n)}.",
            f"Monthly payment M = {fmt(p)} × {fmt(r, 6)} / (1 − (1 + {fmt(r, 6)})^−{int(n)}) = {fmt(pmt, 2)}.",
            f"Total interest = {fmt(total_paid, 2)} − {fmt(p)} = {fmt(total_interest, 2)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Principal", fmt(p), "currency"],
            ["Annual rate", pct(r_annual), "—"],
            ["Term", fmt(years), "years"],
            ["Monthly payment", fmt(pmt, 2), "currency"],
            ["Total paid", fmt(total_paid, 2), "currency"],
            ["Total interest", fmt(total_interest, 2), "currency"],
        ]},
        data={"principal": p, "annual_rate": r_annual, "years": years, "monthly_payment": pmt, "total_paid": total_paid, "total_interest": total_interest, "schedule": schedule},
        assumptions=["Fixed-rate loan; monthly compounding; payments at month-end; no fees or extra payments."],
        warnings=["Educational finance calculation only; not loan or lending advice."],
        visualization=visualization,
    )


@register(
    "econ-npv",
    domain=DOMAIN,
    level="advanced",
    category="finance",
    name="Net Present Value Calculator",
    description="Computes NPV = Σ CFₜ / (1 + r)^t − Initial investment and classifies the investment.",
    fields=[
        ToolField("initial_investment", "Initial investment (cash outflow at t=0)", "number", required=True, default=100000, min=0),
        ToolField("discount_rate", "Discount rate r (decimal)", "number", required=True, default=0.1, min=0, max=1),
        ToolField("cash_flows", "Future cash flows (JSON array, one per period)", "json", required=True, default='[30000, 35000, 40000, 45000, 50000]'),
    ],
    has_visualization=True,
)
def npv(data: dict) -> dict:
    initial = number(data, "initial_investment", required=True, min_value=0)
    rate = number(data, "discount_rate", required=True, min_value=0, max_value=1)
    raw = text_input(data, "cash_flows", required=True)
    try:
        flows = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Cash flows must be a valid JSON array.") from exc
    if not isinstance(flows, list) or len(flows) == 0:
        raise ToolInputError("Provide at least one cash flow value.")
    try:
        flows = [float(x) for x in flows]
    except (TypeError, ValueError) as exc:
        raise ToolInputError("All cash flows must be numeric.") from exc
    pv_flows = []
    npv_val = -initial
    for t, cf in enumerate(flows, start=1):
        pv = cf / (1 + rate) ** t
        pv_flows.append({"period": t, "cash_flow": cf, "pv": pv})
        npv_val += pv
    accept = npv_val > 0
    visualization = {
        "type": "bar_chart",
        "title": "NPV: Present Value of Future Cash Flows",
        "x_label": "Period",
        "y_label": "Present Value",
        "series": [
            {
                "name": "PV of cash flow",
                "points": [{"x": pf["period"], "y": pf["pv"]} for pf in pv_flows],
                "color": "#1f6feb",
            },
        ],
        "npv": npv_val,
    }
    return result(
        f"NPV = {fmt(npv_val, 2)} → {'accept investment' if accept else 'reject investment'} (NPV {'positive' if accept else 'not positive'}).",
        formula="NPV = −C₀ + Σ CFₜ / (1 + r)^t",
        steps=[
            f"Initial investment = {fmt(initial)} (outflow at t=0).",
            f"Discount rate = {pct(rate)} per period.",
            *[f"PV of CF_{pf['period']} = {fmt(pf['cash_flow'])} / (1 + {fmt(rate)})^{pf['period']} = {fmt(pf['pv'], 2)}." for pf in pv_flows],
            f"NPV = −{fmt(initial)} + ΣPV = {fmt(npv_val, 2)}.",
        ],
        table={"columns": ["Period", "Cash flow", "Present value", "Unit"], "rows": [
            [str(pf["period"]), fmt(pf["cash_flow"]), fmt(pf["pv"], 2), "currency"] for pf in pv_flows
        ] + [["NPV", "", fmt(npv_val, 2), "currency"]]},
        data={"initial_investment": initial, "discount_rate": rate, "cash_flows": flows, "npv": npv_val, "accept": accept, "pv_flows": pv_flows},
        assumptions=["Constant discount rate; cash flows occur at period ends; deterministic cash flows."],
        warnings=["Educational finance calculation only; not investment advice."],
        visualization=visualization,
    )


@register(
    "econ-irr",
    domain=DOMAIN,
    level="advanced",
    category="finance",
    name="Internal Rate of Return Calculator",
    description="Computes the IRR: the discount rate that makes NPV = 0, using bisection search.",
    fields=[
        ToolField("initial_investment", "Initial investment (cash outflow at t=0)", "number", required=True, default=100000, min=0),
        ToolField("cash_flows", "Future cash flows (JSON array, one per period)", "json", required=True, default='[30000, 35000, 40000, 45000, 50000]'),
    ],
)
def irr(data: dict) -> dict:
    initial = number(data, "initial_investment", required=True, min_value=0)
    raw = text_input(data, "cash_flows", required=True)
    try:
        flows = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Cash flows must be a valid JSON array.") from exc
    if not isinstance(flows, list) or len(flows) == 0:
        raise ToolInputError("Provide at least one cash flow value.")
    try:
        flows = [float(x) for x in flows]
    except (TypeError, ValueError) as exc:
        raise ToolInputError("All cash flows must be numeric.") from exc

    def npv_at(rate: float) -> float:
        return -initial + sum(cf / (1 + rate) ** (i + 1) for i, cf in enumerate(flows))

    lo, hi = -0.99, 10.0
    flo, fhi = npv_at(lo), npv_at(hi)
    if flo * fhi > 0:
        raise ToolInputError("No IRR found in the searched rate range (−99% to 1000%); cash flows may not cross zero NPV.")
    for _ in range(100):
        mid = (lo + hi) / 2
        fmid = npv_at(mid)
        if abs(fmid) < 1e-9:
            break
        if flo * fmid < 0:
            hi = mid
            fhi = fmid
        else:
            lo = mid
            flo = fmid
    irr_val = (lo + hi) / 2
    summary = f"IRR = {pct(irr_val)} → {'accept' if irr_val > 0 else 'reject'} (NPV = 0 at this rate)."
    return result(
        summary,
        formula="0 = −C₀ + Σ CFₜ / (1 + IRR)^t",
        steps=[
            f"Initial investment = {fmt(initial)}.",
            f"Solved 0 = −{fmt(initial)} + Σ CFₜ / (1 + r)^t by bisection over r ∈ [−99%, 1000%].",
            f"IRR ≈ {pct(irr_val)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Initial investment", fmt(initial), "currency"],
            ["Number of periods", str(len(flows)), "—"],
            ["IRR", pct(irr_val), "—"],
        ]},
        data={"initial_investment": initial, "cash_flows": flows, "irr": irr_val},
        assumptions=["Conventional cash flow pattern (one sign change); deterministic cash flows."],
        warnings=["Educational finance calculation only; not investment advice. Some cash-flow patterns have no or multiple IRRs."],
    )


@register(
    "econ-payback",
    domain=DOMAIN,
    level="advanced",
    category="finance",
    name="Payback Period and Discounted Payback Calculator",
    description="Computes the simple payback period and discounted payback period from cash flows and a discount rate.",
    fields=[
        ToolField("initial_investment", "Initial investment (cash outflow at t=0)", "number", required=True, default=100000, min=0),
        ToolField("cash_flows", "Period cash flows (JSON array)", "json", required=True, default='[30000, 35000, 40000, 45000, 50000]'),
        ToolField("discount_rate", "Discount rate for discounted payback (decimal)", "number", required=True, default=0.1, min=0, max=1),
    ],
)
def payback(data: dict) -> dict:
    initial = number(data, "initial_investment", required=True, min_value=0)
    raw = text_input(data, "cash_flows", required=True)
    try:
        flows = __import__("json").loads(raw)
    except (ValueError, TypeError) as exc:
        raise ToolInputError("Cash flows must be a valid JSON array.") from exc
    if not isinstance(flows, list) or len(flows) == 0:
        raise ToolInputError("Provide at least one cash flow value.")
    try:
        flows = [float(x) for x in flows]
    except (TypeError, ValueError) as exc:
        raise ToolInputError("All cash flows must be numeric.") from exc
    rate = number(data, "discount_rate", required=True, min_value=0, max_value=1)
    # Simple payback
    cumulative = 0.0
    simple_pb = None
    for i, cf in enumerate(flows, start=1):
        cumulative += cf
        if cumulative >= initial:
            prev = cumulative - cf
            fraction = (initial - prev) / cf if cf != 0 else 0
            simple_pb = (i - 1) + fraction
            break
    # Discounted payback
    dcum = 0.0
    disc_pb = None
    for i, cf in enumerate(flows, start=1):
        dcum += cf / (1 + rate) ** i
        if dcum >= initial:
            prev = dcum - cf / (1 + rate) ** i
            fraction = (initial - prev) / (cf / (1 + rate) ** i) if cf != 0 else 0
            disc_pb = (i - 1) + fraction
            break
    summary = f"Simple payback = {fmt(simple_pb, 2) if simple_pb else 'never'} periods; discounted payback = {fmt(disc_pb, 2) if disc_pb else 'never'} periods at {pct(rate)}."
    return result(
        summary,
        formula="Payback = period before recovery + unrecovered cost / cash flow in recovery period",
        steps=[
            f"Initial investment = {fmt(initial)}.",
            "Simple payback: cumulative undiscounted cash flows reach the investment.",
            f"Discounted payback: cumulative discounted cash flows (rate {pct(rate)}) reach the investment.",
        ],
        table={"columns": ["Measure", "Value", "Unit"], "rows": [
            ["Simple payback", fmt(simple_pb, 2) if simple_pb else "Never", "periods"],
            ["Discounted payback", fmt(disc_pb, 2) if disc_pb else "Never", "periods"],
            ["Discount rate", pct(rate), "—"],
        ]},
        data={"initial_investment": initial, "cash_flows": flows, "discount_rate": rate, "simple_payback": simple_pb, "discounted_payback": disc_pb},
        assumptions=["Cash flows occur at period ends; constant discount rate."],
        warnings=["Educational finance calculation only; not investment advice."],
    )


@register(
    "econ-bond-valuation",
    domain=DOMAIN,
    level="advanced",
    category="finance",
    name="Bond Valuation and Yield Calculator",
    description="Computes a bond's price as the present value of coupons plus principal, and its current yield.",
    fields=[
        ToolField("face_value", "Face value (par)", "number", required=True, default=1000, min=1e-9),
        ToolField("coupon_rate", "Annual coupon rate (decimal)", "number", required=True, default=0.05, min=0, max=1),
        ToolField("market_rate", "Market / required yield (decimal)", "number", required=True, default=0.06, min=0, max=1),
        ToolField("years", "Years to maturity", "number", required=True, default=10, min=1),
    ],
)
def bond_valuation(data: dict) -> dict:
    face = number(data, "face_value", required=True, min_value=1e-9)
    coupon_rate = number(data, "coupon_rate", required=True, min_value=0, max_value=1)
    market_rate = number(data, "market_rate", required=True, min_value=0, max_value=1)
    years = number(data, "years", required=True, min_value=1)
    coupon = face * coupon_rate
    pv_coupons = sum(coupon / (1 + market_rate) ** t for t in range(1, int(years) + 1))
    pv_principal = face / (1 + market_rate) ** int(years)
    price = pv_coupons + pv_principal
    current_yield = coupon / price
    premium_discount = "premium" if price > face else ("discount" if price < face else "par")
    summary = f"Bond price = {fmt(price, 2)} ({premium_discount}); current yield = {pct(current_yield)}."
    return result(
        summary,
        formula="Price = Σ C/(1+r)^t + F/(1+r)^n; Current yield = C / Price",
        steps=[
            f"Annual coupon C = {fmt(face)} × {fmt(coupon_rate)} = {fmt(coupon)}.",
            f"PV of coupons = Σ {fmt(coupon)} / (1 + {fmt(market_rate)})^t = {fmt(pv_coupons, 2)}.",
            f"PV of principal = {fmt(face)} / (1 + {fmt(market_rate)})^{fmt(years)} = {fmt(pv_principal, 2)}.",
            f"Price = {fmt(pv_coupons, 2)} + {fmt(pv_principal, 2)} = {fmt(price, 2)}.",
            f"Current yield = {fmt(coupon)} / {fmt(price, 2)} = {pct(current_yield)}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Face value", fmt(face), "currency"],
            ["Coupon rate", pct(coupon_rate), "—"],
            ["Market rate", pct(market_rate), "—"],
            ["Years to maturity", fmt(years), "years"],
            ["Annual coupon", fmt(coupon), "currency"],
            ["Bond price", fmt(price, 2), "currency"],
            ["Current yield", pct(current_yield), "—"],
        ]},
        data={"face_value": face, "coupon_rate": coupon_rate, "market_rate": market_rate, "years": years, "coupon": coupon, "price": price, "current_yield": current_yield},
        assumptions=["Annual coupon payments; flat yield curve; no default risk; held to maturity."],
        warnings=["Educational finance calculation only; not investment or bond-trading advice."],
    )


@register(
    "econ-financial-ratios",
    domain=DOMAIN,
    level="advanced",
    category="accounting",
    name="Financial Ratios Analyzer",
    description="Computes key financial ratios: current ratio, quick ratio, debt-to-equity, ROE, ROA, net profit margin, and asset turnover.",
    fields=[
        ToolField("current_assets", "Current assets", "number", required=True, default=150000, min=0),
        ToolField("current_liabilities", "Current liabilities", "number", required=True, default=100000, min=1e-9),
        ToolField("inventory", "Inventory", "number", required=True, default=50000, min=0),
        ToolField("total_assets", "Total assets", "number", required=True, default=500000, min=1e-9),
        ToolField("total_debt", "Total debt", "number", required=True, default=200000, min=0),
        ToolField("total_equity", "Total equity", "number", required=True, default=300000, min=1e-9),
        ToolField("net_income", "Net income", "number", required=True, default=45000, min=0),
        ToolField("revenue", "Revenue", "number", required=True, default=500000, min=0),
    ],
)
def financial_ratios(data: dict) -> dict:
    ca = number(data, "current_assets", required=True, min_value=0)
    cl = number(data, "current_liabilities", required=True, min_value=1e-9)
    inv = number(data, "inventory", required=True, min_value=0)
    ta = number(data, "total_assets", required=True, min_value=1e-9)
    td = number(data, "total_debt", required=True, min_value=0)
    te = number(data, "total_equity", required=True, min_value=1e-9)
    ni = number(data, "net_income", required=True, min_value=0)
    rev = number(data, "revenue", required=True, min_value=0)
    current_ratio = ca / cl
    quick_ratio = (ca - inv) / cl
    debt_equity = td / te
    roe = ni / te
    roa = ni / ta
    margin = ni / rev if rev > 0 else 0
    turnover = rev / ta
    summary = f"Current ratio = {fmt(current_ratio, 2)}; Quick ratio = {fmt(quick_ratio, 2)}; ROE = {pct(roe)}; ROA = {pct(roa)}; Net margin = {pct(margin)}."
    return result(
        summary,
        formula="Current = CA/CL; Quick = (CA−Inv)/CL; D/E = Debt/Equity; ROE = NI/Equity; ROA = NI/Assets; Margin = NI/Revenue; Turnover = Revenue/Assets",
        steps=[
            f"Current ratio = {fmt(ca)} / {fmt(cl)} = {fmt(current_ratio, 2)}.",
            f"Quick ratio = ({fmt(ca)} − {fmt(inv)}) / {fmt(cl)} = {fmt(quick_ratio, 2)}.",
            f"Debt-to-equity = {fmt(td)} / {fmt(te)} = {fmt(debt_equity, 2)}.",
            f"ROE = {fmt(ni)} / {fmt(te)} = {pct(roe)}.",
            f"ROA = {fmt(ni)} / {fmt(ta)} = {pct(roa)}.",
            f"Net profit margin = {fmt(ni)} / {fmt(rev)} = {pct(margin)}.",
            f"Asset turnover = {fmt(rev)} / {fmt(ta)} = {fmt(turnover, 2)}.",
        ],
        table={"columns": ["Ratio", "Value", "Unit"], "rows": [
            ["Current ratio", fmt(current_ratio, 2), "—"],
            ["Quick ratio", fmt(quick_ratio, 2), "—"],
            ["Debt-to-equity", fmt(debt_equity, 2), "—"],
            ["ROE", pct(roe), "—"],
            ["ROA", pct(roa), "—"],
            ["Net profit margin", pct(margin), "—"],
            ["Asset turnover", fmt(turnover, 2), "—"],
        ]},
        data={"current_assets": ca, "current_liabilities": cl, "inventory": inv, "total_assets": ta, "total_debt": td, "total_equity": te, "net_income": ni, "revenue": rev, "current_ratio": current_ratio, "quick_ratio": quick_ratio, "debt_equity": debt_equity, "roe": roe, "roa": roa, "net_margin": margin, "asset_turnover": turnover},
        assumptions=["Balance-sheet and income-statement values at the same point in time."],
        warnings=["Educational accounting calculation only; not financial advice."],
    )


# ---- Additional Expert --------------------------------------------------------


@register(
    "econ-sharpe-ratio",
    domain=DOMAIN,
    level="expert",
    category="finance",
    name="Risk-Adjusted Return (Sharpe Ratio) Calculator",
    description="Computes the Sharpe ratio = (portfolio return − risk-free rate) / portfolio volatility, and interprets risk-adjusted performance.",
    fields=[
        ToolField("portfolio_return", "Expected portfolio return (decimal)", "number", required=True, default=0.08, min=-1, max=1),
        ToolField("risk_free_rate", "Risk-free rate (decimal)", "number", required=True, default=0.03, min=-1, max=1),
        ToolField("volatility", "Portfolio volatility / std dev (decimal)", "number", required=True, default=0.15, min=1e-6, max=1),
    ],
)
def sharpe_ratio(data: dict) -> dict:
    rp = number(data, "portfolio_return", required=True, min_value=-1, max_value=1)
    rf = number(data, "risk_free_rate", required=True, min_value=-1, max_value=1)
    sigma = number(data, "volatility", required=True, min_value=1e-6, max_value=1)
    excess = rp - rf
    sharpe = excess / sigma
    if sharpe >= 1:
        interpretation = "Good risk-adjusted return"
    elif sharpe >= 0:
        interpretation = "Acceptable but low"
    else:
        interpretation = "Negative (below risk-free)"
    summary = f"Sharpe ratio = {fmt(sharpe, 3)} → {interpretation}. Excess return = {fmt(excess, 4)}."
    return result(
        summary,
        formula="Sharpe = (Rp − Rf) / σp",
        steps=[
            f"Excess return = {fmt(rp)} − {fmt(rf)} = {fmt(excess, 4)}.",
            f"Sharpe ratio = {fmt(excess, 4)} / {fmt(sigma)} = {fmt(sharpe, 3)}.",
            f"Interpretation: {interpretation}.",
        ],
        table={"columns": ["Quantity", "Value", "Unit"], "rows": [
            ["Portfolio return", pct(rp), "—"],
            ["Risk-free rate", pct(rf), "—"],
            ["Volatility", pct(sigma), "—"],
            ["Excess return", fmt(excess, 4), "—"],
            ["Sharpe ratio", fmt(sharpe, 3), "—"],
        ]},
        data={"portfolio_return": rp, "risk_free_rate": rf, "volatility": sigma, "excess_return": excess, "sharpe_ratio": sharpe, "interpretation": interpretation},
        assumptions=["Returns are normally distributed; volatility is standard deviation; single-period."],
        warnings=["Educational finance calculation only; not investment advice. Past volatility does not predict future risk."],
    )



# ---- Expert -----------------------------------------------------------------


@register(
    "econ-working-capital",
    domain=DOMAIN,
    level="expert",
    category="business",
    name="Working Capital and Cash Conversion Cycle Analyzer",
    description="Computes working capital, current ratio, days sales outstanding, days inventory outstanding, days payable outstanding, and the cash conversion cycle.",
    fields=[
        ToolField("current_assets", "Current assets", "number", required=True, default=300000, min=0),
        ToolField("current_liabilities", "Current liabilities", "number", required=True, default=200000, min=1e-9),
        ToolField("receivables", "Accounts receivable", "number", required=True, default=100000, min=0),
        ToolField("inventory", "Inventory", "number", required=True, default=80000, min=0),
        ToolField("payables", "Accounts payable", "number", required=True, default=60000, min=0),
        ToolField("revenue", "Annual revenue", "number", required=True, default=1200000, min=1e-9),
        ToolField("cogs", "Cost of goods sold", "number", required=True, default=720000, min=0),
    ],
)
def working_capital(data: dict) -> dict:
    ca = number(data, "current_assets", required=True, min_value=0)
    cl = number(data, "current_liabilities", required=True, min_value=1e-9)
    ar = number(data, "receivables", required=True, min_value=0)
    inv = number(data, "inventory", required=True, min_value=0)
    ap = number(data, "payables", required=True, min_value=0)
    rev = number(data, "revenue", required=True, min_value=1e-9)
    cogs = number(data, "cogs", required=True, min_value=0)
    working_capital_val = ca - cl
    current_ratio = ca / cl
    dso = (ar / rev) * 365 if rev > 0 else 0
    dio = (inv / cogs) * 365 if cogs > 0 else 0
    dpo = (ap / cogs) * 365 if cogs > 0 else 0
    ccc = dso + dio - dpo
    summary = f"Working capital = {fmt(working_capital_val)}; CCC = {fmt(ccc, 1)} days (DSO={fmt(dso, 1)}, DIO={fmt(dio, 1)}, DPO={fmt(dpo, 1)})."
    return result(
        summary,
        formula="WC = CA − CL; CCC = DSO + DIO − DPO; DSO = (AR/Revenue)·365; DIO = (Inv/COGS)·365; DPO = (AP/COGS)·365",
        steps=[
            f"Working capital = {fmt(ca)} − {fmt(cl)} = {fmt(working_capital_val)}.",
            f"Current ratio = {fmt(ca)} / {fmt(cl)} = {fmt(current_ratio, 2)}.",
            f"DSO = ({fmt(ar)} / {fmt(rev)}) × 365 = {fmt(dso, 1)} days.",
            f"DIO = ({fmt(inv)} / {fmt(cogs)}) × 365 = {fmt(dio, 1)} days.",
            f"DPO = ({fmt(ap)} / {fmt(cogs)}) × 365 = {fmt(dpo, 1)} days.",
            f"CCC = {fmt(dso, 1)} + {fmt(dio, 1)} − {fmt(dpo, 1)} = {fmt(ccc, 1)} days.",
        ],
        table={"columns": ["Measure", "Value", "Unit"], "rows": [
            ["Working capital", fmt(working_capital_val), "currency"],
            ["Current ratio", fmt(current_ratio, 2), "—"],
            ["DSO", fmt(dso, 1), "days"],
            ["DIO", fmt(dio, 1), "days"],
            ["DPO", fmt(dpo, 1), "days"],
            ["Cash conversion cycle", fmt(ccc, 1), "days"],
        ]},
        data={"current_assets": ca, "current_liabilities": cl, "receivables": ar, "inventory": inv, "payables": ap, "revenue": rev, "cogs": cogs, "working_capital": working_capital_val, "current_ratio": current_ratio, "dso": dso, "dio": dio, "dpo": dpo, "ccc": ccc},
        assumptions=["365-day year; balance-sheet and income-statement values for the same period."],
        warnings=["Educational business calculation only; not working-capital or credit advice."],
    )


@register(
    "econ-unit-economics",
    domain=DOMAIN,
    level="expert",
    category="business",
    name="Unit Economics — CAC, LTV and Contribution Margin",
    description="Computes customer acquisition cost (CAC), lifetime value (LTV), LTV:CAC ratio, and contribution margin per customer.",
    fields=[
        ToolField("cac", "Customer acquisition cost", "number", required=True, default=150, min=0),
        ToolField("arpu", "Average revenue per user per month", "number", required=True, default=50, min=0),
        ToolField("margin", "Gross margin (decimal)", "number", required=True, default=0.7, min=0, max=1),
        ToolField("churn", "Monthly churn rate (decimal)", "number", required=True, default=0.05, min=0, max=1),
    ],
)
def unit_economics(data: dict) -> dict:
    cac = number(data, "cac", required=True, min_value=0)
    arpu = number(data, "arpu", required=True, min_value=0)
    margin = number(data, "margin", required=True, min_value=0, max_value=1)
    churn = number(data, "churn", required=True, min_value=0, max_value=1)
    ltv = arpu * margin / churn if churn > 0 else float("inf")
    ltv_cac_ratio = ltv / cac if cac > 0 else float("inf")
    contribution_per_customer = arpu * margin
    payback_months = cac / contribution_per_customer if contribution_per_customer > 0 else float("inf")
    summary = f"LTV = {fmt(ltv)}; LTV:CAC = {fmt(ltv_cac_ratio, 2)}; CAC payback = {fmt(payback_months, 1)} months."
    return result(
        summary,
        formula="LTV = ARPU × margin / churn; LTV:CAC = LTV / CAC; payback = CAC / (ARPU × margin)",
        steps=[
            f"Monthly contribution per customer = {fmt(arpu)} × {fmt(margin)} = {fmt(contribution_per_customer)}.",
            f"Customer lifetime = 1 / {fmt(churn)} = {fmt(1 / churn if churn > 0 else float('inf'), 1)} months.",
            f"LTV = {fmt(arpu)} × {fmt(margin)} / {fmt(churn)} = {fmt(ltv)}.",
            f"LTV:CAC = {fmt(ltv)} / {fmt(cac)} = {fmt(ltv_cac_ratio, 2)}.",
            f"CAC payback = {fmt(cac)} / {fmt(contribution_per_customer)} = {fmt(payback_months, 1)} months.",
        ],
        table={"columns": ["Measure", "Value", "Unit"], "rows": [
            ["CAC", fmt(cac), "currency"],
            ["ARPU/month", fmt(arpu), "currency"],
            ["Gross margin", pct(margin), "—"],
            ["Monthly churn", pct(churn), "—"],
            ["LTV", fmt(ltv), "currency"],
            ["LTV:CAC", fmt(ltv_cac_ratio, 2), "—"],
            ["CAC payback", fmt(payback_months, 1), "months"],
        ]},
        data={"cac": cac, "arpu": arpu, "margin": margin, "churn": churn, "ltv": ltv, "ltv_cac_ratio": ltv_cac_ratio, "contribution_per_customer": contribution_per_customer, "payback_months": payback_months},
        assumptions=["Constant ARPU, margin, and churn; LTV is a perpetuity approximation."],
        warnings=["Educational business calculation only; not unit-economics or investment advice."],
    )


@register(
    "econ-scenario-sensitivity",
    domain=DOMAIN,
    level="expert",
    category="business",
    name="Scenario and Sensitivity Analysis",
    description="Computes profit under base, best, and worst cases and shows sensitivity of profit to price and volume changes.",
    fields=[
        ToolField("price", "Base price per unit", "number", required=True, default=100, min=0),
        ToolField("volume", "Base volume (units)", "number", required=True, default=1000, min=0),
        ToolField("variable_cost", "Variable cost per unit", "number", required=True, default=40, min=0),
        ToolField("fixed_cost", "Fixed cost", "number", required=True, default=30000, min=0),
        ToolField("price_change", "Price change for sensitivity (±, decimal)", "number", required=True, default=0.1, min=-0.9, max=0.9),
        ToolField("volume_change", "Volume change for sensitivity (±, decimal)", "number", required=True, default=0.1, min=-0.9, max=0.9),
    ],
)
def scenario_sensitivity(data: dict) -> dict:
    p = number(data, "price", required=True, min_value=0)
    q = number(data, "volume", required=True, min_value=0)
    vc = number(data, "variable_cost", required=True, min_value=0)
    fc = number(data, "fixed_cost", required=True, min_value=0)
    pc = number(data, "price_change", required=True, min_value=-0.9, max_value=0.9)
    qc = number(data, "volume_change", required=True, min_value=-0.9, max_value=0.9)

    def profit(price_val: float, vol_val: float) -> float:
        return price_val * vol_val - vc * vol_val - fc

    base = profit(p, q)
    best_p = p * (1 + pc)
    best_q = q * (1 + qc)
    worst_p = p * (1 - pc)
    worst_q = q * (1 - qc)
    best = profit(best_p, best_q)
    worst = profit(worst_p, worst_q)
    price_up = profit(p * (1 + pc), q)
    price_down = profit(p * (1 - pc), q)
    vol_up = profit(p, q * (1 + qc))
    vol_down = profit(p, q * (1 - qc))
    summary = f"Base profit = {fmt(base)}; Best case = {fmt(best)}; Worst case = {fmt(worst)}. Price ±{pct(pc)} → profit {fmt(price_up)} / {fmt(price_down)}; volume ±{pct(qc)} → {fmt(vol_up)} / {fmt(vol_down)}."
    return result(
        summary,
        formula="Profit = (P − VC)·Q − FC; scenarios vary P and Q by ±change%",
        steps=[
            f"Base profit = ({fmt(p)} − {fmt(vc)}) × {fmt(q)} − {fmt(fc)} = {fmt(base)}.",
            f"Best case = ({fmt(best_p)} − {fmt(vc)}) × {fmt(best_q)} − {fmt(fc)} = {fmt(best)}.",
            f"Worst case = ({fmt(worst_p)} − {fmt(vc)}) × {fmt(worst_q)} − {fmt(fc)} = {fmt(worst)}.",
            f"Price +{pct(pc)} → profit {fmt(price_up)}; Price −{pct(pc)} → profit {fmt(price_down)}.",
            f"Volume +{pct(qc)} → profit {fmt(vol_up)}; Volume −{pct(qc)} → profit {fmt(vol_down)}.",
        ],
        table={"columns": ["Scenario", "Price", "Volume", "Profit", "Unit"], "rows": [
            ["Worst case", fmt(worst_p), fmt(worst_q), fmt(worst), "currency"],
            ["Base case", fmt(p), fmt(q), fmt(base), "currency"],
            ["Best case", fmt(best_p), fmt(best_q), fmt(best), "currency"],
        ]},
        data={"price": p, "volume": q, "variable_cost": vc, "fixed_cost": fc, "base_profit": base, "best_profit": best, "worst_profit": worst, "price_change": pc, "volume_change": qc, "profit_price_up": price_up, "profit_price_down": price_down, "profit_vol_up": vol_up, "profit_vol_down": vol_down},
        assumptions=["Linear costs and revenue; scenarios change only price and volume."],
        warnings=["Educational business calculation only; not financial advice. Scenario outcomes are illustrative, not forecasts."],
    )


