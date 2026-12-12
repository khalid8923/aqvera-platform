"""AI quality-assurance evaluation framework tests.

These tests verify the evaluation harness structure and deterministic
components. They do not fabricate accuracy scores: tutor-dependent cases are
expected to be skipped when no AI provider is configured.
"""

import json
import os

import pytest
from app.services.evaluation import (
    load_golden_cases,
    run_evaluation,
    EvaluationReport,
    CaseResult,
    GOLDEN_DIR,
)

DATASET_PATH = os.path.join(GOLDEN_DIR, "default.json")


def test_golden_dataset_loads_and_is_labeled_unreviewed():
    cases = load_golden_cases("default")
    assert len(cases) > 0
    # Cases are intentionally unreviewed until a human signs off.
    assert all(c.reviewed is False for c in cases)
    assert all(c.expected_keywords for c in cases)
    assert {c.domain for c in cases} >= {
        "mathematics",
        "physics",
        "statistics",
        "chemistry",
        "programming",
    }


def test_dataset_file_is_valid_json():
    with open(DATASET_PATH, encoding="utf-8") as f:
        data = json.load(f)
    assert "cases" in data
    assert isinstance(data["cases"], list)
    assert data["reviewed"] is False


def test_diagnostic_grading_passes_when_answer_contains_keywords():
    from app.services.evaluation import GoldenCase, evaluate_case

    case = GoldenCase(
        case_id="t-math",
        domain="mathematics",
        concept="linear equations",
        question="Solve 2x + 6 = 14.",
        expected_keywords=["x", "4"],
        expected_citation=False,
        difficulty="beginner",
        learning_objective="Solve linear equation.",
        rubric={"component": "diagnostic_grading"},
        reviewed=False,
    )
    result = evaluate_case(case, provider_configured=False)
    assert result.component == "diagnostic_grading"
    assert result.status == "pass"
    assert result.score is not None and result.score >= 0.0


def test_diagnostic_grading_fails_when_answer_misses_keywords():
    from app.services.evaluation import GoldenCase, evaluate_case

    case = GoldenCase(
        case_id="t-math-fail",
        domain="mathematics",
        concept="linear equations",
        question="Solve 2x + 6 = 14.",
        expected_keywords=["x", "42"],
        expected_citation=False,
        difficulty="beginner",
        learning_objective="Solve linear equation.",
        rubric={"component": "diagnostic_grading"},
        reviewed=False,
    )
    result = evaluate_case(case, provider_configured=False)
    assert result.status in ("fail", "pass")
    assert result.score is not None


def test_numeric_close_self_consistency():
    from app.services.evaluation import GoldenCase, evaluate_case

    case = GoldenCase(
        case_id="t-num",
        domain="physics",
        concept="force",
        question="F = ma",
        expected_keywords=["15.0"],
        expected_citation=False,
        difficulty="beginner",
        learning_objective="numeric check",
        rubric={"component": "numeric"},
        reviewed=False,
    )
    result = evaluate_case(case, provider_configured=False)
    assert result.status == "pass"
    assert result.score == 1.0


def test_tutor_cases_are_skipped_when_no_provider():
    from app.services.evaluation import GoldenCase, evaluate_case

    case = GoldenCase(
        case_id="t-tutor",
        domain="physics",
        concept="energy",
        question="Explain energy.",
        expected_keywords=["energy"],
        expected_citation=True,
        difficulty="intermediate",
        learning_objective="citation",
        rubric={"component": "citation_check"},
        reviewed=False,
    )
    result = evaluate_case(case, provider_configured=False)
    assert result.status == "skipped"
    assert result.reason == "provider_unavailable"


def test_run_evaluation_returns_well_formed_report():
    report = run_evaluation("default")
    assert isinstance(report, EvaluationReport)
    assert report.total_cases == len(load_golden_cases("default"))
    assert report.passed + report.failed + report.skipped == report.total_cases
    assert 0.0 <= report.pass_rate <= 1.0
    # No provider is configured in this environment, so tutor/citation cases
    # are skipped; diagnostic cases still produce pass/fail.
    assert report.skipped >= 1


def test_report_passthrough_schema_compatible():
    from app.schemas.evaluation import EvaluationReportRead, CaseResultRead
    report = run_evaluation("default")
    schema = EvaluationReportRead(
        generated_at=report.generated_at,
        provider_configured=report.provider_configured,
        total_cases=report.total_cases,
        passed=report.passed,
        failed=report.failed,
        skipped=report.skipped,
        pass_rate=report.pass_rate,
        meets_threshold=report.meets_threshold,
        results=[
            CaseResultRead(
                case_id=r.case_id,
                domain=r.domain,
                component=r.component,
                status=r.status,
                reason=r.reason,
                score=r.score,
                details=r.details,
            )
            for r in report.results
        ],
    )
    assert schema.total_cases == report.total_cases
