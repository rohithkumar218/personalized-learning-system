from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_csrf, require_student
from app.models import CourseFeedback, PlatformFeedback
from app.models.user import User
from app.schemas.feedback import (
    AssessmentFeedbackCreate,
    AssessmentFeedbackRead,
    CourseFeedbackCreate,
    CourseFeedbackRead,
    FeedbackAggregatesRead,
    FeedbackHistoryRead,
    LessonFeedbackCreate,
    LessonFeedbackRead,
    PlatformFeedbackCreate,
    PlatformFeedbackRead,
)
from app.services.feedback import (
    delete_feedback,
    get_feedback_aggregates,
    get_feedback_history,
    get_lesson_feedback,
    submit_assessment_feedback,
    submit_course_feedback,
    submit_lesson_feedback,
    submit_platform_feedback,
    update_assessment_feedback,
    update_course_feedback,
    update_lesson_feedback,
    update_platform_feedback,
)


router = APIRouter(prefix="/feedback", tags=["Student Feedback"])


@router.get("/lesson/{lesson_slug}", response_model=LessonFeedbackRead | None)
def lesson_feedback_detail(
    lesson_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> LessonFeedbackRead | None:
    return get_lesson_feedback(db, user, lesson_slug)


@router.post("/lesson/{lesson_slug}", response_model=LessonFeedbackRead, status_code=status.HTTP_201_CREATED)
def lesson_feedback_submit(
    lesson_slug: str,
    payload: LessonFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> LessonFeedbackRead:
    return submit_lesson_feedback(db, user, lesson_slug, payload)


@router.put("/lesson/{feedback_id}", response_model=LessonFeedbackRead)
def lesson_feedback_update(
    feedback_id: int,
    payload: LessonFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> LessonFeedbackRead:
    return update_lesson_feedback(db, user, feedback_id, payload)


@router.post("/course/{course_slug}", response_model=CourseFeedbackRead, status_code=status.HTTP_201_CREATED)
def course_feedback_submit(
    course_slug: str,
    payload: CourseFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> CourseFeedbackRead:
    return submit_course_feedback(db, user, course_slug, payload)


@router.get("/course/{course_slug}", response_model=CourseFeedbackRead | None)
def course_feedback_detail(
    course_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> CourseFeedbackRead | None:
    from app.models import Course
    course = db.scalar(select(Course).where(Course.slug == course_slug))
    if course is None:
        return None
    row = db.scalar(select(CourseFeedback).where(CourseFeedback.user_id == user.id, CourseFeedback.course_id == course.id))
    if row is None:
        return None
    return CourseFeedbackRead(
        id=row.id, course_id=row.course_id, course_slug=course.slug, course_title=course.title,
        overall_rating=row.overall_rating, content_quality=row.content_quality,
        learning_experience=row.learning_experience, difficulty_level=row.difficulty_level,
        suggestions=row.suggestions, comments=row.comments, moderation_status=row.moderation_status,
        created_at=row.created_at, updated_at=row.updated_at,
    )


@router.put("/course/{feedback_id}", response_model=CourseFeedbackRead)
def course_feedback_update(
    feedback_id: int,
    payload: CourseFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> CourseFeedbackRead:
    return update_course_feedback(db, user, feedback_id, payload)


@router.post("/assessment/{attempt_id}", response_model=AssessmentFeedbackRead, status_code=status.HTTP_201_CREATED)
def assessment_feedback_submit(
    attempt_id: str,
    payload: AssessmentFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> AssessmentFeedbackRead:
    return submit_assessment_feedback(db, user, attempt_id, payload)


@router.put("/assessment/{feedback_id}", response_model=AssessmentFeedbackRead)
def assessment_feedback_update(
    feedback_id: int,
    payload: AssessmentFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> AssessmentFeedbackRead:
    return update_assessment_feedback(db, user, feedback_id, payload)


@router.get("/platform", response_model=PlatformFeedbackRead | None)
def platform_feedback_detail(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> PlatformFeedbackRead | None:
    row = db.scalar(select(PlatformFeedback).where(PlatformFeedback.user_id == user.id))
    if row is None:
        return None
    return PlatformFeedbackRead(
        id=row.id, overall_satisfaction=row.overall_satisfaction,
        interface_usability=row.interface_usability, chat_experience=row.chat_experience,
        personalized_learning=row.personalized_learning, gamification_experience=row.gamification_experience,
        suggestions=row.suggestions, moderation_status=row.moderation_status,
        created_at=row.created_at, updated_at=row.updated_at,
    )


@router.post("/platform", response_model=PlatformFeedbackRead, status_code=status.HTTP_201_CREATED)
def platform_feedback_submit(
    payload: PlatformFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> PlatformFeedbackRead:
    return submit_platform_feedback(db, user, payload)


@router.put("/platform/{feedback_id}", response_model=PlatformFeedbackRead)
def platform_feedback_update(
    feedback_id: int,
    payload: PlatformFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> PlatformFeedbackRead:
    return update_platform_feedback(db, user, feedback_id, payload)


@router.get("/history", response_model=list[FeedbackHistoryRead])
def feedback_history(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[FeedbackHistoryRead]:
    return get_feedback_history(db, user)


@router.delete("/{category}/{feedback_id}", status_code=status.HTTP_204_NO_CONTENT)
def feedback_delete(
    category: str,
    feedback_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> Response:
    delete_feedback(db, user, category, feedback_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/aggregates", response_model=FeedbackAggregatesRead)
def feedback_aggregates(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> FeedbackAggregatesRead:
    return get_feedback_aggregates(db)
