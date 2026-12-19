"""Probability & Statistics tools (40).

All calculations use numpy/scipy or explicit arithmetic. Outputs include the
formula and assumptions so learners can see why a result is what it is.
"""

from __future__ import annotations

import csv
import math
import random
import re
from collections import Counter
from io import StringIO
from typing import Any, Optional

import numpy as np
from scipy import stats as sps

from app.tools.helpers import (
    boolean,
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

DOMAIN = "statistics"


def _values(data: dict, key: str = "values", *, min_items: int = 2) -> list[float]:
    return numbers_input(data, key, min_items=min_items, max_items=100_000)


def _confidence(data: dict) -> float:
    confidence = number(data, "confidence", default=0.95, min_value=0.01, max_value=0.999)
    return confidence


def _parse_groups(raw: str) -> list[list[float]]:
    groups = []
    for chunk in re.split(r"[;\n]+", raw):
        if not chunk.strip():
            continue
        groups.append(numbers_input({"values": chunk}, "values", min_items=1))
    if len(groups) < 2:
        raise ToolInputError("Provide at least two groups separated by semicolons or new lines.")
    return groups


def _regression(x: np.ndarray, y: np.ndarray) -> dict:
    if len(x) != len(y) or len(x) < 2:
        raise ToolInputError("x and y must have the same length and at least two points.")
    design = np.column_stack([np.ones_like(x), x])
    coefficients, residuals, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    predictions = design @ coefficients
    ss_res = float(np.sum((y - predictions) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    n = len(x)
    if n > 2:
        se = math.sqrt(ss_res / (n - 2))
        se_slope = se / math.sqrt(float(np.sum((x - np.mean(x)) ** 2))) if np.var(x) > 0 else float("inf")
        t_value = coefficients[1] / se_slope if se_slope not in (0, float("inf")) else float("nan")
        p_value = float(2 * (1 - sps.t.cdf(abs(t_value), df=n - 2))) if math.isfinite(t_value) else float("nan")
    else:
        se_slope = p_value = float("nan")
    return {
        "intercept": float(coefficients[0]),
        "slope": float(coefficients[1]),
        "r_squared": r_squared,
        "predictions": predictions,
        "se_slope": se_slope,
        "p_value": p_value,
        "equation": f"y = {fmt(float(coefficients[1]), 4)}x + {fmt(float(coefficients[0]), 4)}",
    }


@register(
    "stat-dataset-profiler",
    domain=DOMAIN,
    level="core",
    category="data-prep",
    name="Dataset Profiler",
    description="Profiles a CSV dataset: column types, missing values, uniqueness, and numeric summaries.",
    fields=[ToolField("csv_text", "CSV data (with header)", "dataset", required=True, rows=12, default="name,score,grade\nAda,92,A\nGrace,88,B\nAlan,,C\nKatherine,95,A")],
    has_visualization=False,
)
def dataset_profiler(data: dict) -> dict:
    raw = text_input(data, "csv_text", required=True)
    reader = csv.DictReader(StringIO(raw))
    if not reader.fieldnames:
        raise ToolInputError("CSV must include a header row.")
    rows = list(reader)
    if not rows:
        raise ToolInputError("CSV has no data rows.")
    columns = []
    for name in reader.fieldnames:
        values = [(row.get(name) or "").strip() for row in rows]
        missing = sum(1 for value in values if value == "")
        present = [value for value in values if value != ""]
        numeric = []
        for value in present:
            try:
                numeric.append(float(value))
            except ValueError:
                numeric = []
                break
        column = {
            "name": name,
            "missing": missing,
            "unique": len(set(present)),
            "type": "numeric" if present and numeric else "text",
        }
        if numeric:
            column.update(
                {
                    "mean": float(np.mean(numeric)),
                    "std": float(np.std(numeric, ddof=1)) if len(numeric) > 1 else 0.0,
                    "min": float(min(numeric)),
                    "max": float(max(numeric)),
                }
            )
        columns.append(column)
    return result(
        f"{len(rows)} row(s), {len(columns)} column(s).",
        table={
            "columns": ["Column", "Type", "Missing", "Unique", "Mean", "Std", "Min", "Max"],
            "rows": [
                [
                    column["name"], column["type"], column["missing"], column["unique"],
                    fmt(column.get("mean")) if "mean" in column else "—",
                    fmt(column.get("std")) if "std" in column else "—",
                    fmt(column.get("min")) if "min" in column else "—",
                    fmt(column.get("max")) if "max" in column else "—",
                ]
                for column in columns
            ],
        },
        data={"columns": columns, "rows": len(rows)},
    )


@register(
    "stat-descriptive",
    domain=DOMAIN,
    level="core",
    category="descriptive",
    name="Descriptive Statistics",
    description="Computes mean, median, mode, variance, standard deviation, range, quartiles, and skewness.",
    fields=[ToolField("values", "Values", "text", required=True, default="12, 15, 11, 18, 20, 15, 14, 19")],
)
def descriptive(data: dict) -> dict:
    values = np.array(_values(data))
    mode_result = sps.mode(values, keepdims=False)
    q1, q2, q3 = np.percentile(values, [25, 50, 75])
    summary = {
        "n": int(len(values)),
        "mean": float(np.mean(values)),
        "median": float(np.median(values)),
        "mode": float(mode_result.mode),
        "variance_sample": float(np.var(values, ddof=1)) if len(values) > 1 else 0.0,
        "std_sample": float(np.std(values, ddof=1)) if len(values) > 1 else 0.0,
        "min": float(np.min(values)),
        "max": float(np.max(values)),
        "range": float(np.max(values) - np.min(values)),
        "q1": float(q1),
        "q3": float(q3),
        "iqr": float(q3 - q1),
        "skewness": float(sps.skew(values)) if len(values) > 2 else 0.0,
    }
    return result(
        f"Mean {fmt(summary['mean'])}, median {fmt(summary['median'])}, sample SD {fmt(summary['std_sample'])}.",
        formula="x̄ = Σx/n; s² = Σ(x−x̄)²/(n−1)",
        table={
            "columns": ["Statistic", "Value"],
            "rows": [[key.replace("_", " ").title(), fmt(value)] for key, value in summary.items()],
        },
        data=summary,
    )


@register(
    "stat-frequency-table",
    domain=DOMAIN,
    level="core",
    category="descriptive",
    name="Frequency Table",
    description="Builds a frequency and relative-frequency table for categorical or discrete values.",
    fields=[ToolField("values", "Values", "text", required=True, default="A, B, A, C, B, A, D, C, A")],
)
def frequency_table(data: dict) -> dict:
    raw = text_input(data, "values", required=True)
    items = [item.strip() for item in re.split(r"[,;\n]+", raw) if item.strip()]
    if not items:
        raise ToolInputError("Provide at least one value.")
    counts = Counter(items)
    total = len(items)
    rows = [[value, count, pct(count / total)] for value, count in counts.most_common()]
    return result(
        f"{len(counts)} distinct value(s) across {total} observation(s).",
        table={"columns": ["Value", "Frequency", "Relative"], "rows": rows},
        data={"counts": dict(counts), "total": total},
    )


@register(
    "stat-histogram",
    domain=DOMAIN,
    level="core",
    category="visualization",
    name="Histogram Builder",
    description="Bins numeric data and returns bin counts, relative frequencies, and chart-ready values.",
    fields=[
        ToolField("values", "Values", "text", required=True, default="1,2,2,3,3,3,4,4,5,6,7,8,9"),
        ToolField("bins", "Bin count", "number", default=6, min=1, max=100),
    ],
    has_visualization=True,
)
def histogram(data: dict) -> dict:
    values = np.array(_values(data))
    bins = integer(data, "bins", default=6, min_value=1, max_value=100)
    counts, edges = np.histogram(values, bins=bins)
    rows = [
        [f"[{fmt(edges[i], 4)}, {fmt(edges[i + 1], 4)}", int(counts[i]), pct(counts[i] / len(values))]
        for i in range(len(counts))
    ]
    return result(
        f"{len(values)} values across {bins} bin(s).",
        table={"columns": ["Bin", "Count", "Relative"], "rows": rows},
        data={"counts": counts.tolist(), "edges": edges.tolist()},
        visualization={"type": "bar", "series": [{"name": "Frequency", "values": counts.tolist(), "labels": [f"{fmt(e, 2)}" for e in edges[:-1]]}]},
    )


@register(
    "stat-boxplot-summary",
    domain=DOMAIN,
    level="core",
    category="descriptive",
    name="Box Plot Summary",
    description="Returns the five-number summary, fences, and flagged outliers for a dataset.",
    fields=[ToolField("values", "Values", "text", required=True, default="2, 4, 6, 8, 10, 12, 14, 100")],
    has_visualization=True,
)
def boxplot_summary(data: dict) -> dict:
    values = np.array(_values(data))
    q1, median, q3 = np.percentile(values, [25, 50, 75])
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = values[(values < lower) | (values > upper)]
    return result(
        f"Median {fmt(float(median))}; IQR {fmt(float(iqr))}; {len(outliers)} outlier(s).",
        formula="Outlier fences: Q1 − 1.5·IQR and Q3 + 1.5·IQR",
        table={
            "columns": ["Statistic", "Value"],
            "rows": [
                ["Minimum", fmt(float(np.min(values)))],
                ["Q1", fmt(float(q1))],
                ["Median", fmt(float(median))],
                ["Q3", fmt(float(q3))],
                ["Maximum", fmt(float(np.max(values)))],
                ["Lower fence", fmt(float(lower))],
                ["Upper fence", fmt(float(upper))],
            ],
        },
        data={"outliers": [float(v) for v in outliers], "lower_fence": float(lower), "upper_fence": float(upper)},
        visualization={"type": "box", "series": [{"name": "Data", "min": float(np.min(values)), "q1": float(q1), "median": float(median), "q3": float(q3), "max": float(np.max(values)), "outliers": [float(v) for v in outliers]}]},
    )


@register(
    "stat-data-cleaner",
    domain=DOMAIN,
    level="core",
    category="data-prep",
    name="Data Cleaner",
    description="Removes duplicates and handles blank or invalid values with drop, mean, median, or zero strategies.",
    fields=[
        ToolField("values", "Values (blanks allowed)", "text", required=True, rows=4, default="10, 12, , 12, 14, n/a, 16"),
        ToolField("strategy", "Missing-value strategy", "select", default="drop", options=[
            {"value": "drop", "label": "Drop missing"},
            {"value": "mean", "label": "Fill with mean"},
            {"value": "median", "label": "Fill with median"},
            {"value": "zero", "label": "Fill with zero"},
        ]),
        ToolField("remove_duplicates", "Remove duplicate values", "boolean", default=True),
    ],
)
def data_cleaner(data: dict) -> dict:
    raw = text_input(data, "values", required=True)
    tokens = [token.strip() for token in re.split(r"[,;\n]+", raw)]
    strategy = choose(data.get("strategy"), ["drop", "mean", "median", "zero"], label="Strategy", default="drop")
    valid: list[float] = []
    missing = 0
    invalid = 0
    for token in tokens:
        if token == "":
            missing += 1
            continue
        try:
            value = float(token)
            if math.isfinite(value):
                valid.append(value)
            else:
                invalid += 1
        except ValueError:
            invalid += 1
    removed_duplicates = 0
    if boolean(data, "remove_duplicates", default=True):
        seen = set()
        cleaned = []
        for value in valid:
            if value in seen:
                removed_duplicates += 1
                continue
            seen.add(value)
            cleaned.append(value)
        valid = cleaned
    if strategy != "drop" and (missing + invalid) > 0:
        fill = 0.0 if strategy == "zero" or not valid else float(np.mean(valid) if strategy == "mean" else np.median(valid))
        valid.extend([fill] * (missing + invalid))
    return result(
        f"{len(valid)} clean value(s); {missing} blank, {invalid} invalid, {removed_duplicates} duplicate(s) handled.",
        data={"cleaned": valid, "missing": missing, "invalid": invalid, "removed_duplicates": removed_duplicates},
        assumptions=["Text values such as 'n/a' are treated as invalid rather than silently converted."],
    )


@register(
    "stat-outlier-detector",
    domain=DOMAIN,
    level="core",
    category="data-prep",
    name="Outlier Detector",
    description="Flags outliers using the IQR fences or z-score threshold and reports their values.",
    fields=[
        ToolField("values", "Values", "text", required=True, default="10, 11, 12, 13, 14, 15, 100"),
        ToolField("method", "Method", "select", default="iqr", options=[{"value": "iqr", "label": "IQR fences"}, {"value": "zscore", "label": "Z-score"}]),
        ToolField("threshold", "Z-score threshold", "number", default=3, min=1, max=10),
    ],
)
def outlier_detector(data: dict) -> dict:
    values = np.array(_values(data))
    method = choose(data.get("method"), ["iqr", "zscore"], label="Method", default="iqr")
    if method == "iqr":
        q1, q3 = np.percentile(values, [25, 75])
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = (values < lower) | (values > upper)
        detail = f"IQR fences [{fmt(float(lower))}, {fmt(float(upper))}]"
    else:
        threshold = number(data, "threshold", default=3, min_value=1, max_value=10)
        mean, std = np.mean(values), np.std(values, ddof=1) if len(values) > 1 else 0.0
        if std == 0:
            raise ToolInputError("Z-score detection needs a non-zero standard deviation.")
        z = np.abs((values - mean) / std)
        mask = z > threshold
        detail = f"|z| > {fmt(threshold)}"
    outliers = values[mask]
    return result(
        f"{len(outliers)} outlier(s) detected using {method.upper()} ({detail}).",
        table={"columns": ["Index", "Value"], "rows": [[int(i), float(values[i])] for i in np.where(mask)[0]]} if len(outliers) else None,
        data={"outliers": [float(v) for v in outliers], "mask": mask.tolist()},
    )


@register(
    "stat-correlation",
    domain=DOMAIN,
    level="core",
    category="relationship",
    name="Correlation Analysis",
    description="Computes Pearson or Spearman correlation with a significance test.",
    fields=[
        ToolField("x_values", "X values", "text", required=True, default="1,2,3,4,5,6"),
        ToolField("y_values", "Y values", "text", required=True, default="2,4,5,4,5,7"),
        ToolField("method", "Method", "select", default="pearson", options=[{"value": "pearson", "label": "Pearson"}, {"value": "spearman", "label": "Spearman"}]),
    ],
    has_visualization=True,
)
def correlation(data: dict) -> dict:
    x = np.array(numbers_input(data, "x_values", min_items=2))
    y = np.array(numbers_input(data, "y_values", min_items=2))
    require(len(x) == len(y), "X and Y must have the same length.")
    method = choose(data.get("method"), ["pearson", "spearman"], label="Method", default="pearson")
    if method == "pearson":
        r, p = sps.pearsonr(x, y)
    else:
        r, p = sps.spearmanr(x, y)
    return result(
        f"{method.title()} r = {fmt(float(r), 4)} (p = {fmt(float(p), 4)}).",
        formula="r = Σ((x−x̄)(y−ȳ)) / √(Σ(x−x̄)²Σ(y−ȳ)²)",
        data={"r": float(r), "p_value": float(p), "n": len(x)},
        warnings=["Correlation does not establish causation."] if abs(float(r)) > 0.7 else [],
        visualization={"type": "scatter", "series": [{"name": "Data", "x": x.tolist(), "y": y.tolist()}]},
    )


@register(
    "stat-covariance",
    domain=DOMAIN,
    level="core",
    category="relationship",
    name="Covariance Calculator",
    description="Computes sample or population covariance and the corresponding correlation.",
    fields=[
        ToolField("x_values", "X values", "text", required=True, default="1,2,3,4,5"),
        ToolField("y_values", "Y values", "text", required=True, default="2,4,6,8,10"),
        ToolField("sample", "Sample covariance", "boolean", default=True),
    ],
)
def covariance(data: dict) -> dict:
    x = np.array(numbers_input(data, "x_values", min_items=2))
    y = np.array(numbers_input(data, "y_values", min_items=2))
    require(len(x) == len(y), "X and Y must have the same length.")
    ddof = 1 if boolean(data, "sample", default=True) else 0
    cov = float(np.cov(x, y, ddof=ddof)[0, 1])
    r = float(np.corrcoef(x, y)[0, 1])
    return result(
        f"Covariance = {fmt(cov)}; correlation = {fmt(r, 4)}.",
        formula="cov(x,y) = Σ(x−x̄)(y−ȳ)/(n−1) for sample covariance",
        data={"covariance": cov, "correlation": r},
    )


@register(
    "stat-normal-probability",
    domain=DOMAIN,
    level="core",
    category="distributions",
    name="Normal Probability",
    description="Computes normal probabilities and z-scores for less-than, greater-than, or between ranges.",
    fields=[
        ToolField("mean", "Mean μ", "number", default=0),
        ToolField("sd", "Standard deviation σ", "number", default=1, min=1e-9),
        ToolField("x", "X", "number", default=1),
        ToolField("x2", "Upper X (for between)", "number"),
        ToolField("mode", "Probability", "select", default="less", options=[{"value": "less", "label": "P(X < x)"}, {"value": "greater", "label": "P(X > x)"}, {"value": "between", "label": "P(x1 < X < x2)"}]),
    ],
    has_visualization=True,
)
def normal_probability(data: dict) -> dict:
    mean = number(data, "mean", default=0)
    sd = number(data, "sd", default=1, min_value=1e-9)
    x = number(data, "x", default=1)
    mode = choose(data.get("mode"), ["less", "greater", "between"], label="Probability", default="less")
    z = (x - mean) / sd
    if mode == "between":
        x2 = number(data, "x2", required=True)
        low, high = min(x, x2), max(x, x2)
        probability = float(sps.norm.cdf(high, mean, sd) - sps.norm.cdf(low, mean, sd))
        summary = f"P({fmt(low)} < X < {fmt(high)}) = {fmt(probability, 6)}"
    elif mode == "greater":
        probability = float(sps.norm.sf(x, mean, sd))
        summary = f"P(X > {fmt(x)}) = {fmt(probability, 6)}"
    else:
        probability = float(sps.norm.cdf(x, mean, sd))
        summary = f"P(X < {fmt(x)}) = {fmt(probability, 6)}"
    return result(
        summary,
        formula="z = (x − μ)/σ",
        data={"probability": probability, "z": float(z)},
        visualization={"type": "distribution", "series": [{"name": "Normal", "mean": mean, "sd": sd}]},
    )


@register(
    "stat-binomial-probability",
    domain=DOMAIN,
    level="core",
    category="distributions",
    name="Binomial Probability",
    description="Computes exact, at-most, or at-least binomial probabilities with mean and variance.",
    fields=[
        ToolField("n", "Trials n", "number", default=10, min=0, max=10000),
        ToolField("p", "Success probability p", "number", default=0.5, min=0, max=1),
        ToolField("k", "Successes k", "number", default=5, min=0),
        ToolField("mode", "Probability", "select", default="exact", options=[{"value": "exact", "label": "P(X = k)"}, {"value": "at_most", "label": "P(X ≤ k)"}, {"value": "at_least", "label": "P(X ≥ k)"}]),
    ],
)
def binomial_probability(data: dict) -> dict:
    n = integer(data, "n", default=10, min_value=0, max_value=10000)
    p = number(data, "p", default=0.5, min_value=0, max_value=1)
    k = integer(data, "k", default=5, min_value=0, max_value=n)
    mode = choose(data.get("mode"), ["exact", "at_most", "at_least"], label="Probability", default="exact")
    if mode == "exact":
        probability = float(sps.binom.pmf(k, n, p))
        summary = f"P(X = {k}) = {fmt(probability, 6)}"
    elif mode == "at_most":
        probability = float(sps.binom.cdf(k, n, p))
        summary = f"P(X ≤ {k}) = {fmt(probability, 6)}"
    else:
        probability = float(sps.binom.sf(k - 1, n, p))
        summary = f"P(X ≥ {k}) = {fmt(probability, 6)}"
    return result(
        summary,
        formula="P(X=k) = C(n,k) p^k (1−p)^(n−k)",
        data={"probability": probability, "mean": n * p, "variance": n * p * (1 - p)},
    )


@register(
    "stat-poisson-probability",
    domain=DOMAIN,
    level="core",
    category="distributions",
    name="Poisson Probability",
    description="Computes Poisson probabilities for an event rate and count.",
    fields=[
        ToolField("rate", "Rate λ", "number", default=3, min=0),
        ToolField("k", "Events k", "number", default=2, min=0),
        ToolField("mode", "Probability", "select", default="exact", options=[{"value": "exact", "label": "P(X = k)"}, {"value": "at_most", "label": "P(X ≤ k)"}, {"value": "at_least", "label": "P(X ≥ k)"}]),
    ],
)
def poisson_probability(data: dict) -> dict:
    rate = number(data, "rate", default=3, min_value=0)
    k = integer(data, "k", default=2, min_value=0, max_value=100000)
    mode = choose(data.get("mode"), ["exact", "at_most", "at_least"], label="Probability", default="exact")
    if mode == "exact":
        probability = float(sps.poisson.pmf(k, rate))
        summary = f"P(X = {k}) = {fmt(probability, 6)}"
    elif mode == "at_most":
        probability = float(sps.poisson.cdf(k, rate))
        summary = f"P(X ≤ {k}) = {fmt(probability, 6)}"
    else:
        probability = float(sps.poisson.sf(k - 1, rate))
        summary = f"P(X ≥ {k}) = {fmt(probability, 6)}"
    return result(
        summary,
        formula="P(X=k) = e^(−λ) λ^k / k!",
        data={"probability": probability, "mean": rate, "variance": rate},
    )


@register(
    "stat-distribution-explorer",
    domain=DOMAIN,
    level="core",
    category="distributions",
    name="Distribution Explorer",
    description="Returns density/mass, cumulative probability, mean, and variance for common distributions.",
    fields=[
        ToolField("distribution", "Distribution", "select", required=True, default="normal", options=[
            {"value": "normal", "label": "Normal"},
            {"value": "binomial", "label": "Binomial"},
            {"value": "poisson", "label": "Poisson"},
            {"value": "exponential", "label": "Exponential"},
            {"value": "uniform", "label": "Uniform"},
        ]),
        ToolField("x", "X", "number", default=1),
        ToolField("param1", "Parameter 1", "number", default=0),
        ToolField("param2", "Parameter 2", "number", default=1),
    ],
)
def distribution_explorer(data: dict) -> dict:
    distribution = choose(data.get("distribution"), ["normal", "binomial", "poisson", "exponential", "uniform"], label="Distribution", default="normal")
    x = number(data, "x", default=1)
    p1 = number(data, "param1", default=0)
    p2 = number(data, "param2", default=1)
    if distribution == "normal":
        mean, sd = p1, max(p2, 1e-9)
        density = float(sps.norm.pdf(x, mean, sd))
        cdf = float(sps.norm.cdf(x, mean, sd))
        moments = {"mean": mean, "variance": sd ** 2}
        formula = "f(x) = exp(−(x−μ)²/(2σ²)) / (σ√(2π))"
    elif distribution == "binomial":
        n, p = int(p1), p2
        n = max(0, n)
        p = min(1.0, max(0.0, p))
        density = float(sps.binom.pmf(int(x), n, p))
        cdf = float(sps.binom.cdf(int(x), n, p))
        moments = {"mean": n * p, "variance": n * p * (1 - p)}
        formula = "P(X=k) = C(n,k) p^k (1−p)^(n−k)"
    elif distribution == "poisson":
        rate = max(0.0, p1)
        density = float(sps.poisson.pmf(int(x), rate))
        cdf = float(sps.poisson.cdf(int(x), rate))
        moments = {"mean": rate, "variance": rate}
        formula = "P(X=k) = e^(−λ) λ^k / k!"
    elif distribution == "exponential":
        rate = max(1e-9, p1)
        density = float(sps.expon.pdf(x, scale=1 / rate))
        cdf = float(sps.expon.cdf(x, scale=1 / rate))
        moments = {"mean": 1 / rate, "variance": 1 / rate ** 2}
        formula = "f(x) = λe^(−λx), x ≥ 0"
    else:
        low, high = sorted((p1, p2))
        if high <= low:
            high = low + 1
        density = 1 / (high - low) if low <= x <= high else 0.0
        cdf = 0.0 if x < low else 1.0 if x > high else (x - low) / (high - low)
        moments = {"mean": (low + high) / 2, "variance": (high - low) ** 2 / 12}
        formula = "f(x) = 1/(b−a) on [a,b]"
    return result(
        f"{distribution.title()} at x={fmt(x)}: density/mass {fmt(density, 6)}, CDF {fmt(cdf, 6)}.",
        formula=formula,
        data={"density": density, "cdf": cdf, **moments},
    )


@register(
    "stat-random-sampling",
    domain=DOMAIN,
    level="core",
    category="sampling",
    name="Random Sampling",
    description="Draws a reproducible random sample with or without replacement and reports the sample mean.",
    fields=[
        ToolField("population", "Population values (optional)", "text", rows=4, default="1,2,3,4,5,6,7,8,9,10"),
        ToolField("sample_size", "Sample size", "number", default=4, min=1, max=10000),
        ToolField("seed", "Seed", "number", default=42),
        ToolField("replace", "With replacement", "boolean", default=False),
    ],
)
def random_sampling(data: dict) -> dict:
    population = numbers_input(data, "population", required=False, max_items=100000)
    if not population:
        population = [float(i) for i in range(1, 101)]
    size = integer(data, "sample_size", default=4, min_value=1, max_value=len(population) if not boolean(data, "replace", default=False) else 10000)
    seed = integer(data, "seed", default=42)
    replace = boolean(data, "replace", default=False)
    rng = random.Random(seed)
    sample = rng.choices(population, k=size) if replace else rng.sample(population, k=size)
    return result(
        f"Sample of {size}: {', '.join(fmt(v, 4) for v in sample)}",
        data={"sample": sample, "sample_mean": float(np.mean(sample)), "seed": seed, "replacement": replace},
        assumptions=["A fixed seed makes the sample reproducible; it is not evidence of true randomness."],
    )


@register(
    "stat-sample-size-mean",
    domain=DOMAIN,
    level="core",
    category="sampling",
    name="Sample Size for a Mean",
    description="Computes the sample size needed for a target margin of error at a confidence level.",
    fields=[
        ToolField("margin", "Margin of error", "number", required=True, default=2, min=1e-9),
        ToolField("sd", "Population SD (estimate)", "number", required=True, default=10, min=1e-9),
        ToolField("confidence", "Confidence level", "number", default=0.95, min=0.01, max=0.999),
    ],
)
def sample_size_mean(data: dict) -> dict:
    margin = number(data, "margin", required=True, min_value=1e-9)
    sd = number(data, "sd", required=True, min_value=1e-9)
    confidence = number(data, "confidence", default=0.95, min_value=0.01, max_value=0.999)
    z = float(sps.norm.ppf(1 - (1 - confidence) / 2))
    size = math.ceil((z * sd / margin) ** 2)
    return result(
        f"Required sample size: {size}.",
        formula="n = (z* · σ / E)², rounded up",
        data={"sample_size": size, "z": z},
    )


@register(
    "stat-ci-mean",
    domain=DOMAIN,
    level="core",
    category="inference",
    name="Confidence Interval for a Mean",
    description="Computes a t-based or z-based confidence interval for a sample mean.",
    fields=[
        ToolField("values", "Sample values", "text", required=True, default="12, 14, 13, 15, 16, 14, 13, 15"),
        ToolField("confidence", "Confidence level", "number", default=0.95, min=0.01, max=0.999),
        ToolField("population_sd", "Known population SD (optional)", "number", min=1e-9),
    ],
)
def ci_mean(data: dict) -> dict:
    values = np.array(_values(data))
    confidence = _confidence(data)
    n = len(values)
    mean = float(np.mean(values))
    population_sd = data.get("population_sd")
    if population_sd not in (None, ""):
        sd = number(data, "population_sd", min_value=1e-9)
        critical = float(sps.norm.ppf(1 - (1 - confidence) / 2))
        margin = critical * sd / math.sqrt(n)
        method = "z"
    else:
        sd = float(np.std(values, ddof=1))
        critical = float(sps.t.ppf(1 - (1 - confidence) / 2, df=n - 1))
        margin = critical * sd / math.sqrt(n)
        method = "t"
    return result(
        f"{pct(confidence, 1)} CI: [{fmt(mean - margin)}, {fmt(mean + margin)}] (n={n}, {method}-based).",
        formula="x̄ ± t* · s/√n" if method == "t" else "x̄ ± z* · σ/√n",
        data={"mean": mean, "lower": mean - margin, "upper": mean + margin, "margin": margin, "critical": critical, "n": n},
    )


@register(
    "stat-ci-proportion",
    domain=DOMAIN,
    level="core",
    category="inference",
    name="Confidence Interval for a Proportion",
    description="Computes a Wald or Wilson confidence interval for a binomial proportion.",
    fields=[
        ToolField("successes", "Successes", "number", required=True, default=45, min=0),
        ToolField("trials", "Trials", "number", required=True, default=100, min=1),
        ToolField("confidence", "Confidence level", "number", default=0.95, min=0.01, max=0.999),
        ToolField("method", "Method", "select", default="wilson", options=[{"value": "wilson", "label": "Wilson"}, {"value": "wald", "label": "Wald"}]),
    ],
)
def ci_proportion(data: dict) -> dict:
    successes = integer(data, "successes", required=True, min_value=0)
    trials = integer(data, "trials", required=True, min_value=1)
    require(successes <= trials, "Successes cannot exceed trials.")
    confidence = _confidence(data)
    method = choose(data.get("method"), ["wilson", "wald"], label="Method", default="wilson")
    p_hat = successes / trials
    z = float(sps.norm.ppf(1 - (1 - confidence) / 2))
    if method == "wald":
        margin = z * math.sqrt(p_hat * (1 - p_hat) / trials)
        lower, upper = p_hat - margin, p_hat + margin
    else:
        denominator = 1 + z ** 2 / trials
        center = (p_hat + z ** 2 / (2 * trials)) / denominator
        margin = z * math.sqrt(p_hat * (1 - p_hat) / trials + z ** 2 / (4 * trials ** 2)) / denominator
        lower, upper = center - margin, center + margin
    return result(
        f"p̂ = {fmt(p_hat, 4)}; {pct(confidence, 1)} CI: [{fmt(max(0, lower), 4)}, {fmt(min(1, upper), 4)}].",
        formula="Wilson score interval" if method == "wilson" else "p̂ ± z*√(p̂(1−p̂)/n)",
        data={"p_hat": p_hat, "lower": max(0.0, lower), "upper": min(1.0, upper), "margin": margin, "method": method},
    )


@register(
    "stat-one-sample-t-test",
    domain=DOMAIN,
    level="core",
    category="inference",
    name="One-Sample t-Test",
    description="Tests a sample mean against a hypothesized value with a t statistic and p-value.",
    fields=[
        ToolField("values", "Sample values", "text", required=True, default="12, 14, 13, 15, 16, 14, 13, 15"),
        ToolField("mu0", "Hypothesized mean μ₀", "number", required=True, default=14),
        ToolField("alternative", "Alternative", "select", default="two-sided", options=[{"value": "two-sided", "label": "Two-sided"}, {"value": "greater", "label": "Greater"}, {"value": "less", "label": "Less"}]),
    ],
)
def one_sample_t_test(data: dict) -> dict:
    values = np.array(_values(data))
    mu0 = number(data, "mu0", required=True)
    alternative = choose(data.get("alternative"), ["two-sided", "greater", "less"], label="Alternative", default="two-sided")
    t_stat, p_value = sps.ttest_1samp(values, mu0, alternative=alternative)
    return result(
        f"t = {fmt(float(t_stat), 4)}, p = {fmt(float(p_value), 6)} ({alternative}).",
        formula="t = (x̄ − μ₀)/(s/√n)",
        data={"t": float(t_stat), "p_value": float(p_value), "df": len(values) - 1, "mean": float(np.mean(values))},
    )


@register(
    "stat-two-sample-t-test",
    domain=DOMAIN,
    level="core",
    category="inference",
    name="Two-Sample t-Test",
    description="Compares two independent means using Welch or pooled-variance t-test.",
    fields=[
        ToolField("group_a", "Group A", "text", required=True, default="12, 14, 13, 15, 16"),
        ToolField("group_b", "Group B", "text", required=True, default="11, 12, 13, 12, 14"),
        ToolField("equal_var", "Pooled variance", "boolean", default=False),
        ToolField("alternative", "Alternative", "select", default="two-sided", options=[{"value": "two-sided", "label": "Two-sided"}, {"value": "greater", "label": "Greater"}, {"value": "less", "label": "Less"}]),
    ],
)
def two_sample_t_test(data: dict) -> dict:
    a = np.array(numbers_input(data, "group_a", min_items=2))
    b = np.array(numbers_input(data, "group_b", min_items=2))
    equal_var = boolean(data, "equal_var", default=False)
    alternative = choose(data.get("alternative"), ["two-sided", "greater", "less"], label="Alternative", default="two-sided")
    t_stat, p_value = sps.ttest_ind(a, b, equal_var=equal_var, alternative=alternative)
    return result(
        f"Mean difference {fmt(float(np.mean(a) - np.mean(b)))}, t = {fmt(float(t_stat), 4)}, p = {fmt(float(p_value), 6)}.",
        formula="t = (x̄₁ − x̄₂)/√(s₁²/n₁ + s₂²/n₂)" if not equal_var else "Pooled-variance t-test",
        data={"t": float(t_stat), "p_value": float(p_value), "mean_a": float(np.mean(a)), "mean_b": float(np.mean(b))},
    )


@register(
    "stat-chi-square-test",
    domain=DOMAIN,
    level="core",
    category="inference",
    name="Chi-Square Test",
    description="Runs a chi-square goodness-of-fit or independence test on an observed table.",
    fields=[
        ToolField("observed", "Observed counts", "text", required=True, rows=5, default="30, 20; 20, 30", description="Rows separated by semicolons, counts by commas."),
        ToolField("expected", "Expected counts (optional)", "text", rows=5),
        ToolField("test", "Test", "select", default="independence", options=[{"value": "independence", "label": "Independence"}, {"value": "goodness", "label": "Goodness of fit"}]),
    ],
)
def chi_square_test(data: dict) -> dict:
    rows = []
    for row in text_input(data, "observed", required=True).split(";"):
        if row.strip():
            rows.append([float(x) for x in re.split(r"[,\s]+", row.strip()) if x])
    if not rows or any(len(row) != len(rows[0]) for row in rows):
        raise ToolInputError("Observed counts must form a rectangular table.")
    observed = np.array(rows)
    test = choose(data.get("test"), ["independence", "goodness"], label="Test", default="independence")
    expected_raw = text_input(data, "expected", allow_empty=True)
    if expected_raw:
        expected_rows = []
        for row in expected_raw.split(";"):
            if row.strip():
                expected_rows.append([float(x) for x in re.split(r"[,\s]+", row.strip()) if x])
        expected = np.array(expected_rows)
        require(expected.shape == observed.shape, "Expected counts must match the observed table shape.")
        chi2 = float(np.sum((observed - expected) ** 2 / expected))
        df = (observed.shape[0] - 1) * (observed.shape[1] - 1) if test == "independence" else observed.size - 1
        p_value = float(sps.chi2.sf(chi2, df))
    elif test == "independence":
        chi2, p_value, df, expected = sps.chi2_contingency(observed)
        chi2, p_value, df = float(chi2), float(p_value), int(df)
    else:
        totals = observed.sum(axis=0).flatten()
        expected = np.tile(totals / totals.sum() * observed.sum(), (observed.shape[0], 1))
        chi2 = float(np.sum((observed - expected) ** 2 / expected))
        df = observed.size - 1
        p_value = float(sps.chi2.sf(chi2, df))
    return result(
        f"χ² = {fmt(chi2, 4)}, df = {df}, p = {fmt(p_value, 6)}.",
        formula="χ² = Σ((O−E)²/E)",
        data={"chi_square": chi2, "p_value": p_value, "df": df},
    )


@register(
    "stat-anova",
    domain=DOMAIN,
    level="advanced",
    category="inference",
    name="One-Way ANOVA",
    description="Compares three or more group means with an F statistic and effect size.",
    fields=[ToolField("groups", "Groups (separate with semicolons)", "text", required=True, rows=5, default="12,14,13,15; 11,13,12,12; 15,16,17,15")],
)
def anova(data: dict) -> dict:
    groups = _parse_groups(text_input(data, "groups", required=True))
    f_stat, p_value = sps.f_oneway(*groups)
    all_values = np.concatenate([np.array(g) for g in groups])
    grand_mean = np.mean(all_values)
    ss_between = sum(len(g) * (np.mean(g) - grand_mean) ** 2 for g in groups)
    ss_total = np.sum((all_values - grand_mean) ** 2)
    eta_squared = float(ss_between / ss_total) if ss_total > 0 else 0.0
    return result(
        f"F = {fmt(float(f_stat), 4)}, p = {fmt(float(p_value), 6)}, η² = {fmt(eta_squared, 4)}.",
        formula="F = MS_between / MS_within",
        table={"columns": ["Group", "n", "Mean", "SD"], "rows": [[i + 1, len(g), fmt(float(np.mean(g))), fmt(float(np.std(g, ddof=1)) if len(g) > 1 else 0)] for i, g in enumerate(groups)]},
        data={"f": float(f_stat), "p_value": float(p_value), "eta_squared": eta_squared},
    )


@register(
    "stat-linear-regression",
    domain=DOMAIN,
    level="advanced",
    category="regression",
    name="Linear Regression",
    description="Fits y = a + bx, reports R², slope significance, and optional predictions.",
    fields=[
        ToolField("x_values", "X values", "text", required=True, default="1,2,3,4,5,6"),
        ToolField("y_values", "Y values", "text", required=True, default="2.1,4.0,6.2,7.9,10.1,12.2"),
        ToolField("predict_x", "Predict at X (optional)", "number"),
    ],
    has_visualization=True,
)
def linear_regression(data: dict) -> dict:
    x = np.array(numbers_input(data, "x_values", min_items=2))
    y = np.array(numbers_input(data, "y_values", min_items=2))
    require(len(x) == len(y), "X and Y must have the same length.")
    model = _regression(x, y)
    predicted = None
    if data.get("predict_x") not in (None, ""):
        predict_x = number(data, "predict_x")
        predicted = model["intercept"] + model["slope"] * predict_x
    return result(
        f"{model['equation']}; R² = {fmt(model['r_squared'], 4)}.",
        formula="b = Σ(x−x̄)(y−ȳ)/Σ(x−x̄)²; a = ȳ − b·x̄",
        table={
            "columns": ["Term", "Estimate"],
            "rows": [
                ["Intercept", fmt(model["intercept"])],
                ["Slope", fmt(model["slope"])],
                ["R²", fmt(model["r_squared"], 4)],
                ["Slope p-value", fmt(model["p_value"], 6) if model["p_value"] == model["p_value"] else "—"],
                ["Prediction", fmt(predicted) if predicted is not None else "—"],
            ],
        },
        data={"intercept": model["intercept"], "slope": model["slope"], "r_squared": model["r_squared"], "prediction": predicted},
        visualization={"type": "scatter", "series": [{"name": "Data", "x": x.tolist(), "y": y.tolist()}, {"name": "Fit", "x": [float(np.min(x)), float(np.max(x))], "y": [float(model["intercept"] + model["slope"] * np.min(x)), float(model["intercept"] + model["slope"] * np.max(x))]}]},
    )


def _csv_matrix(raw: str) -> tuple[list[str], np.ndarray]:
    reader = csv.reader(StringIO(raw.strip()))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if len(rows) < 3:
        raise ToolInputError("Provide a header row and at least two data rows.")
    headers = [cell.strip() for cell in rows[0]]
    data_rows = []
    for row in rows[1:]:
        try:
            data_rows.append([float(cell) for cell in row])
        except ValueError as exc:
            raise ToolInputError("All data cells must be numeric.") from exc
    return headers, np.array(data_rows)


@register(
    "stat-multiple-regression",
    domain=DOMAIN,
    level="advanced",
    category="regression",
    name="Multiple Regression",
    description="Fits a least-squares multiple regression from CSV data and reports coefficients and R².",
    fields=[
        ToolField("csv_text", "CSV data", "dataset", required=True, rows=12, default="hours,sleep,score\n2,8,65\n4,7,75\n6,6,82\n8,5,90\n3,8,70\n5,7,80"),
        ToolField("target", "Target column", "text", required=True, default="score"),
    ],
)
def multiple_regression(data: dict) -> dict:
    headers, matrix = _csv_matrix(text_input(data, "csv_text", required=True))
    target = text_input(data, "target", required=True)
    if target not in headers:
        raise ToolInputError(f"Target column '{target}' was not found.")
    target_index = headers.index(target)
    features = [i for i in range(len(headers)) if i != target_index]
    if not features:
        raise ToolInputError("Provide at least one predictor column.")
    x = matrix[:, features]
    y = matrix[:, target_index]
    design = np.column_stack([np.ones(len(x)), x])
    coefficients, *_ = np.linalg.lstsq(design, y, rcond=None)
    predictions = design @ coefficients
    ss_res = float(np.sum((y - predictions) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
    rows = [["Intercept", fmt(float(coefficients[0]))]]
    rows.extend([[headers[i], fmt(float(coefficients[j + 1]))] for j, i in enumerate(features)])
    return result(
        f"R² = {fmt(r_squared, 4)} with {len(features)} predictor(s).",
        formula="β = (XᵀX)⁻¹Xᵀy",
        table={"columns": ["Term", "Coefficient"], "rows": rows},
        data={"coefficients": coefficients.tolist(), "r_squared": r_squared, "features": [headers[i] for i in features]},
    )


@register(
    "stat-logistic-regression",
    domain=DOMAIN,
    level="advanced",
    category="regression",
    name="Logistic Regression",
    description="Fits a binary logistic regression with gradient descent and reports odds ratios.",
    fields=[
        ToolField("csv_text", "CSV data (x1,x2,...,y)", "dataset", required=True, rows=12, default="hours,passed\n1,0\n2,0\n3,0\n4,1\n5,1\n6,1\n7,1\n8,1"),
        ToolField("target", "Binary target column", "text", required=True, default="passed"),
        ToolField("learning_rate", "Learning rate", "number", default=0.1, min=1e-6, max=1),
        ToolField("iterations", "Iterations", "number", default=2000, min=10, max=50000),
    ],
)
def logistic_regression(data: dict) -> dict:
    headers, matrix = _csv_matrix(text_input(data, "csv_text", required=True))
    target = text_input(data, "target", required=True)
    if target not in headers:
        raise ToolInputError(f"Target column '{target}' was not found.")
    target_index = headers.index(target)
    features = [i for i in range(len(headers)) if i != target_index]
    x = matrix[:, features]
    y = matrix[:, target_index]
    if not set(np.unique(y)).issubset({0.0, 1.0}):
        raise ToolInputError("Logistic regression requires a 0/1 target.")
    x = (x - x.mean(axis=0)) / np.where(x.std(axis=0) == 0, 1, x.std(axis=0))
    design = np.column_stack([np.ones(len(x)), x])
    weights = np.zeros(design.shape[1])
    learning_rate = number(data, "learning_rate", default=0.1, min_value=1e-6, max_value=1)
    iterations = integer(data, "iterations", default=2000, min_value=10, max_value=50000)
    for _ in range(iterations):
        probabilities = 1 / (1 + np.exp(-np.clip(design @ weights, -500, 500)))
        gradient = design.T @ (probabilities - y) / len(y)
        weights -= learning_rate * gradient
    probabilities = 1 / (1 + np.exp(-np.clip(design @ weights, -500, 500)))
    accuracy = float(np.mean((probabilities >= 0.5) == y))
    rows = [["Intercept", fmt(float(weights[0])), fmt(float(np.exp(weights[0])), 4)]]
    rows.extend([[headers[i], fmt(float(weights[j + 1])), fmt(float(np.exp(weights[j + 1])), 4)] for j, i in enumerate(features)])
    return result(
        f"Training accuracy {pct(accuracy, 2)} after {iterations} iterations.",
        formula="P(y=1) = 1/(1+e^−(β₀+βx))",
        table={"columns": ["Term", "Coefficient", "Odds ratio"], "rows": rows},
        data={"coefficients": weights.tolist(), "accuracy": accuracy},
        assumptions=["Features are standardized before fitting; accuracy is in-sample."],
    )


@register(
    "stat-bootstrap-ci",
    domain=DOMAIN,
    level="advanced",
    category="resampling",
    name="Bootstrap Confidence Interval",
    description="Builds a seeded bootstrap confidence interval for a mean or median.",
    fields=[
        ToolField("values", "Values", "text", required=True, default="12, 14, 13, 15, 16, 14, 13, 15"),
        ToolField("statistic", "Statistic", "select", default="mean", options=[{"value": "mean", "label": "Mean"}, {"value": "median", "label": "Median"}]),
        ToolField("resamples", "Resamples", "number", default=2000, min=100, max=20000),
        ToolField("confidence", "Confidence", "number", default=0.95, min=0.01, max=0.999),
        ToolField("seed", "Seed", "number", default=42),
    ],
)
def bootstrap_ci(data: dict) -> dict:
    values = np.array(_values(data))
    statistic = choose(data.get("statistic"), ["mean", "median"], label="Statistic", default="mean")
    resamples = integer(data, "resamples", default=2000, min_value=100, max_value=20000)
    confidence = _confidence(data)
    seed = integer(data, "seed", default=42)
    rng = np.random.default_rng(seed)
    samples = rng.choice(values, size=(resamples, len(values)), replace=True)
    estimates = np.mean(samples, axis=1) if statistic == "mean" else np.median(samples, axis=1)
    lower, upper = np.percentile(estimates, [100 * (1 - confidence) / 2, 100 * (1 + confidence) / 2])
    observed = float(np.mean(values) if statistic == "mean" else np.median(values))
    return result(
        f"{statistic.title()} {fmt(observed)}; {pct(confidence, 1)} bootstrap CI [{fmt(float(lower))}, {fmt(float(upper))}].",
        formula="Percentile bootstrap interval",
        data={"observed": observed, "lower": float(lower), "upper": float(upper), "resamples": resamples},
        visualization={"type": "histogram", "series": [{"name": "Bootstrap", "values": estimates[:1000].tolist()}]},
    )


@register(
    "stat-permutation-test",
    domain=DOMAIN,
    level="advanced",
    category="resampling",
    name="Permutation Test",
    description="Runs a seeded permutation test for a difference in means without normality assumptions.",
    fields=[
        ToolField("group_a", "Group A", "text", required=True, default="12,14,13,15,16"),
        ToolField("group_b", "Group B", "text", required=True, default="11,12,13,12,14"),
        ToolField("permutations", "Permutations", "number", default=5000, min=100, max=50000),
        ToolField("seed", "Seed", "number", default=42),
    ],
)
def permutation_test(data: dict) -> dict:
    a = np.array(numbers_input(data, "group_a", min_items=2))
    b = np.array(numbers_input(data, "group_b", min_items=2))
    permutations = integer(data, "permutations", default=5000, min_value=100, max_value=50000)
    seed = integer(data, "seed", default=42)
    observed = float(np.mean(a) - np.mean(b))
    combined = np.concatenate([a, b])
    rng = np.random.default_rng(seed)
    count = 0
    for _ in range(permutations):
        rng.shuffle(combined)
        difference = float(np.mean(combined[: len(a)]) - np.mean(combined[len(a):]))
        if abs(difference) >= abs(observed):
            count += 1
    p_value = (count + 1) / (permutations + 1)
    return result(
        f"Observed difference {fmt(observed)}; permutation p = {fmt(p_value, 6)}.",
        formula="p = (# |permuted difference| ≥ |observed| + 1)/(B + 1)",
        data={"observed_difference": observed, "p_value": p_value, "permutations": permutations},
    )


@register(
    "stat-mann-whitney",
    domain=DOMAIN,
    level="advanced",
    category="nonparametric",
    name="Mann-Whitney U Test",
    description="Compares two independent samples with a rank-based Mann-Whitney U test.",
    fields=[
        ToolField("group_a", "Group A", "text", required=True, default="12,14,13,15,16"),
        ToolField("group_b", "Group B", "text", required=True, default="11,12,13,12,14"),
        ToolField("alternative", "Alternative", "select", default="two-sided", options=[{"value": "two-sided", "label": "Two-sided"}, {"value": "greater", "label": "Greater"}, {"value": "less", "label": "Less"}]),
    ],
)
def mann_whitney(data: dict) -> dict:
    a = numbers_input(data, "group_a", min_items=2)
    b = numbers_input(data, "group_b", min_items=2)
    alternative = choose(data.get("alternative"), ["two-sided", "greater", "less"], label="Alternative", default="two-sided")
    statistic, p_value = sps.mannwhitneyu(a, b, alternative=alternative)
    return result(
        f"U = {fmt(float(statistic), 4)}, p = {fmt(float(p_value), 6)}.",
        formula="U compares rank sums between two independent samples.",
        data={"u": float(statistic), "p_value": float(p_value)},
    )


@register(
    "stat-wilcoxon",
    domain=DOMAIN,
    level="advanced",
    category="nonparametric",
    name="Wilcoxon Signed-Rank Test",
    description="Tests paired differences with the Wilcoxon signed-rank test.",
    fields=[
        ToolField("before", "Before", "text", required=True, default="12,14,13,15,16"),
        ToolField("after", "After", "text", required=True, default="14,15,15,17,18"),
        ToolField("alternative", "Alternative", "select", default="two-sided", options=[{"value": "two-sided", "label": "Two-sided"}, {"value": "greater", "label": "Greater"}, {"value": "less", "label": "Less"}]),
    ],
)
def wilcoxon(data: dict) -> dict:
    before = np.array(numbers_input(data, "before", min_items=2))
    after = np.array(numbers_input(data, "after", min_items=2))
    require(len(before) == len(after), "Paired samples must have the same length.")
    alternative = choose(data.get("alternative"), ["two-sided", "greater", "less"], label="Alternative", default="two-sided")
    statistic, p_value = sps.wilcoxon(before, after, alternative=alternative)
    return result(
        f"W = {fmt(float(statistic), 4)}, p = {fmt(float(p_value), 6)}.",
        data={"statistic": float(statistic), "p_value": float(p_value), "median_difference": float(np.median(after - before))},
    )


@register(
    "stat-kruskal-wallis",
    domain=DOMAIN,
    level="advanced",
    category="nonparametric",
    name="Kruskal-Wallis Test",
    description="Compares three or more groups with a rank-based Kruskal-Wallis test.",
    fields=[ToolField("groups", "Groups (semicolon separated)", "text", required=True, rows=5, default="12,14,13,15; 11,13,12,12; 15,16,17,15")],
)
def kruskal_wallis(data: dict) -> dict:
    groups = _parse_groups(text_input(data, "groups", required=True))
    statistic, p_value = sps.kruskal(*groups)
    return result(
        f"H = {fmt(float(statistic), 4)}, p = {fmt(float(p_value), 6)}.",
        data={"h": float(statistic), "p_value": float(p_value), "groups": len(groups)},
    )


@register(
    "stat-proportion-test",
    domain=DOMAIN,
    level="advanced",
    category="inference",
    name="One-Proportion z-Test",
    description="Tests an observed proportion against a hypothesized proportion.",
    fields=[
        ToolField("successes", "Successes", "number", required=True, default=45, min=0),
        ToolField("trials", "Trials", "number", required=True, default=100, min=1),
        ToolField("p0", "Hypothesized p₀", "number", required=True, default=0.5, min=1e-9, max=1),
        ToolField("alternative", "Alternative", "select", default="two-sided", options=[{"value": "two-sided", "label": "Two-sided"}, {"value": "greater", "label": "Greater"}, {"value": "less", "label": "Less"}]),
    ],
)
def proportion_test(data: dict) -> dict:
    successes = integer(data, "successes", required=True, min_value=0)
    trials = integer(data, "trials", required=True, min_value=1)
    p0 = number(data, "p0", required=True, min_value=1e-9, max_value=1)
    require(successes <= trials, "Successes cannot exceed trials.")
    alternative = choose(data.get("alternative"), ["two-sided", "greater", "less"], label="Alternative", default="two-sided")
    p_hat = successes / trials
    z = (p_hat - p0) / math.sqrt(p0 * (1 - p0) / trials)
    if alternative == "greater":
        p_value = float(sps.norm.sf(z))
    elif alternative == "less":
        p_value = float(sps.norm.cdf(z))
    else:
        p_value = float(2 * sps.norm.sf(abs(z)))
    return result(
        f"p̂ = {fmt(p_hat, 4)}, z = {fmt(z, 4)}, p = {fmt(p_value, 6)}.",
        formula="z = (p̂ − p₀)/√(p₀(1−p₀)/n)",
        data={"p_hat": p_hat, "z": float(z), "p_value": p_value},
    )


@register(
    "stat-bayesian-update",
    domain=DOMAIN,
    level="expert",
    category="bayesian",
    name="Bayesian Beta-Binomial Update",
    description="Updates a Beta prior with binomial data and reports posterior mean and credible interval.",
    fields=[
        ToolField("successes", "Successes", "number", default=7, min=0),
        ToolField("trials", "Trials", "number", default=10, min=1),
        ToolField("prior_alpha", "Prior α", "number", default=1, min=1e-6),
        ToolField("prior_beta", "Prior β", "number", default=1, min=1e-6),
        ToolField("credible", "Credible level", "number", default=0.95, min=0.01, max=0.999),
    ],
)
def bayesian_update(data: dict) -> dict:
    successes = integer(data, "successes", default=7, min_value=0)
    trials = integer(data, "trials", default=10, min_value=1)
    require(successes <= trials, "Successes cannot exceed trials.")
    alpha = number(data, "prior_alpha", default=1, min_value=1e-6)
    beta = number(data, "prior_beta", default=1, min_value=1e-6)
    level = number(data, "credible", default=0.95, min_value=0.01, max_value=0.999)
    posterior_alpha = alpha + successes
    posterior_beta = beta + trials - successes
    mean = posterior_alpha / (posterior_alpha + posterior_beta)
    lower, upper = sps.beta.ppf([(1 - level) / 2, (1 + level) / 2], posterior_alpha, posterior_beta)
    return result(
        f"Posterior Beta({fmt(posterior_alpha, 2)}, {fmt(posterior_beta, 2)}); mean {fmt(mean, 4)}; {pct(level, 1)} credible [{fmt(float(lower), 4)}, {fmt(float(upper), 4)}].",
        formula="Beta(α + successes, β + failures)",
        data={"posterior_alpha": posterior_alpha, "posterior_beta": posterior_beta, "mean": mean, "lower": float(lower), "upper": float(upper)},
    )


@register(
    "stat-monte-carlo-pi",
    domain=DOMAIN,
    level="expert",
    category="simulation",
    name="Monte Carlo π",
    description="Estimates π by sampling points in a unit square and reports the standard error.",
    fields=[ToolField("samples", "Samples", "number", default=100000, min=100, max=5000000), ToolField("seed", "Seed", "number", default=42)],
)
def monte_carlo_pi(data: dict) -> dict:
    samples = integer(data, "samples", default=100000, min_value=100, max_value=5_000_000)
    seed = integer(data, "seed", default=42)
    rng = np.random.default_rng(seed)
    x = rng.random(samples)
    y = rng.random(samples)
    inside = int(np.sum(x * x + y * y <= 1))
    estimate = 4 * inside / samples
    stderr = 4 * math.sqrt((inside / samples) * (1 - inside / samples) / samples)
    error = abs(estimate - math.pi)
    return result(
        f"π ≈ {fmt(estimate, 6)} after {samples:,} samples (absolute error {fmt(error, 6)}).",
        formula="π ≈ 4 · (points inside quarter circle)/(total points)",
        data={"estimate": estimate, "standard_error": stderr, "absolute_error": error, "inside": inside},
    )


@register(
    "stat-markov-chain",
    domain=DOMAIN,
    level="expert",
    category="stochastic",
    name="Markov Chain Analyzer",
    description="Validates a transition matrix, evolves a distribution, and computes the stationary distribution.",
    fields=[
        ToolField("matrix", "Transition matrix", "text", required=True, rows=5, default="0.9,0.1; 0.2,0.8", description="Rows separated by semicolons."),
        ToolField("initial", "Initial distribution", "text", default="1,0"),
        ToolField("steps", "Steps", "number", default=5, min=0, max=1000),
    ],
    has_visualization=True,
)
def markov_chain(data: dict) -> dict:
    rows = text_input(data, "matrix", required=True)
    matrix = np.array([[float(x) for x in re.split(r"[,\s]+", row.strip()) if x] for row in rows.split(";") if row.strip()])
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ToolInputError("Transition matrix must be square.")
    if np.any(matrix < 0) or not np.allclose(matrix.sum(axis=1), 1, atol=1e-6):
        raise ToolInputError("Each transition-matrix row must be non-negative and sum to 1.")
    initial = np.array(numbers_input(data, "initial", min_items=matrix.shape[0], max_items=matrix.shape[0]))
    if not np.isclose(initial.sum(), 1):
        initial = initial / initial.sum()
    steps = integer(data, "steps", default=5, min_value=0, max_value=1000)
    distribution = initial.copy()
    history = [distribution.tolist()]
    for _ in range(steps):
        distribution = distribution @ matrix
        history.append(distribution.tolist())
    eigenvalues, eigenvectors = np.linalg.eig(matrix.T)
    index = int(np.argmin(np.abs(eigenvalues - 1)))
    stationary = np.real(eigenvectors[:, index])
    stationary = np.abs(stationary / stationary.sum())
    return result(
        f"Distribution after {steps} step(s): {', '.join(fmt(v, 4) for v in distribution)}.",
        table={"columns": [f"State {i + 1}" for i in range(len(stationary))], "rows": [["Stationary", *[fmt(v, 4) for v in stationary]]]},
        data={"stationary": stationary.tolist(), "history": history},
        visualization={"type": "line", "series": [{"name": f"State {i + 1}", "x": list(range(len(history))), "y": [state[i] for state in history]} for i in range(len(initial))]},
    )


@register(
    "stat-time-series-decomposition",
    domain=DOMAIN,
    level="expert",
    category="time-series",
    name="Time-Series Decomposition",
    description="Separates a series into centered moving-average trend, seasonal averages, and residuals.",
    fields=[
        ToolField("values", "Series values", "text", required=True, default="10,12,14,13,16,18,20,19,22,24,26,25"),
        ToolField("period", "Season length", "number", default=4, min=2, max=365),
    ],
    has_visualization=True,
)
def time_series_decomposition(data: dict) -> dict:
    values = np.array(_values(data, min_items=4))
    period = integer(data, "period", default=4, min_value=2, max_value=365)
    if len(values) < period * 2:
        raise ToolInputError("Provide at least two full periods.")
    if period % 2 == 0:
        weights = np.ones(period) / period
        trend = np.convolve(values, weights, mode="valid")
        pad = period // 2
        trend = np.concatenate([[np.nan] * pad, trend, [np.nan] * (len(values) - len(trend) - pad)])
    else:
        trend = np.convolve(values, np.ones(period) / period, mode="same")
        trend[: period // 2] = np.nan
        trend[-(period // 2):] = np.nan
    detrended = values - trend
    seasonal = np.zeros(period)
    for i in range(period):
        seasonal[i] = np.nanmean(detrended[i::period])
    seasonal = seasonal - seasonal.mean()
    residual = values - trend - np.resize(seasonal, len(values))
    return result(
        f"Decomposed {len(values)} observations with period {period}.",
        formula="y_t = trend_t + seasonal_t + residual_t",
        table={"columns": ["Index", "Value", "Trend", "Seasonal", "Residual"], "rows": [[i, fmt(float(values[i])), fmt(float(trend[i])) if not np.isnan(trend[i]) else "—", fmt(float(np.resize(seasonal, len(values))[i])), fmt(float(residual[i]))] for i in range(len(values))]},
        data={"seasonal": seasonal.tolist(), "trend": [None if np.isnan(v) else float(v) for v in trend]},
        visualization={"type": "line", "series": [{"name": "Observed", "x": list(range(len(values))), "y": values.tolist()}, {"name": "Trend", "x": list(range(len(values))), "y": [None if np.isnan(v) else float(v) for v in trend]}]},
    )


@register(
    "stat-ar1-forecast",
    domain=DOMAIN,
    level="expert",
    category="time-series",
    name="AR(1) Forecast",
    description="Fits a first-order autoregressive model and forecasts future values with a confidence band.",
    fields=[
        ToolField("values", "Series values", "text", required=True, default="10,11,13,12,14,15,17,16,18,20"),
        ToolField("steps", "Forecast steps", "number", default=3, min=1, max=100),
    ],
    has_visualization=True,
)
def ar1_forecast(data: dict) -> dict:
    values = np.array(_values(data, min_items=4))
    steps = integer(data, "steps", default=3, min_value=1, max_value=100)
    x = values[:-1]
    y = values[1:]
    design = np.column_stack([np.ones_like(x), x])
    coefficients, *_ = np.linalg.lstsq(design, y, rcond=None)
    intercept, phi = float(coefficients[0]), float(coefficients[1])
    residuals = y - (intercept + phi * x)
    sigma = float(np.std(residuals, ddof=2)) if len(residuals) > 2 else 0.0
    forecast = []
    current = float(values[-1])
    for _ in range(steps):
        current = intercept + phi * current
        forecast.append(current)
    return result(
        f"AR(1): y_t = {fmt(intercept, 4)} + {fmt(phi, 4)}·y_(t−1); next value {fmt(forecast[0])}.",
        formula="y_t = c + φ·y_(t−1) + ε_t",
        data={"intercept": intercept, "phi": phi, "forecast": forecast, "residual_sd": sigma},
        warnings=["Forecasts assume the fitted AR(1) structure remains stable."],
        visualization={"type": "line", "series": [{"name": "Observed", "x": list(range(len(values))), "y": values.tolist()}, {"name": "Forecast", "x": list(range(len(values) - 1, len(values) + steps)), "y": [float(values[-1]), *forecast]}]},
    )


@register(
    "stat-kaplan-meier",
    domain=DOMAIN,
    level="expert",
    category="survival",
    name="Kaplan-Meier Survival",
    description="Computes a Kaplan-Meier survival curve from event times and censoring indicators.",
    fields=[
        ToolField("times", "Times", "text", required=True, default="2,3,5,6,8,10"),
        ToolField("events", "Event indicators (1=event, 0=censored)", "text", required=True, default="1,1,0,1,1,0"),
    ],
    has_visualization=True,
)
def kaplan_meier(data: dict) -> dict:
    times = _values(data, "times")
    events = numbers_input(data, "events", min_items=2)
    require(len(times) == len(events), "Times and event indicators must have the same length.")
    order = np.argsort(times)
    times = np.array(times)[order]
    events = np.array(events)[order]
    unique_times = sorted(set(times.tolist()))
    survival = 1.0
    rows = [[0.0, 1.0, 1.0, ""]]
    for time in unique_times:
        at_risk = int(np.sum(times >= time))
        observed = int(np.sum((times == time) & (events == 1)))
        if observed and at_risk:
            survival *= 1 - observed / at_risk
        rows.append([float(time), survival, float(at_risk), f"{observed}/{at_risk}"])
    return result(
        f"Median survival: {next((row[0] for row in rows if row[1] <= 0.5), 'not reached')}",
        formula="S(t) = Π(1 − d_i/n_i)",
        table={"columns": ["Time", "S(t)", "At risk", "Events/risk"], "rows": rows},
        data={"curve": rows},
        visualization={"type": "line", "series": [{"name": "Survival", "x": [row[0] for row in rows], "y": [row[1] for row in rows]}]},
    )


@register(
    "stat-power-analysis",
    domain=DOMAIN,
    level="expert",
    category="design",
    name="Power Analysis",
    description="Computes two-sample t-test power or the sample size needed for a target power.",
    fields=[
        ToolField("effect_size", "Effect size (Cohen's d)", "number", default=0.5, min=1e-6, max=10),
        ToolField("alpha", "Alpha", "number", default=0.05, min=1e-6, max=0.5),
        ToolField("power", "Target power", "number", default=0.8, min=0.01, max=0.999),
        ToolField("sample_size", "Sample size per group (optional)", "number", min=2),
    ],
)
def power_analysis(data: dict) -> dict:
    effect = number(data, "effect_size", default=0.5, min_value=1e-6, max_value=10)
    alpha = number(data, "alpha", default=0.05, min_value=1e-6, max_value=0.5)
    target_power = number(data, "power", default=0.8, min_value=0.01, max_value=0.999)
    n = data.get("sample_size")
    if n not in (None, ""):
        sample_size = integer(data, "sample_size", min_value=2)
        from scipy.stats import nct
        df = 2 * sample_size - 2
        critical = sps.t.ppf(1 - alpha / 2, df)
        noncentrality = effect * math.sqrt(sample_size / 2)
        achieved = float(1 - nct.cdf(critical, df, noncentrality))
        return result(
            f"Power with n={sample_size} per group: {pct(achieved, 2)}.",
            formula="Two-sample t-test power via the noncentral t distribution",
            data={"sample_size": sample_size, "power": achieved},
        )
    z_alpha = float(sps.norm.ppf(1 - alpha / 2))
    z_beta = float(sps.norm.ppf(target_power))
    required = math.ceil(2 * ((z_alpha + z_beta) / effect) ** 2)
    return result(
        f"Required sample size: {required} per group for {pct(target_power, 0)} power.",
        formula="n ≈ 2((z_α/2 + z_β)/d)²",
        data={"sample_size_per_group": required},
    )


@register(
    "stat-meta-analysis",
    domain=DOMAIN,
    level="expert",
    category="synthesis",
    name="Fixed-Effects Meta-Analysis",
    description="Pools study effect sizes by inverse variance and reports heterogeneity (I²).",
    fields=[
        ToolField("effects", "Study effects", "text", required=True, default="0.2, 0.5, 0.1, 0.4"),
        ToolField("standard_errors", "Standard errors", "text", required=True, default="0.1, 0.15, 0.08, 0.12"),
    ],
    has_visualization=True,
)
def meta_analysis(data: dict) -> dict:
    effects = np.array(numbers_input(data, "effects", min_items=2))
    errors = np.array(numbers_input(data, "standard_errors", min_items=2))
    require(len(effects) == len(errors), "Effects and standard errors must have the same length.")
    require(bool(np.all(errors > 0)), "Standard errors must be positive.")
    weights = 1 / errors ** 2
    pooled = float(np.sum(weights * effects) / np.sum(weights))
    pooled_se = float(math.sqrt(1 / np.sum(weights)))
    q = float(np.sum(weights * (effects - pooled) ** 2))
    df = len(effects) - 1
    i_squared = max(0.0, (q - df) / q) if q > 0 else 0.0
    z = pooled / pooled_se
    p_value = float(2 * sps.norm.sf(abs(z)))
    return result(
        f"Pooled effect {fmt(pooled, 4)} (SE {fmt(pooled_se, 4)}, p {fmt(p_value, 6)}); I² {pct(i_squared, 1)}.",
        formula="Fixed effect = Σw_iθ_i/Σw_i, w_i = 1/SE_i²",
        data={"pooled": pooled, "standard_error": pooled_se, "p_value": p_value, "i_squared": i_squared, "q": q},
        table={"columns": ["Study", "Effect", "SE", "Weight"], "rows": [[i + 1, fmt(float(effects[i])), fmt(float(errors[i])), fmt(float(weights[i] / weights.sum()), 3)] for i in range(len(effects))]},
    )


@register(
    "stat-ab-test-analyzer",
    domain=DOMAIN,
    level="expert",
    category="inference",
    name="A/B Test Analyzer",
    description="Compares two conversion rates with a two-proportion z-test, confidence interval, and lift.",
    fields=[
        ToolField("visitors_a", "Visitors A", "number", required=True, default=1000, min=1),
        ToolField("conversions_a", "Conversions A", "number", required=True, default=120, min=0),
        ToolField("visitors_b", "Visitors B", "number", required=True, default=1000, min=1),
        ToolField("conversions_b", "Conversions B", "number", required=True, default=150, min=0),
        ToolField("confidence", "Confidence", "number", default=0.95, min=0.01, max=0.999),
    ],
)
def ab_test_analyzer(data: dict) -> dict:
    visitors_a = integer(data, "visitors_a", required=True, min_value=1)
    conversions_a = integer(data, "conversions_a", required=True, min_value=0)
    visitors_b = integer(data, "visitors_b", required=True, min_value=1)
    conversions_b = integer(data, "conversions_b", required=True, min_value=0)
    require(conversions_a <= visitors_a and conversions_b <= visitors_b, "Conversions cannot exceed visitors.")
    confidence = _confidence(data)
    pa, pb = conversions_a / visitors_a, conversions_b / visitors_b
    pooled = (conversions_a + conversions_b) / (visitors_a + visitors_b)
    se = math.sqrt(pooled * (1 - pooled) * (1 / visitors_a + 1 / visitors_b))
    if se == 0:
        raise ToolInputError("Both groups have identical conversion behavior; the test is undefined.")
    z = (pb - pa) / se
    p_value = float(2 * sps.norm.sf(abs(z)))
    lift = (pb - pa) / pa if pa > 0 else float("inf")
    diff_se = math.sqrt(pa * (1 - pa) / visitors_a + pb * (1 - pb) / visitors_b)
    critical = float(sps.norm.ppf(1 - (1 - confidence) / 2))
    return result(
        f"A {pct(pa)} vs B {pct(pb)}; lift {pct(lift)}; z={fmt(z, 4)}, p={fmt(p_value, 6)}.",
        formula="z = (p_B − p_A)/√(p̂(1−p̂)(1/n_A + 1/n_B))",
        table={"columns": ["Group", "Visitors", "Conversions", "Rate"], "rows": [["A", visitors_a, conversions_a, pct(pa)], ["B", visitors_b, conversions_b, pct(pb)]]},
        data={"rate_a": pa, "rate_b": pb, "lift": lift, "z": float(z), "p_value": p_value, "ci": [pb - pa - critical * diff_se, pb - pa + critical * diff_se]},
    )


@register(
    "stat-problem-solver",
    domain=DOMAIN,
    level="expert",
    category="workflow",
    name="Statistics Problem Solver",
    description="Walks through a descriptive, confidence-interval, or hypothesis-test problem step by step.",
    fields=[
        ToolField("problem", "Problem type", "select", required=True, default="descriptive", options=[
            {"value": "descriptive", "label": "Descriptive statistics"},
            {"value": "ci", "label": "Confidence interval"},
            {"value": "test", "label": "One-sample t-test"},
        ]),
        ToolField("values", "Sample values", "text", required=True, default="12, 14, 13, 15, 16, 14, 13, 15"),
        ToolField("mu0", "Hypothesized mean (for test)", "number", default=14),
        ToolField("confidence", "Confidence", "number", default=0.95, min=0.01, max=0.999),
    ],
)
def statistics_problem_solver(data: dict) -> dict:
    problem = choose(data.get("problem"), ["descriptive", "ci", "test"], label="Problem type", default="descriptive")
    values = np.array(_values(data))
    mean = float(np.mean(values))
    sd = float(np.std(values, ddof=1)) if len(values) > 1 else 0.0
    n = len(values)
    if problem == "descriptive":
        output = descriptive(data)
        output["steps"] = [
            f"1. Count the observations: n = {n}.",
            f"2. Sum the values and divide by n: mean = {fmt(mean)}.",
            f"3. Compute deviations from the mean and square them.",
            f"4. Sample variance = Σ(x−x̄)²/(n−1) = {fmt(sd ** 2)}.",
            f"5. Standard deviation = {fmt(sd)}.",
        ]
        return output
    if problem == "ci":
        confidence = _confidence(data)
        critical = float(sps.t.ppf(1 - (1 - confidence) / 2, df=n - 1))
        margin = critical * sd / math.sqrt(n)
        return result(
            f"{pct(confidence, 1)} CI for μ: [{fmt(mean - margin)}, {fmt(mean + margin)}].",
            steps=[
                f"1. Sample mean x̄ = {fmt(mean)}; sample SD s = {fmt(sd)}; n = {n}.",
                f"2. Degrees of freedom = n − 1 = {n - 1}.",
                f"3. Critical t* = {fmt(critical, 4)}.",
                f"4. Standard error = s/√n = {fmt(sd / math.sqrt(n))}.",
                f"5. Margin = t* · SE = {fmt(margin)}.",
                f"6. Interval = x̄ ± margin = [{fmt(mean - margin)}, {fmt(mean + margin)}].",
            ],
            formula="x̄ ± t* · s/√n",
            data={"mean": mean, "lower": mean - margin, "upper": mean + margin, "margin": margin},
        )
    mu0 = number(data, "mu0", default=14)
    t_stat, p_value = sps.ttest_1samp(values, mu0)
    return result(
        f"t = {fmt(float(t_stat), 4)}, p = {fmt(float(p_value), 6)} against μ₀ = {fmt(mu0)}.",
        steps=[
            f"1. State H₀: μ = {fmt(mu0)} and H₁: μ ≠ {fmt(mu0)}.",
            f"2. Sample mean x̄ = {fmt(mean)}, s = {fmt(sd)}, n = {n}.",
            f"3. Standard error = s/√n = {fmt(sd / math.sqrt(n))}.",
            f"4. t = (x̄ − μ₀)/SE = {fmt(float(t_stat), 4)}.",
            f"5. Degrees of freedom = {n - 1}; p-value = {fmt(float(p_value), 6)}.",
            "6. Compare p to the chosen alpha before rejecting H₀.",
        ],
        formula="t = (x̄ − μ₀)/(s/√n)",
        data={"t": float(t_stat), "p_value": float(p_value)},
    )
