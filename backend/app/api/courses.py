from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.schemas.course import (
    CourseCreate, CourseUpdate, CourseRead,
    LessonCreate, LessonUpdate, LessonRead,
    EnrollmentCreate, EnrollmentRead,
    LessonProgressCreate, LessonProgressRead,
    CourseProgressRead,
    ModuleCreate, ModuleUpdate, ModuleRead, ModuleWithTopics,
)
from app.services import course as course_service

router = APIRouter(prefix="/courses", tags=["courses"])


@router.post("", response_model=CourseRead, status_code=status.HTTP_201_CREATED)
def create_course(
    course_in: CourseCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return course_service.create_course(db, course_in, current_user.id)


@router.get("", response_model=List[CourseRead])
def list_courses(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    include_archived: bool = Query(False),
):
    return course_service.get_courses(
        db, current_user.id, skip=skip, limit=limit, include_archived=include_archived
    )


# ============================================================
# Enrollments (static routes must precede /{course_id})
# ============================================================

@router.post("/enrollments", response_model=EnrollmentRead, status_code=status.HTTP_201_CREATED)
def create_enrollment(
    enrollment_in: EnrollmentCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    enrollment = course_service.create_enrollment(db, enrollment_in, current_user.id)
    if not enrollment:
        raise HTTPException(status_code=404, detail="Course not found")
    return enrollment


@router.get("/enrollments", response_model=List[EnrollmentRead])
def list_enrollments(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    return course_service.list_enrollments(db, current_user.id)


@router.get("/enrollments/{enrollment_id}", response_model=EnrollmentRead)
def get_enrollment(
    enrollment_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    enrollment = course_service.get_enrollment(db, enrollment_id, current_user.id)
    if not enrollment:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    return enrollment


# ============================================================
# Public course catalog (discovery for enrolled students)
# ============================================================

@router.get("/public", response_model=List[CourseRead])
def list_public_courses(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    """List published, non-archived courses available for discovery and enrollment."""
    return course_service.list_published_courses(db, skip=skip, limit=limit)


@router.get("/public/{course_id}", response_model=CourseRead)
def get_public_course(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """View a published course's details (syllabus-visible) as any authenticated student."""
    course = course_service.get_course_for_student(db, course_id, current_user.id)
    if not course or not course.is_published:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


# ============================================================
# Catalog discovery by Domain and Track
# ============================================================

@router.get("/domains/{domain_key}/courses", response_model=List[CourseRead], summary="List published courses in a domain.")
def list_courses_by_domain(
    domain_key: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    """List published, non-archived courses classified under an academic domain key."""
    domain = course_service.get_domain_by_key(db, domain_key)
    if domain is None:
        raise HTTPException(status_code=404, detail="Domain not found")
    return course_service.list_published_courses_by_domain(
        db, domain_key, skip=skip, limit=limit
    )


@router.get("/tracks/{domain_key}/{track_key}/courses", response_model=List[CourseRead], summary="List published courses in a track.")
def list_courses_by_track(
    domain_key: str,
    track_key: str,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    """List published, non-archived courses belonging to a track within a domain."""
    track = course_service.get_track_by_key(db, domain_key, track_key)
    if track is None:
        raise HTTPException(status_code=404, detail="Track not found")
    return course_service.list_published_courses_by_track(
        db, track.id, skip=skip, limit=limit
    )


# ============================================================
# Publishing (course owners only)
# ============================================================

@router.post("/{course_id}/publish", response_model=CourseRead)
def publish_course_route(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    db_course = course_service.publish_course(db, course_id, current_user.id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")
    return db_course


@router.post("/{course_id}/unpublish", response_model=CourseRead)
def unpublish_course_route(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    db_course = course_service.unpublish_course(db, course_id, current_user.id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")
    return db_course


@router.get("/{course_id}", response_model=CourseRead)
def get_course(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    db_course = course_service.get_course_for_student(db, course_id, current_user.id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")
    return db_course


@router.put("/{course_id}", response_model=CourseRead)
def update_course(
    course_id: int,
    course_in: CourseUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    db_course = course_service.update_course(db, course_id, course_in, current_user.id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")
    return db_course


@router.patch("/{course_id}/archive", response_model=CourseRead)
def archive_course(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    db_course = course_service.archive_course(db, course_id, current_user.id)
    if not db_course:
        raise HTTPException(status_code=404, detail="Course not found")
    return db_course


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    success = course_service.delete_course(db, course_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Course not found")
    return None


# ============================================================
# Lessons (course content)
# ============================================================

@router.get("/{course_id}/lessons", response_model=List[LessonRead])
def list_course_lessons(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    include_unpublished: bool = Query(False),
):
    course = course_service.get_course_for_content(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    # Only the course owner may list unpublished lessons.
    if not include_unpublished or course.owner_id != current_user.id:
        include_unpublished = False
    return course_service.list_lessons_for_course(
        db, course_id, include_unpublished=include_unpublished
    )


@router.get("/{course_id}/lessons/{lesson_id}", response_model=LessonRead)
def get_course_lesson(
    course_id: int,
    lesson_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course_for_content(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    lesson = course_service.get_lesson_with_topic(db, lesson_id)
    if not lesson or lesson.topic.course_id != course_id:
        raise HTTPException(status_code=404, detail="Lesson not found")
    if not lesson.is_published and course.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return lesson


@router.post("/{course_id}/lessons", response_model=LessonRead, status_code=status.HTTP_201_CREATED)
def create_lesson(
    course_id: int,
    lesson_in: LessonCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    lesson = course_service.create_lesson(db, lesson_in, current_user.id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Topic not found")
    return lesson


@router.patch("/{course_id}/lessons/{lesson_id}", response_model=LessonRead)
def update_lesson(
    course_id: int,
    lesson_id: int,
    lesson_in: LessonUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    lesson = course_service.update_lesson(db, lesson_id, lesson_in, current_user.id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return lesson


@router.delete("/{course_id}/lessons/{lesson_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lesson(
    course_id: int,
    lesson_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    success = course_service.delete_lesson(db, lesson_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return None


# ============================================================
# Modules (course structure)
# ============================================================

@router.get("/{course_id}/modules", response_model=List[ModuleRead])
def list_modules(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course_for_content(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course_service.list_modules_for_course(db, course_id)


@router.get("/{course_id}/modules/with-topics", response_model=List[ModuleWithTopics])
def list_modules_with_topics(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course_for_content(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course_service.list_modules_with_topics(db, course_id)


@router.post("/{course_id}/modules", response_model=ModuleRead, status_code=status.HTTP_201_CREATED)
def create_module(
    course_id: int,
    module_in: ModuleCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    module = course_service.create_module_for_course(db, course_id, module_in, current_user.id)
    if not module:
        raise HTTPException(status_code=422, detail="Could not create module")
    return module


@router.patch("/{course_id}/modules/{module_id}", response_model=ModuleRead)
def update_module(
    course_id: int,
    module_id: int,
    module_in: ModuleUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    module = course_service.update_module(db, module_id, module_in, current_user.id)
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    return module


@router.delete("/{course_id}/modules/{module_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_module(
    course_id: int,
    module_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    success = course_service.delete_module(db, module_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Module not found")
    return None


@router.post("/{course_id}/modules/reorder", response_model=List[ModuleRead])
def reorder_modules(
    course_id: int,
    module_ids: List[int],
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    modules = course_service.reorder_modules(db, course_id, module_ids, current_user.id)
    if not modules:
        raise HTTPException(status_code=422, detail="Could not reorder modules")
    return modules


# ============================================================
# Lesson progress
# ============================================================

@router.post(
    "/enrollments/{enrollment_id}/lessons/{lesson_id}/complete",
    response_model=LessonProgressRead,
    status_code=status.HTTP_201_CREATED,
)
def complete_lesson(
    enrollment_id: int,
    lesson_id: int,
    progress_in: LessonProgressCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    progress = course_service.mark_lesson_complete(
        db, enrollment_id, lesson_id, current_user.id, progress_in
    )
    if not progress:
        raise HTTPException(status_code=404, detail="Enrollment or lesson not found")
    return progress


@router.get("/{course_id}/progress", response_model=CourseProgressRead)
def get_course_progress(
    course_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    course = course_service.get_course_for_student(db, course_id, current_user.id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    progress = course_service.get_course_progress(db, current_user.id, course_id)
    if progress is None:
        # No enrollment yet: return an empty progress rollup.
        return CourseProgressRead(
            course_id=course.id,
            title=course.title,
            status="not_enrolled",
            total_lessons=0,
            completed_lessons=0,
            remaining_lessons=0,
            percent_complete=0.0,
        )
    return progress
