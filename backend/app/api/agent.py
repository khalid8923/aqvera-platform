from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.deps import get_db_session, get_current_user
from app.models.course import Course, User
from app.models.chat import Conversation
from app.models.material import UploadedMaterial as Material
from app.schemas.course import CourseRead
from app.schemas.material import MaterialRead
from app.services import chat as chat_service
from app.services import study as study_service
from app.services import course as course_service

router = APIRouter(prefix="/agent", tags=["agent"])


class AgentActionPayload(BaseModel):
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)


class AgentContext(BaseModel):
    currentRoute: str
    currentCourseId: int | None = None
    currentLessonId: int | None = None
    currentLessonTitle: str | None = None
    userId: int | None = None
    isAuthenticated: bool = False


class AgentActionRequest(BaseModel):
    action: AgentActionPayload
    context: AgentContext


class AgentActionResult(BaseModel):
    success: bool
    action: str
    data: Any | None = None
    error: str | None = None
    navigationUrl: str | None = None


@router.post("/action", response_model=AgentActionResult)
def execute_agent_action(
    request: AgentActionRequest,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Execute a typed agent action on behalf of the user."""
    action_type = request.action.type
    payload = request.action.payload

    try:
        if action_type == "search_courses":
            return handle_search_courses(db, current_user, payload)
        elif action_type == "search_academic_tools":
            return handle_search_tools(payload)
        elif action_type == "create_study_plan":
            return handle_create_study_plan(db, current_user, payload)
        elif action_type == "create_flashcards":
            return handle_create_flashcards(db, current_user, payload)
        elif action_type == "create_quiz":
            return handle_create_quiz(db, current_user, payload)
        elif action_type == "save_bookmark":
            return handle_save_bookmark(db, current_user, payload)
        else:
            return AgentActionResult(
                success=False,
                action=action_type,
                error=f"Unsupported action type: {action_type}",
            )
    except HTTPException:
        raise
    except Exception as e:
        return AgentActionResult(
            success=False,
            action=action_type,
            error=str(e),
        )


def handle_search_courses(
    db: Session, current_user: User, payload: dict[str, Any]
) -> AgentActionResult:
    """Search for courses."""
    query = payload.get("query")
    domain = payload.get("domain")
    difficulty = payload.get("difficulty")
    language = payload.get("language")

    # Use existing course search/list functionality
    from app.api.courses import list_courses
    from fastapi import Query

    courses = course_service.get_courses(
        db,
        owner_id=current_user.id,
        skip=0,
        limit=20,
    )

    # Filter by query if provided
    if query:
        query_lower = query.lower()
        courses = [
            c for c in courses
            if query_lower in c.title.lower() or (c.description and query_lower in c.description.lower())
        ]

    if domain:
        courses = [c for c in courses if c.subject_domain == domain]

    if difficulty:
        courses = [c for c in courses if c.difficulty == difficulty]

    if language:
        courses = [c for c in courses if c.language == language]

    return AgentActionResult(
        success=True,
        action="search_courses",
        data={"courses": [CourseRead.model_validate(c).model_dump() for c in courses]},
    )


def handle_search_tools(payload: dict[str, Any]) -> AgentActionResult:
    """Search academic tools - delegate to tools API."""
    # For now, return available tools list
    # In future, integrate with tools registry
    return AgentActionResult(
        success=True,
        action="search_academic_tools",
        data={"tools": [], "message": "Academic tools search not yet implemented via agent"},
    )


def handle_create_study_plan(
    db: Session, current_user: User, payload: dict[str, Any]
) -> AgentActionResult:
    """Create a study plan."""
    goal = payload.get("goal")
    current_level = payload.get("currentLevel")
    target_level = payload.get("targetLevel")
    duration_weeks = payload.get("durationWeeks")
    available_hours = payload.get("availableHoursPerWeek")
    interests = payload.get("interests", [])

    if not all([goal, current_level, target_level, duration_weeks, available_hours]):
        raise HTTPException(status_code=422, detail="Missing required study plan parameters")

    # For now, create a basic study plan entry
    # This would be expanded with actual study plan service
    return AgentActionResult(
        success=True,
        action="create_study_plan",
        data={
            "plan_id": None,
            "goal": goal,
            "duration_weeks": duration_weeks,
            "message": "Study plan creation endpoint ready - implementation pending",
        },
    )


def handle_create_flashcards(
    db: Session, current_user: User, payload: dict[str, Any]
) -> AgentActionResult:
    """Create flashcards from course material."""
    course_id = payload.get("courseId")
    topic = payload.get("topic")
    count = payload.get("count", 10)

    if not course_id:
        raise HTTPException(status_code=422, detail="Course ID required")

    course = db.query(Course).filter(Course.id == course_id, Course.owner_id == current_user.id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Check if user has materials for this course
    materials = db.query(Material).filter(Material.course_id == course_id).all()
    if not materials:
        raise HTTPException(status_code=422, detail="No processed materials available for flashcard generation")

    return AgentActionResult(
        success=True,
        action="create_flashcards",
        data={
            "course_id": course_id,
            "topic": topic,
            "count": count,
            "message": "Flashcard generation from materials ready - implementation pending",
        },
    )


def handle_create_quiz(
    db: Session, current_user: User, payload: dict[str, Any]
) -> AgentActionResult:
    """Create a quiz from course/lesson."""
    course_id = payload.get("courseId")
    lesson_id = payload.get("lessonId")
    topic = payload.get("topic")
    question_count = payload.get("questionCount", 5)

    if not course_id:
        raise HTTPException(status_code=422, detail="Course ID required")

    course = db.query(Course).filter(Course.id == course_id, Course.owner_id == current_user.id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    return AgentActionResult(
        success=True,
        action="create_quiz",
        data={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "topic": topic,
            "question_count": question_count,
            "message": "Quiz generation from course content ready - implementation pending",
        },
    )


def handle_save_bookmark(
    db: Session, current_user: User, payload: dict[str, Any]
) -> AgentActionResult:
    """Save a bookmark for a course/lesson."""
    course_id = payload.get("courseId")
    lesson_id = payload.get("lessonId")
    timestamp = payload.get("timestampSeconds")
    note = payload.get("note")

    if not course_id:
        raise HTTPException(status_code=422, detail="Course ID required")

    course = db.query(Course).filter(Course.id == course_id, Course.owner_id == current_user.id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    return AgentActionResult(
        success=True,
        action="save_bookmark",
        data={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "timestamp_seconds": timestamp,
            "note": note,
            "message": "Bookmark save ready - implementation pending",
        },
    )