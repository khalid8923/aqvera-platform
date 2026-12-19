"""AI tutor endpoints: source-grounded Q&A via the ai/ orchestration layer.

Academic answers use verified academic evidence when a course lesson is linked
to the source registry. Uploaded student materials remain a separate, lower
trust evidence class. Quotations and page citations are audited against stored
text before an answer is persisted.
"""

from __future__ import annotations

import time
from types import SimpleNamespace
from typing import Optional
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from pydantic import BaseModel

from app.core.deps import get_db_session, get_current_user
from app.models.course import User, Course
from app.models.chat import Conversation
from app.models.message import Message as DBMessage
from app.models.study import Topic, TopicMastery
from app.schemas.chat import MessageRead
from app.services import ai_accounting, ai_cache, chat as chat_service
from ai import Message as AIMessage
from ai.tutoring import Tutor, SourceReference as TutorSourceReference, TutorUnavailableError
from app.services.ai_runtime import get_runtime, pro_max_chat_model

# Programming context builder (TASK 04/40 pilot integration)
from ai.agents.programming.context_builder import ProgrammingContextBuilder
from ai.agents.programming.personalization import personalize_for_student
from ai.agents.programming.teaching_strategy import select_strategy, strategy_system_instruction
from ai.agents.programming.profiles import get_profile_for_feature
from ai.agents.programming.code_understanding_engine import CodeUnderstandingEngine
from ai.agents.programming.explanation_engine import ProgrammingExplanationEngine
from ai.agents.programming.practice_engine import (
    PracticeEngine,
    create_practice_engine,
    PracticeEngineResult,
)
from ai.agents.programming.assessment_engine import (
    AssessmentEngine,
    create_assessment_engine,
    AssessmentResult,
)
from app.tools.domains.programming.practice_contract import (
    PracticeProblem,
    PRACTICE_STATE_IN_PROGRESS,
    PRACTICE_STATE_COMPLETED,
    SUBMISSION_RESULT_CORRECT,
    SUBMISSION_RESULT_PARTIALLY_CORRECT,
    SUBMISSION_RESULT_INCORRECT,
    SUBMISSION_RESULT_INCOMPLETE,
    SUBMISSION_RESULT_PENDING_EXECUTION,
    HINT_LEVEL_DIRECTION,
    HINT_LEVEL_STRATEGY,
    HINT_LEVEL_SPECIFIC,
    HINT_LEVEL_IMPLEMENTATION,
    HINT_LEVEL_SOLUTION,
)
from app.tools.domains.programming.assessment_contract import (
    ProgrammingQuestion,
    ProgrammingAssessment,
    ProgrammingEvaluationResult,
)

# Load .env so os.getenv sees values defined there (local development).
load_dotenv()

router = APIRouter(prefix="/ai", tags=["ai"])

MAX_OUTPUT_TOKENS = 1024

# Legacy explanation-style mode values accepted for backward compatibility.
# ``standard`` is the default chat mode; ``pro_max`` is the deeper, evidence
# rich advanced mode. Legacy explanation styles are treated as standard depth.
_EXPLANATION_MODES = {
    "explain",
    "simplify",
    "step_by_step",
    "examples",
    "practice",
    "summary",
    "misconception",
    "socratic",
    "review",
    "problem",
}


def _runtime():
    """Return the centralized, provider-aware AI runtime.

    The runtime builds the provider registry from the credentials present in
    ``backend/.env`` (Gemini, Groq, NVIDIA NIM when configured, OpenRouter free
    models, Cloudflare when credentials are present). It enforces the zero-cost
    policy and returns ``configured: false`` when no live chat provider is
    available, so the frontend never presents a mock response as real AI.
    """
    return get_runtime()


def ai_configured() -> bool:
    return _runtime().configured


def primary_provider() -> Optional[str]:
    return _runtime().primary_provider


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class TutorAsk(BaseModel):
    conversation_id: int
    question: str = ""
    course_id: int | None = None
    lesson_id: int | None = None
    mode: str = "standard"
    material_ids: list[int] = []
    track_key: str | None = None
    feature_id: str | None = None


class TutorRegenerate(BaseModel):
    conversation_id: int
    message_id: int
    course_id: int | None = None
    lesson_id: int | None = None
    mode: str = "standard"
    track_key: str | None = None
    feature_id: str | None = None


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _get_conversation(db: Session, conversation_id: int, user_id: int) -> Conversation:
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.owner_id == user_id,
        )
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


def _history_before(
    db: Session,
    conversation_id: int,
    *,
    before_id: Optional[int] = None,
    drop_trailing_question: Optional[str] = None,
) -> list[DBMessage]:
    query = db.query(DBMessage).filter(DBMessage.conversation_id == conversation_id)
    if before_id is not None:
        query = query.filter(DBMessage.id < before_id)
    messages = query.order_by(DBMessage.id.asc()).all()
    if (
        drop_trailing_question is not None
        and messages
        and messages[-1].role == "user"
        and messages[-1].content.strip() == drop_trailing_question.strip()
    ):
        messages = messages[:-1]
    return messages


def _to_ai_history(messages: list[DBMessage]) -> list[AIMessage]:
    return [AIMessage(role=m.role, content=m.content) for m in messages]


def _student_context(db: Session, user: User, course_id: Optional[int], domain_key: Optional[str] = None) -> str:
    from app.services.student_context import build_tutor_context

    return build_tutor_context(
        db=db, user=user, course_id=course_id, domain_key=domain_key
    )


def _academic_refs_to_tutor(refs: list) -> list[TutorSourceReference]:
    return [
        TutorSourceReference(
            document_id=ref.source_key,
            document_title=ref.source_title,
            section=ref.section,
            page=ref.page,
            excerpt=ref.excerpt,
            citation_id=ref.citation_id,
            evidence_id=ref.evidence_id,
            chunk_id=ref.chunk_id,
            source_key=ref.source_key,
            version_id=ref.version_id,
            url=ref.url,
            license_name=ref.license_name,
            verification_status=ref.verification_status,
        )
        for ref in refs
    ]


async def _retrieve_material_refs(
    db: Session,
    *,
    user_id: int,
    course_id: Optional[int],
    question: str,
    material_ids: Optional[list[int]],
    start_index: int,
) -> tuple[list, int]:
    from app.services import retrieval
    from app.services.academic_grounding import EvidenceRef
    from app.services.academic_retrieval import excerpt_text

    if course_id is None and not material_ids:
        return [], start_index

    result = await retrieval.retrieve_chunks(
        db=db,
        user_id=user_id,
        course_id=course_id,
        query=question,
        top_k=3,
        material_ids=material_ids,
    )
    refs: list[EvidenceRef] = []
    for item in result.chunks:
        chunk = item.chunk
        refs.append(
            EvidenceRef(
                citation_id=f"E{start_index + len(refs)}",
                evidence_id=None,
                source_key=f"material-{chunk.material_id}",
                source_title=chunk.material.original_filename,
                version_id=None,
                page=chunk.page,
                section=chunk.section,
                heading=None,
                url=None,
                license_name=None,
                verification_status="USER_MATERIAL",
                excerpt=excerpt_text(chunk, max_chars=700),
                chunk_id=chunk.id,
                chunk_text=chunk.text,
            )
        )
    return refs, start_index + len(refs)


async def _academic_retrieval(
    db: Session,
    *,
    course_id: Optional[int],
    lesson_id: Optional[int],
    question: str,
    top_k: int = 5,
):
    from app.services import academic_retrieval

    fingerprint = academic_retrieval.current_version_fingerprint(db)
    key = ai_cache.retrieval_key(
        query=question,
        fingerprint=fingerprint,
        course_id=course_id,
        lesson_id=lesson_id,
        domain=None,
        source_keys=None,
        top_k=top_k,
    )
    cached = ai_cache.retrieval_cache.get(key)
    if cached:
        hits = _hits_from_cache(db, cached)
        if hits is not None:
            from app.services.academic_retrieval import AcademicRetrievalResult

            tokens = sum(max(1, len(hit.chunk.text) // 4) for hit in hits)
            return (
                AcademicRetrievalResult(
                    hits=hits,
                    method="cache",
                    candidates=len(hits),
                    retrieval_tokens=tokens,
                ),
                True,
            )

    result = await academic_retrieval.retrieve_academic_evidence(
        db,
        query=question,
        course_id=course_id,
        lesson_id=lesson_id,
        top_k=top_k,
    )
    if result.hits:
        ai_cache.retrieval_cache.set(
            key,
            [
                {
                    "chunk_id": hit.chunk.id,
                    "score": hit.score,
                    "method": hit.method,
                    "bm25_score": hit.bm25_score,
                    "vector_score": hit.vector_score,
                    "provenance": hit.provenance,
                }
                for hit in result.hits
            ],
        )
    return result, False


def _hits_from_cache(db: Session, payload: list[dict]):
    from app.models.academic import AcademicSource, AcademicSourceVersion, SourceChunk
    from app.services.academic_retrieval import AcademicHit

    ids = [item["chunk_id"] for item in payload]
    chunks = db.query(SourceChunk).filter(SourceChunk.id.in_(ids)).all()
    by_id = {chunk.id: chunk for chunk in chunks}
    if len(by_id) != len(ids):
        return None
    source_ids = {chunk.source_id for chunk in chunks}
    version_ids = {chunk.version_id for chunk in chunks}
    sources = (
        db.query(AcademicSource)
        .filter(AcademicSource.id.in_(source_ids))
        .all()
    )
    versions = (
        db.query(AcademicSourceVersion)
        .filter(AcademicSourceVersion.id.in_(version_ids))
        .all()
    )
    source_map = {source.id: source for source in sources}
    version_map = {version.id: version for version in versions}
    hits = []
    for item in payload:
        chunk = by_id[item["chunk_id"]]
        source = source_map.get(chunk.source_id)
        version = version_map.get(chunk.version_id)
        if source is None or version is None or not version.is_current:
            return None
        hits.append(
            AcademicHit(
                chunk=chunk,
                source=source,
                version=version,
                score=item["score"],
                method=item["method"],
                bm25_score=item.get("bm25_score", 0.0),
                vector_score=item.get("vector_score"),
                provenance=item.get("provenance", {}),
            )
        )
    return hits


def _source_payload(refs: list) -> list[dict]:
    payload: list[dict] = []
    for ref in refs:
        payload.append(
            {
                "document_id": ref.document_id,
                "document_title": ref.document_title,
                "section": ref.section,
                "page": ref.page,
                "slide": ref.slide,
                "evidence_id": getattr(ref, "evidence_id", None),
                "chunk_id": getattr(ref, "chunk_id", None),
                "source_key": getattr(ref, "source_key", None),
                "version_id": getattr(ref, "version_id", None),
                "url": getattr(ref, "url", None),
                "license_name": getattr(ref, "license_name", None),
                "verification_status": getattr(ref, "verification_status", None),
                "citation_id": getattr(ref, "citation_id", None),
            }
        )
    return payload


async def _generate_answer(
    db: Session,
    *,
    user: User,
    question: str,
    course_id: Optional[int],
    lesson_id: Optional[int],
    mode: str,
    history: list[DBMessage],
    material_ids: Optional[list[int]] = None,
    personalization_info: Optional[dict] = None,
) -> tuple[str, list[TutorSourceReference], str, object]:
    from app.services import academic_grounding, academic_retrieval
    from app.services.academic_retrieval import AcademicRetrievalResult

    request_id = uuid4().hex
    started = time.monotonic()
    ai_history = _to_ai_history(history)
    domain_key = None
    if course_id:
        course_row = db.query(Course).filter(Course.id == course_id).first()
        if course_row:
            domain_key = course_row.subject_domain
    student_context = _student_context(db, user, course_id, domain_key=domain_key)
    runtime = _runtime()
    config = ai_accounting.budget_config()

    is_pro_max = mode == "pro_max"
    tutor_mode = mode if mode in _EXPLANATION_MODES else "explain"
    top_k = 10 if is_pro_max else 5

    pro_max_model = None
    pro_max_provider = None
    if is_pro_max:
        pro_max_model = pro_max_chat_model(runtime)
        if pro_max_model:
            _pro_max_spec = runtime.model_registry.get(pro_max_model)
            pro_max_provider = (
                _pro_max_spec.provider_id if _pro_max_spec is not None else None
            )

    if course_id or lesson_id:
        academic_result, _ = await _academic_retrieval(
            db,
            course_id=course_id,
            lesson_id=lesson_id,
            question=question,
            top_k=top_k,
        )
    else:
        academic_result = AcademicRetrievalResult(
            abstained=True,
            abstention_reason="No course or lesson context for academic retrieval",
        )

    direct_request = academic_grounding.is_direct_source_request(question)
    if direct_request:
        linked_keys = None
        if course_id or lesson_id:
            linked_keys = academic_retrieval.linked_source_keys(
                db, course_id=course_id, lesson_id=lesson_id
            )
        direct = academic_grounding.direct_source_answer(
            db,
            question=question,
            hits=academic_result.hits,
            source_keys=linked_keys,
            user_id=user.id,
        )
        if direct is None:
            if linked_keys == [] or (
                linked_keys is None and not academic_result.hits
            ):
                answer = (
                    "I cannot provide a verified direct quotation because no "
                    "verified academic source is linked to this lesson. I will "
                    "not invent source wording."
                )
            else:
                answer = (
                    "I cannot provide a verified direct quotation because the "
                    "retrieved evidence for this lesson does not cover that "
                    "passage. I will not invent source wording."
                )
            ai_accounting.record_usage(
                db,
                request_id=request_id,
                user_id=user.id,
                provider="aqvera",
                model="verified-source-guard",
                task_type="tutor_explanation",
                input_tokens=ai_accounting.estimate_tokens(question),
                success=True,
                total_latency_ms=int((time.monotonic() - started) * 1000),
                metadata={"direct_source_request": True, "abstained": True},
            )
            return answer, [], "uncertain", SimpleNamespace(
                provider="aqvera", model="verified-source-guard", usage=None, metadata={}
            )

        if direct:
            answer, refs, verified = direct
            ai_accounting.record_usage(
                db,
                request_id=request_id,
                user_id=user.id,
                provider="aqvera",
                model="verified-source",
                task_type="tutor_explanation",
                input_tokens=ai_accounting.estimate_tokens(question),
                retrieval_tokens=academic_result.retrieval_tokens,
                success=True,
                total_latency_ms=int((time.monotonic() - started) * 1000),
                metadata={
                    "direct_source_request": True,
                    "quotation_verified": verified,
                },
            )
            return (
                answer,
                _academic_refs_to_tutor(refs),
                "source" if verified else "uncertain",
                SimpleNamespace(
                    provider="aqvera",
                    model="verified-source",
                    usage=None,
                    metadata={},
                ),
            )

    refs = academic_grounding.prepare_evidence_refs(
        db, academic_result.hits, user_id=user.id
    )
    academic_count = len(refs)
    material_refs, _ = await _retrieve_material_refs(
        db,
        user_id=user.id,
        course_id=course_id,
        question=question,
        material_ids=material_ids,
        start_index=academic_count + 1,
    )
    refs.extend(material_refs)

    fingerprint = _retrieval_fingerprint(db)
    cache_key = ai_cache.answer_key(
        question=question,
        fingerprint=fingerprint,
        course_id=course_id,
        lesson_id=lesson_id,
        mode=mode,
        student_context=student_context,
        user_id=user.id,
    )
    cached = ai_cache.answer_cache.get(cache_key) if not material_refs else None
    if cached:
        ai_accounting.record_usage(
            db,
            request_id=request_id,
            user_id=user.id,
            provider="aqvera",
            model="answer-cache",
            task_type="tutor_explanation",
            input_tokens=0,
            output_tokens=ai_accounting.estimate_tokens(cached["answer"]),
            success=True,
            total_latency_ms=int((time.monotonic() - started) * 1000),
            metadata={"cache_hit": True},
        )
        return (
            cached["answer"],
            _academic_refs_to_tutor(cached["refs"]),
            cached["evidence_type"],
            SimpleNamespace(
                provider="aqvera", model="answer-cache", usage=None, metadata={}
            ),
        )

    output_tokens = (
        config.max_output_tokens if is_pro_max else min(MAX_OUTPUT_TOKENS, config.max_output_tokens)
    )
    estimated_input = (
        ai_accounting.estimate_tokens(question)
        + ai_accounting.estimate_messages_tokens(ai_history)
        + ai_accounting.estimate_tokens(student_context)
        + sum(ai_accounting.estimate_tokens(ref.excerpt) for ref in refs)
        + 400
    )
    decision = ai_accounting.check_budget(
        db,
        user_id=user.id,
        input_tokens=estimated_input,
        output_tokens=output_tokens,
        estimated_cost_usd=0.0,
    )
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"code": decision.code, "message": decision.reason},
        )

    tutor_refs = _academic_refs_to_tutor(refs)
    tutor = Tutor(runtime.orchestrator)

    # Apply personalization: adjusted difficulty and strategy instruction.
    answer_difficulty = tutor_mode
    answer_student_context = student_context
    if personalization_info:
        answer_difficulty = personalization_info.get("adjusted_difficulty", tutor_mode)
        strategy_instruction = personalization_info.get("strategy_instruction")
        if strategy_instruction:
            answer_student_context = (
                f"{student_context}\n\nPedagogical strategy: {strategy_instruction}"
                if student_context
                else strategy_instruction
            )

    try:
        answer, _, _ = await tutor.answer(
            question=question,
            course_id=str(course_id) if course_id else None,
            lesson_id=str(lesson_id) if lesson_id else None,
            sources=tutor_refs,
            user_id=str(user.id),
            conversation_history=ai_history,
            student_context=answer_student_context,
            mode=tutor_mode,
            model=pro_max_model or "auto",
            provider=pro_max_provider,
            max_tokens=output_tokens,
            difficulty=answer_difficulty,
        )
    except TutorUnavailableError as exc:
        response = tutor.last_response
        ai_accounting.record_usage(
            db,
            request_id=request_id,
            user_id=user.id,
            provider=response.provider if response else "unknown",
            model=response.model if response else "unknown",
            task_type="tutor_explanation",
            input_tokens=response.usage.input_tokens if response else 0,
            output_tokens=response.usage.output_tokens if response else 0,
            total_tokens=response.usage.total_tokens if response else 0,
            retrieval_tokens=academic_result.retrieval_tokens,
            first_token_latency_ms=(
                response.metadata.get("first_token_latency_ms") if response else None
            ),
            total_latency_ms=(
                response.latency_ms
                if response
                else int((time.monotonic() - started) * 1000)
            ),
            success=False,
            fallback_used=bool(
                response and response.metadata.get("fallback_used")
            ),
            error_category=(
                response.error.category.value
                if response and response.error
                else "provider_unavailable"
            ),
        )
        if is_pro_max:
            detail = (
                "Pro Max is temporarily unavailable: no eligible provider could "
                "produce an advanced answer. Standard mode remains available."
            )
        else:
            detail = str(exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        ) from exc

    audit = academic_grounding.audit_answer(answer, refs)
    answer = audit.answer
    if audit.warnings:
        answer = answer.rstrip() + "\n\n" + " ".join(
            f"Grounding note: {warning}" for warning in audit.warnings
        )
    used_refs = academic_grounding.refs_for_cited_labels(refs, audit.cited_labels)
    evidence_type = audit.evidence_type
    if used_refs:
        evidence_type = "source"

    response = tutor.last_response
    ai_accounting.record_usage(
        db,
        request_id=request_id,
        user_id=user.id,
        provider=response.provider,
        model=response.model,
        task_type="tutor_explanation",
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
        cached_input_tokens=response.usage.cached_input_tokens,
        total_tokens=response.usage.total_tokens,
        retrieval_tokens=academic_result.retrieval_tokens,
        estimated_cost_usd=response.cost_estimate or 0.0,
        first_token_latency_ms=response.metadata.get("first_token_latency_ms"),
        total_latency_ms=response.latency_ms,
        success=True,
        fallback_used=bool(response.metadata.get("fallback_used")),
        fallback_from=response.metadata.get("fallback_from"),
        metadata={"cited_labels": audit.cited_labels},
    )

    if evidence_type == "source" and used_refs and not audit.changed:
        ai_cache.answer_cache.set(
            cache_key,
            {
                "answer": answer,
                "refs": used_refs,
                "evidence_type": evidence_type,
            },
        )

    return answer, _academic_refs_to_tutor(used_refs), evidence_type, response


def _retrieval_fingerprint(db: Session) -> str:
    from app.services import academic_retrieval

    return academic_retrieval.current_version_fingerprint(db)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/tutor/ask", response_model=MessageRead)
async def tutor_ask(
    ask: TutorAsk,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Answer a student question via the AI tutor.

    For Programming domain requests, uses the ProgrammingContextBuilder
    (TASK 04/40) to resolve track, course, and lesson context from trusted
    backend sources before generating the answer.
    """
    conversation = _get_conversation(db, ask.conversation_id, current_user.id)
    question = ask.question.strip()
    if not question and not ask.material_ids:
        raise HTTPException(
            status_code=422, detail="A question or an attached material is required"
        )
    if not question:
        question = "Please explain the key points of the attached material."

    course_id = ask.course_id or conversation.course_id

    if not _runtime().configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No live AI provider is configured. Messages are saved but answers cannot be generated yet.",
        )

    history = _history_before(
        db,
        ask.conversation_id,
        drop_trailing_question=ask.question,
    )

    # --- Programming context builder integration (TASK 04/40 pilot) ---
    # Resolve Programming-specific context from trusted backend sources.
    # This adds track validation, feature ID checking, provenance tracking,
    # and context composition on top of the existing student context.
    programming_context_info: dict | None = None
    if ask.track_key or ask.feature_id or course_id:
        try:
            builder = ProgrammingContextBuilder(db, current_user)
            result = builder.build_context(
                question=question,
                feature_id=ask.feature_id or "PRG-41",
                mode=ask.mode if ask.mode in _EXPLANATION_MODES else "explain",
                track_key=ask.track_key,
                course_id=course_id,
                lesson_id=ask.lesson_id,
            )
            if result.is_valid:
                programming_context_info = {
                    "context": result.context,
                    "provenance": result.provenance,
                    "warnings": result.warnings,
                }
        except Exception:
            # Context builder failure is non-fatal; fall back to standard flow.
            programming_context_info = None

    # --- Programming personalization integration (TASK 10) ---
    # Use recorded TopicMastery evidence to adapt explanation depth,
    # detect gaps, and recommend prerequisites/exercises. Never invent
    # mastery or performance data; only what the adaptive engine recorded.
    personalization_info: dict | None = None
    if programming_context_info is not None:
        try:
            context_obj = programming_context_info.get("context")
            student_level = getattr(context_obj, "student_level", "beginner") if context_obj else "beginner"
            topic = getattr(context_obj, "topic", None) if context_obj else None
            feature_id = programming_context_info.get("context").feature_id if programming_context_info.get("context") else None

            # Build mastery evidence from recorded TopicMastery records.
            # Use topic titles (names) as keys so personalize_for_student()
            # can report meaningful gap names instead of opaque IDs.
            mastery_rows = (
                db.query(TopicMastery)
                .filter(TopicMastery.user_id == current_user.id)
                .all()
            )
            topic_id_to_name = {
                row.id: row.title
                for row in db.query(Topic.id, Topic.title).all()
            }
            mastery_evidence = {
                topic_id_to_name.get(row.topic_id, f"topic_{row.topic_id}"): row.estimated_mastery
                for row in mastery_rows
                if row.estimated_mastery is not None
            }

            # Resolve the current topic name (not its numeric ID) for the
            # personalization call.
            topic_name = None
            if context_obj and getattr(context_obj, "topic", None) is not None:
                topic_row = (
                    db.query(Topic.title)
                    .filter(Topic.id == context_obj.topic)
                    .first()
                )
                topic_name = topic_row.title if topic_row else None

            personal_result = personalize_for_student(
                student_level=student_level,
                topic=topic_name,
                mastery_evidence=mastery_evidence,
                learning_objective=getattr(context_obj, "learning_objective", None) if context_obj else None,
                question=question,
                feature_id=feature_id,
            )

            # Select teaching strategy for explanation depth adaptation
            strategy = select_strategy(student_level=student_level)
            strategy_instruction = strategy_system_instruction(strategy)

            personalization_info = {
                "adjusted_difficulty": personal_result.adjusted_difficulty,
                "explanation_depth": personal_result.explanation_depth,
                "detected_gaps": personal_result.detected_gaps,
                "prerequisite_suggestions": personal_result.prerequisite_suggestions,
                "progressive_hint": personal_result.progressive_hint,
                "exercise_recommendation": personal_result.exercise_recommendation,
                "reasoning": personal_result.reasoning,
                "strategy_level": strategy.level,
                "strategy_instruction": strategy_instruction,
                "evidence_topics": len(mastery_rows),
                "insufficient_data": len(mastery_rows) == 0,
            }
        except Exception:
            # Personalization failure is non-fatal; fall back to standard flow.
            personalization_info = None

    # --- Programming visual & multimodal selection (TASK 12) ---
    # Select an appropriate visual representation for the current topic.
    # Deterministic SVG markup is generated locally — no AI provider needed.
    visual_info: dict | None = None
    if programming_context_info is not None:
        try:
            context_obj = programming_context_info.get("context")
            topic_name = None
            if context_obj and getattr(context_obj, "topic", None) is not None:
                topic_row = (
                    db.query(Topic.title)
                    .filter(Topic.id == context_obj.topic)
                    .first()
                )
                topic_name = topic_row.title if topic_row else None

            visual_context = build_visual_context(
                topic=topic_name,
                topic_key=getattr(context_obj, "topic_key", None) if context_obj else None,
                learning_objective=getattr(context_obj, "learning_objective", None) if context_obj else None,
                student_level=student_level,
                question=question,
                explanation_mode=ask.mode,
            )

            if visual_context["has_visual"]:
                visual_info = {
                    "representation": visual_context["selection"]["representation"],
                    "description": visual_context["selection"]["description"],
                    "svg_markup": visual_context["selection"]["svg_markup"],
                    "fallback": visual_context["selection"]["fallback"],
                    "reason": visual_context["selection"]["reason"],
                    "capabilities": visual_context["capabilities"],
                }
        except Exception:
            # Visual selection failure is non-fatal; fall back to text-only flow.
            visual_info = None

    answer, used_sources, evidence_type, last = await _generate_answer(
        db,
        user=current_user,
        question=question,
        course_id=course_id,
        lesson_id=ask.lesson_id,
        mode=ask.mode,
        history=history,
        material_ids=ask.material_ids,
        personalization_info=personalization_info,
    )

    return chat_service.create_message(
        db,
        ask.conversation_id,
        "assistant",
        answer,
        sources=_source_payload(used_sources) if used_sources else None,
        attachments=[
            *(
                [{"type": "personalization", "data": personalization_info}]
                if personalization_info
                else []
            ),
            *(
                [{"type": "visual", "data": visual_info}]
                if visual_info
                else []
            ),
        ]
        or None,
        evidence_type=evidence_type,
        provider=last.provider if last else None,
        model=last.model if last else None,
    )


@router.post("/tutor/regenerate", response_model=MessageRead)
async def tutor_regenerate(
    ask: TutorRegenerate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Regenerate an existing assistant message in place."""
    conversation = _get_conversation(db, ask.conversation_id, current_user.id)
    message = chat_service.get_message(
        db, ask.conversation_id, ask.message_id, current_user.id
    )
    if not message or message.role != "assistant":
        raise HTTPException(status_code=404, detail="Assistant message not found")

    previous_user = (
        db.query(DBMessage)
        .filter(
            DBMessage.conversation_id == ask.conversation_id,
            DBMessage.role == "user",
            DBMessage.id < message.id,
        )
        .order_by(DBMessage.id.desc())
        .first()
    )
    if not previous_user:
        raise HTTPException(
            status_code=422, detail="No preceding user message to regenerate from"
        )

    if not _runtime().configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No live AI provider is configured. Answers cannot be regenerated yet.",
        )

    history = _history_before(
        db, ask.conversation_id, before_id=previous_user.id
    )
    material_ids = [
        int(att["material_id"])
        for att in (previous_user.attachments or [])
        if isinstance(att, dict) and att.get("material_id") is not None
    ]
    course_id = ask.course_id or conversation.course_id

    # --- Programming context builder integration (TASK 04/40 pilot) ---
    programming_context_info: dict | None = None
    if ask.track_key or ask.feature_id or course_id:
        try:
            builder = ProgrammingContextBuilder(db, current_user)
            result = builder.build_context(
                question=previous_user.content,
                feature_id=ask.feature_id or "PRG-41",
                mode=ask.mode if ask.mode in _EXPLANATION_MODES else "explain",
                track_key=ask.track_key,
                course_id=course_id,
                lesson_id=ask.lesson_id,
            )
            if result.is_valid:
                programming_context_info = {
                    "context": result.context,
                    "provenance": result.provenance,
                    "warnings": result.warnings,
                }
        except Exception:
            programming_context_info = None

    answer, used_sources, evidence_type, last = await _generate_answer(
        db,
        user=current_user,
        question=previous_user.content,
        course_id=course_id,
        lesson_id=ask.lesson_id,
        mode=ask.mode,
        history=history,
        material_ids=material_ids or None,
    )

    chat_service.delete_messages_after(
        db, ask.conversation_id, message.id, current_user.id
    )
    updated = chat_service.update_assistant_message(
        db,
        ask.conversation_id,
        message.id,
        current_user.id,
        content=answer,
        sources=_source_payload(used_sources) if used_sources else None,
        evidence_type=evidence_type,
        provider=last.provider if last else None,
        model=last.model if last else None,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Assistant message not found")
    return updated


# ---------------------------------------------------------------------------
# Programming Practice (TASK 07) and Assessment (TASK 08) endpoints
# ---------------------------------------------------------------------------

class PracticeStartRequest(BaseModel):
    problem_id: str
    title: str
    description: str
    language: str = "python"
    difficulty: str = "beginner"


class PracticeStartResponse(BaseModel):
    success: bool
    attempt_id: Optional[int] = None
    error: Optional[str] = None


class PracticeSubmitRequest(BaseModel):
    attempt_id: int
    code: str
    language: str = "python"


class PracticeSubmitResponse(BaseModel):
    success: bool
    error: Optional[str] = None
    result: Optional[str] = None
    feedback_text: Optional[str] = None
    learning_point: Optional[str] = None
    next_step: Optional[str] = None
    is_complete: Optional[bool] = None


class PracticeHintRequest(BaseModel):
    attempt_id: int
    hint_level: int = 1


class PracticeHintResponse(BaseModel):
    success: bool
    hint: Optional[str] = None
    error: Optional[str] = None


class AssessmentStartRequest(BaseModel):
    blueprint_id: str
    title: str
    questions: list[dict] = []


class AssessmentStartResponse(BaseModel):
    success: bool
    attempt_id: Optional[int] = None
    error: Optional[str] = None


class AssessmentSubmitRequest(BaseModel):
    attempt_id: int
    question_id: str
    answer_text: Optional[str] = None
    code: Optional[str] = None
    language: str = "python"


class AssessmentSubmitResponse(BaseModel):
    success: bool
    error: Optional[str] = None
    result: Optional[str] = None
    score: Optional[float] = None
    feedback: Optional[str] = None
    confidence: Optional[str] = None


def _get_orchestrator():
    return get_runtime().orchestrator


@router.post("/practice/start", response_model=PracticeStartResponse, tags=["ai"])
async def practice_start(
    req: PracticeStartRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Start a guided programming practice attempt (TASK 07)."""
    try:
        engine = create_practice_engine(
            db=db,
            user=current_user,
            orchestrator=_get_orchestrator(),
            code_engine=CodeUnderstandingEngine(
                orchestrator=_get_orchestrator(),
                explanation_engine=ProgrammingExplanationEngine(
                    orchestrator=_get_orchestrator()
                ),
            ),
            explanation_engine=ProgrammingExplanationEngine(
                orchestrator=_get_orchestrator()
            ),
        )
        problem = PracticeProblem(
            id=req.problem_id,
            title=req.title,
            description=req.description,
            language=req.language,
            difficulty=req.difficulty,
        )
        result = engine.start_attempt(problem)
        if not result.success:
            return PracticeStartResponse(success=False, error=result.error)
        return PracticeStartResponse(
            success=True,
            attempt_id=result.attempt.attempt_id if result.attempt else None,
        )
    except Exception as exc:
        return PracticeStartResponse(success=False, error=str(exc))


@router.post("/practice/submit", response_model=PracticeSubmitResponse, tags=["ai"])
async def practice_submit(
    req: PracticeSubmitRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Submit code for a guided programming practice attempt (TASK 07)."""
    try:
        engine = create_practice_engine(
            db=db,
            user=current_user,
            orchestrator=_get_orchestrator(),
            code_engine=CodeUnderstandingEngine(
                orchestrator=_get_orchestrator(),
                explanation_engine=ProgrammingExplanationEngine(
                    orchestrator=_get_orchestrator()
                ),
            ),
            explanation_engine=ProgrammingExplanationEngine(
                orchestrator=_get_orchestrator()
            ),
        )
        result = await engine.submit_code(
            attempt_id=req.attempt_id, code=req.code, language=req.language
        )
        if not result.success:
            return PracticeSubmitResponse(success=False, error=result.error)
        feedback = result.feedback
        return PracticeSubmitResponse(
            success=True,
            result=feedback.result if feedback else None,
            feedback_text=feedback.feedback_text if feedback else None,
            learning_point=feedback.learning_point if feedback else None,
            next_step=feedback.next_step if feedback else None,
            is_complete=result.session.is_complete if result.session else None,
        )
    except Exception as exc:
        return PracticeSubmitResponse(success=False, error=str(exc))


@router.post("/practice/hint", response_model=PracticeHintResponse, tags=["ai"])
async def practice_hint(
    req: PracticeHintRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Get a progressive hint for a programming practice attempt (TASK 07)."""
    try:
        engine = create_practice_engine(
            db=db,
            user=current_user,
            orchestrator=_get_orchestrator(),
            code_engine=CodeUnderstandingEngine(
                orchestrator=_get_orchestrator(),
                explanation_engine=ProgrammingExplanationEngine(
                    orchestrator=_get_orchestrator()
                ),
            ),
            explanation_engine=ProgrammingExplanationEngine(
                orchestrator=_get_orchestrator()
            ),
        )
        attempt = engine._get_attempt(req.attempt_id)
        if attempt is None:
            return PracticeHintResponse(success=False, error="Attempt not found.")
        problem = engine._get_problem_for_attempt(attempt)
        if problem is None:
            return PracticeHintResponse(success=False, error="Problem not found.")
        hint_text = engine._generate_hint(
            level=req.hint_level,
            problem=problem,
            student_code=None,
            context=None,
        )
        return PracticeHintResponse(success=True, hint=hint_text)
    except Exception as exc:
        return PracticeHintResponse(success=False, error=str(exc))


@router.post("/assessment/start", response_model=AssessmentStartResponse, tags=["ai"])
async def assessment_start(
    req: AssessmentStartRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Start a programming assessment attempt (TASK 08)."""
    try:
        engine = create_assessment_engine(
            db=db,
            user=current_user,
            orchestrator=_get_orchestrator(),
            code_engine=CodeUnderstandingEngine(
                orchestrator=_get_orchestrator(),
                explanation_engine=ProgrammingExplanationEngine(
                    orchestrator=_get_orchestrator()
                ),
            ),
            explanation_engine=ProgrammingExplanationEngine(
                orchestrator=_get_orchestrator()
            ),
        )
        questions = [
            ProgrammingQuestion(
                id=q.get("id", f"q-{i}"),
                title=q.get("title", ""),
                prompt=q.get("prompt", ""),
                language=q.get("language", "python"),
                difficulty=q.get("difficulty", "beginner"),
                difficulty_level=q.get("difficulty_level", "beginner"),
                question_type=q.get("question_type", "short_answer"),
            )
            for i, q in enumerate(req.questions)
        ]
        blueprint = ProgrammingAssessment(
            id=req.blueprint_id,
            title=req.title,
            questions=questions,
        )
        for q in questions:
            engine.register_question(q)
        engine.create_blueprint(blueprint)
        result = engine.start_assessment(blueprint_id=req.blueprint_id, student_id=current_user.id)
        if not result.success:
            return AssessmentStartResponse(success=False, error=result.error)
        return AssessmentStartResponse(
            success=True,
            attempt_id=result.attempt.attempt_id if result.attempt else None,
        )
    except Exception as exc:
        return AssessmentStartResponse(success=False, error=str(exc))


@router.post("/assessment/submit", response_model=AssessmentSubmitResponse, tags=["ai"])
async def assessment_submit(
    req: AssessmentSubmitRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Submit an answer to a programming assessment question (TASK 08)."""
    try:
        engine = create_assessment_engine(
            db=db,
            user=current_user,
            orchestrator=_get_orchestrator(),
            code_engine=CodeUnderstandingEngine(
                orchestrator=_get_orchestrator(),
                explanation_engine=ProgrammingExplanationEngine(
                    orchestrator=_get_orchestrator()
                ),
            ),
            explanation_engine=ProgrammingExplanationEngine(
                orchestrator=_get_orchestrator()
            ),
        )
        result = engine.submit_answer(
            attempt_id=req.attempt_id,
            question_id=req.question_id,
            answer_text=req.answer_text,
            code=req.code,
            language=req.language,
        )
        if not result.success:
            return AssessmentSubmitResponse(success=False, error=result.error)
        evaluation = result.evaluation
        return AssessmentSubmitResponse(
            success=True,
            result=evaluation.result if evaluation else None,
            score=evaluation.score if evaluation else None,
            feedback=evaluation.feedback if evaluation else None,
            confidence=evaluation.confidence if evaluation else None,
        )
    except Exception as exc:
        return AssessmentSubmitResponse(success=False, error=str(exc))


# ---------------------------------------------------------------------------
# Programming Visual & Multimodal Selection (TASK 12)
# ---------------------------------------------------------------------------

class VisualSelectionRequest(BaseModel):
    topic: Optional[str] = None
    topic_key: Optional[str] = None
    learning_objective: Optional[str] = None
    student_level: str = "beginner"
    question: Optional[str] = None
    explanation_mode: str = "explain"


class VisualSelectionResponse(BaseModel):
    capabilities: dict
    selection: dict
    has_visual: bool
    generation_available: bool


@router.post("/visual/select", response_model=VisualSelectionResponse, tags=["ai"])
async def visual_select(
    req: VisualSelectionRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Select an appropriate visual representation for a Programming topic (TASK 12).

    Determines whether a visual representation would genuinely improve the
    explanation based on topic context. Does NOT generate images, audio,
    video, or simulations — AQVERA has no configured multimodal provider
    (FEATURE_REGISTRY AI-29, AI-31, AI-33..AI-40 all NOT IMPLEMENTED).
    Returns a textual description and accessible fallback instead.
    """
    from ai.agents.programming.visual_selection import build_visual_context

    context = build_visual_context(
        topic=req.topic,
        topic_key=req.topic_key,
        learning_objective=req.learning_objective,
        student_level=req.student_level,
        question=req.question,
        explanation_mode=req.explanation_mode,
    )

    return VisualSelectionResponse(
        capabilities=context["capabilities"],
        selection=context["selection"],
        has_visual=context["has_visual"],
        generation_available=context["generation_available"],
    )
