from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_csrf, require_student
from app.models import User
from app.schemas.learning import (
    CourseCatalogRead,
    ExerciseAttemptCreate,
    ExerciseAttemptRead,
    LearningCourseRead,
    LearningProgressRead,
    LessonBookmarkRead,
    LessonReadingProgressRead,
    LessonReadingProgressUpdate,
    LessonRead,
    TopicAssessmentAnswerUpdate,
    TopicAssessmentAttemptRead,
    TopicAssessmentHistoryRead,
    TopicAssessmentRecommendationRead,
    TopicAssessmentResultRead,
    TopicAssessmentStartRead,
)
from app.schemas.adaptive import LearningPathRead, LessonProgressUpdate
from app.services.learning import (
    get_course_catalog,
    get_learning_course,
    get_learning_progress,
    get_lesson,
    get_lesson_bookmarks,
    set_lesson_bookmark,
    submit_lesson_exercise,
    update_lesson_reading_progress,
)
from app.services.industry_catalog import get_industry_catalog_metadata
from app.services.adaptive import update_lesson_progress
from app.services.topic_assessments import (
    get_topic_assessment_attempt,
    get_topic_assessment_history,
    get_topic_assessment_recommendation,
    get_topic_assessment_result,
    save_topic_assessment_answer,
    start_topic_assessment,
    submit_topic_assessment,
)


router = APIRouter(prefix="/learning", tags=["Learning and Topic Assessments"])


@router.get("/catalog", response_model=list[CourseCatalogRead])
def course_catalog(db: Session = Depends(get_db)) -> list[CourseCatalogRead]:
    return get_course_catalog(db)


@router.get("/paths")
def learning_paths_and_categories(db: Session = Depends(get_db)) -> dict[str, object]:
    return get_industry_catalog_metadata(db)


@router.get("/courses/{course_slug}", response_model=LearningCourseRead)
def course_detail(
    course_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> LearningCourseRead:
    return get_learning_course(db, user, course_slug)


@router.get("/lessons/{lesson_slug}", response_model=LessonRead)
def lesson_detail(
    lesson_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> LessonRead:
    return get_lesson(db, user, lesson_slug)


@router.patch(
    "/lessons/{lesson_slug}/progress",
    response_model=LearningPathRead,
)
def save_lesson_progress(
    lesson_slug: str,
    payload: LessonProgressUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> LearningPathRead:
    return update_lesson_progress(
        db,
        user,
        lesson_slug,
        payload.status,
        allow_unplanned=True,
    )


@router.patch(
    "/lessons/{lesson_slug}/reading-progress",
    response_model=LessonReadingProgressRead,
)
def save_reading_progress(
    lesson_slug: str,
    payload: LessonReadingProgressUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> LessonReadingProgressRead:
    return update_lesson_reading_progress(
        db,
        user,
        lesson_slug,
        payload.last_section_slug,
        payload.progress_percent,
    )


@router.put(
    "/lessons/{lesson_slug}/bookmark",
    status_code=status.HTTP_204_NO_CONTENT,
)
def bookmark_lesson(
    lesson_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> Response:
    set_lesson_bookmark(db, user, lesson_slug, True)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/lessons/{lesson_slug}/bookmark",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_lesson_bookmark(
    lesson_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> Response:
    set_lesson_bookmark(db, user, lesson_slug, False)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/bookmarks", response_model=list[LessonBookmarkRead])
def bookmarks(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[LessonBookmarkRead]:
    return get_lesson_bookmarks(db, user)


@router.post(
    "/exercises/{exercise_slug}/attempts",
    response_model=ExerciseAttemptRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_exercise(
    exercise_slug: str,
    payload: ExerciseAttemptCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> ExerciseAttemptRead:
    return submit_lesson_exercise(db, user, exercise_slug, payload.selected_option_index)


@router.get("/progress", response_model=LearningProgressRead)
def learning_progress(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> LearningProgressRead:
    return get_learning_progress(db, user)


@router.get(
    "/topics/{topic_slug}/assessment",
    response_model=TopicAssessmentRecommendationRead,
)
def topic_assessment_recommendation(
    topic_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> TopicAssessmentRecommendationRead:
    return get_topic_assessment_recommendation(db, user, topic_slug)


@router.get(
    "/topics/{topic_slug}/assessment/history",
    response_model=TopicAssessmentHistoryRead,
)
def topic_assessment_history(
    topic_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> TopicAssessmentHistoryRead:
    return get_topic_assessment_history(db, user, topic_slug)


@router.post(
    "/topics/{topic_slug}/assessment/start",
    response_model=TopicAssessmentStartRead,
    status_code=status.HTTP_201_CREATED,
)
def start_topic_quiz(
    topic_slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> TopicAssessmentStartRead:
    return start_topic_assessment(db, user, topic_slug)


@router.get(
    "/assessment-attempts/{attempt_id}",
    response_model=TopicAssessmentAttemptRead,
)
def topic_quiz_attempt(
    attempt_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> TopicAssessmentAttemptRead:
    return get_topic_assessment_attempt(db, user, attempt_id)


@router.put(
    "/assessment-attempts/{attempt_id}/answers/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def save_topic_quiz_answer(
    attempt_id: str,
    question_id: int,
    payload: TopicAssessmentAnswerUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> Response:
    save_topic_assessment_answer(
        db,
        user,
        attempt_id,
        question_id,
        payload.selected_option_index,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/assessment-attempts/{attempt_id}/submit",
    response_model=TopicAssessmentResultRead,
)
def submit_topic_quiz(
    attempt_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> TopicAssessmentResultRead:
    return submit_topic_assessment(db, user, attempt_id)


@router.get(
    "/assessment-attempts/{attempt_id}/result",
    response_model=TopicAssessmentResultRead,
)
def topic_quiz_result(
    attempt_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> TopicAssessmentResultRead:
    return get_topic_assessment_result(db, user, attempt_id)
