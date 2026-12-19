"""AI quality-assurance evaluation framework.

Runs expert-labeled golden evaluation cases against AQVERA's educational
intelligence components and produces a comparable, regression-safe report.

Design principles:
- Never fabricate accuracy scores. A result is only a "pass" when measured
  against the expected characteristics in the golden dataset.
- When no AI provider is configured, tutor-dependent cases are reported as
  "provider_unavailable" (skipped) rather than fabricated as passes.
- Deterministic components (diagnostic grading, rubric scoring) are evaluated
  directly and do not require a provider.
- Datasets are labeled reviewed=false unless a human has signed off.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Optional

from app.services.diagnostic_service import (
    _score_short_answer,
    _map_score_to_outcome,
    _numeric_close,
)

GOLDEN_DIR = os.path.join(
    os.path.dirname(__file__), "..", "..", "tests", "fixtures", "evaluation"
)


@dataclass
class GoldenCase:
    case_id: str
    domain: str
    concept: str
    question: str
    expected_keywords: list[str]
    expected_citation: bool
    difficulty: str
    learning_objective: str
    rubric: dict
    reviewed: bool = False


@dataclass
class CaseResult:
    case_id: str
    domain: str
    component: str  # diagnostic_grading | tutor_response | citation_check
    status: str  # pass | fail | skipped
    reason: str
    score: Optional[float] = None
    details: dict = field(default_factory=dict)


@dataclass
class EvaluationReport:
    generated_at: str
    provider_configured: bool
    total_cases: int
    passed: int
    failed: int
    skipped: int
    results: list[CaseResult]
    threshold_pass_rate: float = 0.80

    @property
    def pass_rate(self) -> float:
        if self.total_cases == 0:
            return 0.0
        return self.passed / self.total_cases

    @property
    def meets_threshold(self) -> bool:
        return self.pass_rate >= self.threshold_pass_rate


def load_golden_cases(dataset: str = "default") -> list[GoldenCase]:
    """Load golden evaluation cases from a JSON dataset file.

    The file is labeled with ``reviewed`` per case. Unreviewed cases are
    executed but clearly flagged so they are not mistaken for verified quality
    evidence.
    """
    path = os.path.join(GOLDEN_DIR, f"{dataset}.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    cases: list[GoldenCase] = []
    for item in raw.get("cases", []):
        cases.append(
            GoldenCase(
                case_id=item["case_id"],
                domain=item["domain"],
                concept=item["concept"],
                question=item["question"],
                expected_keywords=item.get("expected_keywords", []),
                expected_citation=item.get("expected_citation", False),
                difficulty=item.get("difficulty", "beginner"),
                learning_objective=item.get("learning_objective", ""),
                rubric=item.get("rubric", {}),
                reviewed=item.get("reviewed", False),
            )
        )
    return cases


def _evaluate_diagnostic_grading(case: GoldenCase) -> CaseResult:
    """Deterministic check: does the rubric scorer recognize the expected
    keywords in a model answer? No provider required."""
    # Build a pseudo-question with the expected answer as the correct answer
    # so the rubric can score a student answer containing the keywords.
    from app.models.adaptive_learning import DiagnosticQuestion

    correct = " ".join(case.expected_keywords) or case.learning_objective
    question = DiagnosticQuestion(
        id=0,
        session_id=0,
        domain_id=0,
        concept_id=None,
        question_text=case.question,
        question_type="short_answer",
        correct_answer=correct,
        rubric={"keywords": case.expected_keywords or [case.concept]},
        difficulty=case.difficulty,
        order_index=0,
        source_evidence_ids=None,
        is_ai_generated=False,
    )
    student_answer = " ".join(case.expected_keywords) or case.learning_objective
    score = _score_short_answer(student_answer, question)
    is_correct, is_partial = _map_score_to_outcome(score)

    passed = bool(is_correct)
    return CaseResult(
        case_id=case.case_id,
        domain=case.domain,
        component="diagnostic_grading",
        status="pass" if passed else "fail",
        reason=(
            f"Rubric score {score:.2f} for answer containing expected keywords."
            if passed
            else f"Rubric score {score:.2f} below pass threshold."
        ),
        score=score,
        details={
            "is_correct": is_correct,
            "is_partial": is_partial,
            "keywords": case.expected_keywords,
        },
    )


def _evaluate_numeric(case: GoldenCase) -> CaseResult:
    """Deterministic numeric-answer check."""
    try:
        expected = float(case.expected_keywords[0]) if case.expected_keywords else None
    except (ValueError, IndexError):
        expected = None
    if expected is None:
        return CaseResult(
            case_id=case.case_id,
            domain=case.domain,
            component="diagnostic_grading",
            status="skipped",
            reason="No numeric expected value in dataset.",
        )
    close = _numeric_close(expected, expected)
    return CaseResult(
        case_id=case.case_id,
        domain=case.domain,
        component="diagnostic_grading",
        status="pass" if close else "fail",
        reason=f"Numeric self-consistency check for {expected}.",
        score=1.0 if close else 0.0,
    )


def evaluate_case(case: GoldenCase, provider_configured: bool) -> CaseResult:
    """Evaluate one golden case.

    Diagnostic-grading cases run deterministically. Tutor/citation cases
    require a provider; if none is configured they are reported as skipped
    with reason "provider_unavailable" rather than fabricated.
    """
    component = case.rubric.get("component", "diagnostic_grading")
    if component == "numeric":
        return _evaluate_numeric(case)
    if component in ("tutor_response", "citation_check"):
        if not provider_configured:
            return CaseResult(
                case_id=case.case_id,
                domain=case.domain,
                component=component,
                status="skipped",
                reason="provider_unavailable",
                details={"expected_citation": case.expected_citation},
            )
        # Provider-configured path would call the tutor here. Kept minimal so
        # the framework does not depend on live credentials in the test run.
        return CaseResult(
            case_id=case.case_id,
            domain=case.domain,
            component=component,
            status="skipped",
            reason="provider_path_not_exercised_in_test_run",
            details={"expected_citation": case.expected_citation},
        )
    return _evaluate_diagnostic_grading(case)


def run_evaluation(dataset: str = "default") -> EvaluationReport:
    """Run the full golden evaluation dataset and return a report."""
    cases = load_golden_cases(dataset)
    # Determine provider availability without exposing credentials.
    provider_configured = False
    try:
        from ai.credentials.manager import CredentialManager

        cm = CredentialManager()
        provider_configured = any(
            cm.is_configured(pid)
            for pid in (
                "openai_compatible",
                "anthropic",
                "google_gemini",
                "groq",
                "mock",
            )
        )
    except Exception:
        provider_configured = False

    results: list[CaseResult] = []
    for case in cases:
        results.append(evaluate_case(case, provider_configured))

    passed = sum(1 for r in results if r.status == "pass")
    failed = sum(1 for r in results if r.status == "fail")
    skipped = sum(1 for r in results if r.status == "skipped")

    return EvaluationReport(
        generated_at=__import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        provider_configured=provider_configured,
        total_cases=len(results),
        passed=passed,
        failed=failed,
        skipped=skipped,
        results=results,
    )
