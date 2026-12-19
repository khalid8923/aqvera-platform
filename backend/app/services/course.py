from typing import Optional, List
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from datetime import datetime, timezone

from app.models.course import User, Course, Lesson, Enrollment, LessonProgress, Module
from app.models.study import Topic
from app.models.adaptive_learning import AcademicDomain, Track
from app.schemas.course import (
    CourseCreate, CourseUpdate,
    LessonCreate, LessonUpdate,
    EnrollmentCreate, LessonProgressCreate,
    ModuleCreate, ModuleUpdate,
)


def get_course(db: Session, course_id: int, owner_id: int) -> Optional[Course]:
    return (
        db.query(Course)
        .filter(Course.id == course_id, Course.owner_id == owner_id)
        .first()
    )


def get_course_public(db: Session, course_id: int) -> Optional[Course]:
    """Return a course by id regardless of ownership (for public discovery)."""
    return db.query(Course).filter(Course.id == course_id).first()


def get_course_by_id(db: Session, course_id: int) -> Optional[Course]:
    return db.query(Course).filter(Course.id == course_id).first()


def get_course_for_student(db: Session, course_id: int, user_id: int) -> Optional[Course]:
    """Return a course viewable by a student: owned by them, or published and not archived."""
    course = (
        db.query(Course)
        .filter(Course.id == course_id)
        .filter(Course.is_archived == False)  # noqa: E712
        .filter(
            (Course.owner_id == user_id) | (Course.is_published == True)  # noqa: E712
        )
        .first()
    )
    return course


def get_course_for_content(db: Session, course_id: int, user_id: int) -> Optional[Course]:
    """Return a course whose lessons a user may access: owned, or published and enrolled."""
    course = (
        db.query(Course)
        .filter(Course.id == course_id)
        .filter(Course.is_archived == False)  # noqa: E712
        .filter(Course.owner_id == user_id)
        .first()
    )
    if course:
        return course
    course = (
        db.query(Course)
        .filter(Course.id == course_id)
        .filter(Course.is_archived == False)  # noqa: E712
        .filter(Course.is_published == True)  # noqa: E712
        .first()
    )
    if not course:
        return None
    enrollment = get_enrollment_for_course(db, user_id, course_id)
    if not enrollment:
        return None
    return course


def get_courses(
    db: Session, owner_id: int, skip: int = 0, limit: int = 100, include_archived: bool = False
) -> list[Course]:
    query = db.query(Course).filter(Course.owner_id == owner_id)
    if not include_archived:
        query = query.filter(Course.is_archived == False)  # noqa: E712
    return query.offset(skip).limit(limit).all()


def list_published_courses(
    db: Session, skip: int = 0, limit: int = 100
) -> list[Course]:
    """Return published, non-archived courses for public discovery."""
    return (
        db.query(Course)
        .filter(Course.is_archived == False)  # noqa: E712
        .filter(Course.is_published == True)  # noqa: E712
        .order_by(Course.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def list_published_courses_by_domain(
    db: Session, domain_key: str, skip: int = 0, limit: int = 100
) -> list[Course]:
    """Return published, non-archived courses classified under a domain key."""
    return (
        db.query(Course)
        .filter(Course.is_archived == False)  # noqa: E712
        .filter(Course.is_published == True)  # noqa: E712
        .filter(Course.domain_key == domain_key)
        .order_by(Course.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def list_published_courses_by_track(
    db: Session, track_id: int, skip: int = 0, limit: int = 100
) -> list[Course]:
    """Return published, non-archived courses belonging to a track."""
    return (
        db.query(Course)
        .filter(Course.is_archived == False)  # noqa: E712
        .filter(Course.is_published == True)  # noqa: E712
        .filter(Course.track_id == track_id)
        .order_by(Course.updated_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_track_by_key(db: Session, domain_key: str, track_key: str) -> Optional[Track]:
    """Resolve a track by domain key and track key."""
    domain = (
        db.query(AcademicDomain)
        .filter(AcademicDomain.key == domain_key)
        .first()
    )
    if domain is None:
        return None
    return (
        db.query(Track)
        .filter(Track.domain_id == domain.id, Track.key == track_key)
        .first()
    )


def get_domain_by_key(db: Session, domain_key: str) -> Optional[AcademicDomain]:
    """Resolve a domain by key."""
    return (
        db.query(AcademicDomain)
        .filter(AcademicDomain.key == domain_key)
        .first()
    )


def create_course(db: Session, course_in: CourseCreate, owner_id: int) -> Course:
    data = course_in.model_dump()
    data.setdefault("is_published", False)
    db_course = Course(**data, owner_id=owner_id)
    db.add(db_course)
    db.commit()
    db.refresh(db_course)
    return db_course


def update_course(db: Session, course_id: int, course_in: CourseUpdate, owner_id: int) -> Optional[Course]:
    db_course = get_course(db, course_id, owner_id)
    if not db_course:
        return None
    update_data = course_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_course, field, value)
    db.commit()
    db.refresh(db_course)
    return db_course


def archive_course(db: Session, course_id: int, owner_id: int) -> Optional[Course]:
    db_course = get_course(db, course_id, owner_id)
    if not db_course:
        return None
    db_course.is_archived = True
    db.commit()
    db.refresh(db_course)
    return db_course


def publish_course(db: Session, course_id: int, owner_id: int) -> Optional[Course]:
    db_course = get_course(db, course_id, owner_id)
    if not db_course:
        return None
    db_course.is_published = True
    db.commit()
    db.refresh(db_course)
    return db_course


def unpublish_course(db: Session, course_id: int, owner_id: int) -> Optional[Course]:
    db_course = get_course(db, course_id, owner_id)
    if not db_course:
        return None
    db_course.is_published = False
    db.commit()
    db.refresh(db_course)
    return db_course


def delete_course(db: Session, course_id: int, owner_id: int) -> bool:
    db_course = get_course(db, course_id, owner_id)
    if not db_course:
        return False
    db.delete(db_course)
    db.commit()
    return True


# ============================================================
# Lessons
# ============================================================

def get_lesson(db: Session, lesson_id: int) -> Optional[Lesson]:
    return db.query(Lesson).filter(Lesson.id == lesson_id).first()


def get_lesson_with_topic(db: Session, lesson_id: int) -> Optional[Lesson]:
    return (
        db.query(Lesson)
        .options(joinedload(Lesson.topic))
        .filter(Lesson.id == lesson_id)
        .first()
    )


def list_lessons_for_course(
    db: Session, course_id: int, include_unpublished: bool = False
) -> list[Lesson]:
    """Return lessons for a course, grouped implicitly by topic via joinedload."""
    query = (
        db.query(Lesson)
        .options(joinedload(Lesson.topic))
        .join(Topic, Lesson.topic_id == Topic.id)
        .filter(Topic.course_id == course_id)
    )
    if not include_unpublished:
        query = query.filter(Lesson.is_published == True)  # noqa: E712
    return query.order_by(Topic.order_index, Topic.title, Lesson.order_index, Lesson.title).all()


def create_lesson(db: Session, lesson_in: LessonCreate, course_owner_id: int) -> Optional[Lesson]:
    topic = (
        db.query(Topic)
        .join(Course, Topic.course_id == Course.id)
        .filter(Topic.id == lesson_in.topic_id, Course.owner_id == course_owner_id)
        .first()
    )
    if not topic:
        return None
    db_lesson = Lesson(**lesson_in.model_dump())
    db.add(db_lesson)
    db.commit()
    db.refresh(db_lesson)
    return db_lesson


def update_lesson(
    db: Session, lesson_id: int, lesson_in: LessonUpdate, course_owner_id: int
) -> Optional[Lesson]:
    lesson = (
        db.query(Lesson)
        .join(Topic, Lesson.topic_id == Topic.id)
        .join(Course, Topic.course_id == Course.id)
        .filter(Lesson.id == lesson_id, Course.owner_id == course_owner_id)
        .first()
    )
    if not lesson:
        return None
    data = lesson_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(lesson, field, value)
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def delete_lesson(db: Session, lesson_id: int, course_owner_id: int) -> bool:
    lesson = (
        db.query(Lesson)
        .join(Topic, Lesson.topic_id == Topic.id)
        .join(Course, Topic.course_id == Course.id)
        .filter(Lesson.id == lesson_id, Course.owner_id == course_owner_id)
        .first()
    )
    if not lesson:
        return False
    db.delete(lesson)
    db.commit()
    return True


# ============================================================
# Enrollments
# ============================================================

def get_enrollment(db: Session, enrollment_id: int, user_id: int) -> Optional[Enrollment]:
    return (
        db.query(Enrollment)
        .filter(Enrollment.id == enrollment_id, Enrollment.user_id == user_id)
        .first()
    )


def get_enrollment_for_course(
    db: Session, user_id: int, course_id: int
) -> Optional[Enrollment]:
    return (
        db.query(Enrollment)
        .filter(Enrollment.user_id == user_id, Enrollment.course_id == course_id)
        .first()
    )


def list_enrollments(db: Session, user_id: int) -> list[Enrollment]:
    return (
        db.query(Enrollment)
        .options(joinedload(Enrollment.course))
        .filter(Enrollment.user_id == user_id)
        .order_by(Enrollment.enrolled_at.desc())
        .all()
    )


def create_enrollment(db: Session, enrollment_in: EnrollmentCreate, user_id: int) -> Optional[Enrollment]:
    course = get_course_by_id(db, enrollment_in.course_id)
    if not course:
        return None
    # Enrollment is only allowed in published courses, unless the user owns the course.
    if not course.is_published and course.owner_id != user_id:
        return None
    existing = get_enrollment_for_course(db, user_id, enrollment_in.course_id)
    if existing:
        return existing
    db_enrollment = Enrollment(user_id=user_id, course_id=enrollment_in.course_id, status="active")
    db.add(db_enrollment)
    db.commit()
    db.refresh(db_enrollment)
    return db_enrollment


# ============================================================
# Lesson progress
# ============================================================

def get_lesson_progress(
    db: Session, enrollment_id: int, lesson_id: int, user_id: int
) -> Optional[LessonProgress]:
    return (
        db.query(LessonProgress)
        .filter(
            LessonProgress.enrollment_id == enrollment_id,
            LessonProgress.lesson_id == lesson_id,
            LessonProgress.user_id == user_id,
        )
        .first()
    )


def list_lesson_progress(
    db: Session, enrollment_id: int, user_id: int
) -> list[LessonProgress]:
    return (
        db.query(LessonProgress)
        .filter(LessonProgress.enrollment_id == enrollment_id, LessonProgress.user_id == user_id)
        .order_by(LessonProgress.created_at)
        .all()
    )


def mark_lesson_complete(
    db: Session,
    enrollment_id: int,
    lesson_id: int,
    user_id: int,
    progress_in: LessonProgressCreate,
) -> Optional[LessonProgress]:
    enrollment = get_enrollment(db, enrollment_id, user_id)
    if not enrollment:
        return None
    lesson = get_lesson(db, lesson_id)
    if not lesson:
        return None
    progress = get_lesson_progress(db, enrollment_id, lesson_id, user_id)
    now = None
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    if progress is None:
        progress = LessonProgress(
            enrollment_id=enrollment_id,
            user_id=user_id,
            lesson_id=lesson_id,
            status=progress_in.status or "completed",
            completed_at=now if (progress_in.status or "completed") == "completed" else None,
        )
        db.add(progress)
    else:
        progress.status = progress_in.status or "completed"
        if (progress_in.status or "completed") == "completed":
            progress.completed_at = now
        db.add(progress)

    # Touch enrollment last_accessed / last lesson
    enrollment.last_accessed_at = now
    if (progress_in.status or "completed") == "completed":
        enrollment.last_lesson_id = lesson_id
    db.add(enrollment)
    db.commit()
    db.refresh(progress)
    return progress


def get_course_progress(
    db: Session, user_id: int, course_id: int
) -> Optional[dict]:
    enrollment = get_enrollment_for_course(db, user_id, course_id)
    course = get_course_by_id(db, course_id)
    if not course or not enrollment:
        return None

    lessons = (
        db.query(Lesson)
        .join(Topic, Lesson.topic_id == Topic.id)
        .filter(Topic.course_id == course_id, Lesson.is_published == True)  # noqa: E712
        .order_by(Topic.order_index, Topic.title, Lesson.order_index, Lesson.title)
        .all()
    )
    progress_rows = list_lesson_progress(db, enrollment.id, user_id)
    progress_by_lesson = {p.lesson_id: p for p in progress_rows}

    completed = 0
    lesson_summaries = []
    for lesson in lessons:
        progress = progress_by_lesson.get(lesson.id)
        status = progress.status if progress else "not_started"
        if status == "completed":
            completed += 1
        lesson_summaries.append(
            {
                "lesson_id": lesson.id,
                "title": lesson.title,
                "order_index": lesson.order_index,
                "status": status,
                "completed_at": progress.completed_at if progress else None,
                "estimated_minutes": lesson.estimated_minutes,
            }
        )

    total = len(lessons)
    percent = (completed / total * 100.0) if total > 0 else 0.0

    return {
        "course_id": course.id,
        "title": course.title,
        "status": enrollment.status,
        "enrollment_id": enrollment.id,
        "total_lessons": total,
        "completed_lessons": completed,
        "remaining_lessons": total - completed,
        "percent_complete": round(percent, 2),
        "last_lesson_id": enrollment.last_lesson_id,
        "last_accessed_at": enrollment.last_accessed_at,
        "lessons": lesson_summaries,
    }


# ============================================================
# Modules
# ============================================================

def get_module(db: Session, module_id: int) -> Optional[Module]:
    return db.query(Module).filter(Module.id == module_id).first()


def get_module_with_topics(db: Session, module_id: int) -> Optional[Module]:
    return (
        db.query(Module)
        .options(joinedload(Module.topics).joinedload(Topic.lessons))
        .filter(Module.id == module_id)
        .first()
    )


def list_modules_for_course(db: Session, course_id: int) -> list[Module]:
    return (
        db.query(Module)
        .filter(Module.course_id == course_id)
        .order_by(Module.order_index, Module.id)
        .all()
    )


def list_modules_with_topics(db: Session, course_id: int) -> list[Module]:
    return (
        db.query(Module)
        .options(joinedload(Module.topics).joinedload(Topic.lessons))
        .filter(Module.course_id == course_id)
        .order_by(Module.order_index, Module.id)
        .all()
    )


def create_module(db: Session, module_in: ModuleCreate, course_owner_id: int) -> Optional[Module]:
    course = get_course(db, module_in.course_id if hasattr(module_in, 'course_id') else None, course_owner_id)
    # Note: ModuleCreate doesn't have course_id, we need to pass it separately
    return None


def create_module_for_course(db: Session, course_id: int, module_in: ModuleCreate, owner_id: int) -> Optional[Module]:
    course = get_course(db, course_id, owner_id)
    if not course:
        return None
    db_module = Module(course_id=course_id, **module_in.model_dump())
    db.add(db_module)
    db.commit()
    db.refresh(db_module)
    return db_module


def update_module(db: Session, module_id: int, module_in: ModuleUpdate, owner_id: int) -> Optional[Module]:
    module = (
        db.query(Module)
        .join(Course, Module.course_id == Course.id)
        .filter(Module.id == module_id, Course.owner_id == owner_id)
        .first()
    )
    if not module:
        return None
    data = module_in.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(module, field, value)
    module.updated_at = datetime.now(timezone.utc)
    db.add(module)
    db.commit()
    db.refresh(module)
    return module


def delete_module(db: Session, module_id: int, owner_id: int) -> bool:
    module = (
        db.query(Module)
        .join(Course, Module.course_id == Course.id)
        .filter(Module.id == module_id, Course.owner_id == owner_id)
        .first()
    )
    if not module:
        return False
    db.delete(module)
    db.commit()
    return True


def reorder_modules(db: Session, course_id: int, module_ids: list[int], owner_id: int) -> list[Module]:
    """Reorder modules by providing a list of module IDs in the desired order."""
    modules = (
        db.query(Module)
        .join(Course, Module.course_id == Course.id)
        .filter(Module.course_id == course_id, Course.owner_id == owner_id)
        .all()
    )
    if len(modules) != len(module_ids):
        return []
    
    for idx, module_id in enumerate(module_ids):
        module = next((m for m in modules if m.id == module_id), None)
        if module:
            module.order_index = idx
            db.add(module)
    
    db.commit()
    for module in modules:
        db.refresh(module)
    return modules
