from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin, require_csrf
from app.models import User
from app.schemas.admin import (
    AdminCourseCreate,
    AdminCourseRead,
    AdminCourseUpdate,
    AdminInternshipApplicationListRead,
    AdminInternshipApplicationRead,
    AdminInternshipApplicationStatusUpdate,
    AdminInternshipUpdate,
    AdminLessonCreate,
    AdminLessonUpdate,
    AdminOverviewRead,
    AdminQuestionCreate,
    AdminQuestionRead,
    AdminQuestionUpdate,
    AdminStudentAssessmentHistoryRead,
    AdminStudentDetailRead,
    AdminStudentListRead,
    FeedbackModerationRead,
    FeedbackModerationUpdate,
)
from app.services.admin import (
    ai_monitoring,
    create_course,
    create_lesson,
    create_question,
    get_overview,
    get_student_assessments,
    get_student_detail,
    gamification_stats,
    list_audit,
    list_courses,
    list_feedback,
    list_all_internship_applications,
    list_internship_applications,
    list_internships,
    list_lessons,
    list_questions,
    list_students,
    moderate_feedback,
    set_student_active,
    update_course,
    update_internship,
    update_internship_application,
    update_lesson,
    update_question,
)


router = APIRouter(prefix="/admin", tags=["Administration"])
@router.get("/overview", response_model=AdminOverviewRead)
def admin_overview(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AdminOverviewRead:
    return get_overview(db)


@router.get("/students", response_model=AdminStudentListRead)
def admin_students(
    search: str | None = None,
    learning_level: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AdminStudentListRead:
    return list_students(db, search, learning_level, page, page_size)


@router.get("/students/{student_id}", response_model=AdminStudentDetailRead)
def admin_student_detail(
    student_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AdminStudentDetailRead:
    return get_student_detail(db, student_id)


@router.get("/students/{student_id}/assessments", response_model=AdminStudentAssessmentHistoryRead)
def admin_student_assessments(
    student_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AdminStudentAssessmentHistoryRead:
    return get_student_assessments(db, student_id)


@router.patch("/students/{student_id}/active")
def admin_student_active(
    student_id: int,
    is_active: bool,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> dict[str, object]:
    student = set_student_active(db, admin, student_id, is_active)
    return student.model_dump()


@router.get("/courses", response_model=list[AdminCourseRead])
def admin_courses(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[AdminCourseRead]:
    return list_courses(db)


@router.post("/courses", response_model=AdminCourseRead, status_code=status.HTTP_201_CREATED)
def admin_course_create(
    payload: AdminCourseCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> AdminCourseRead:
    return create_course(db, admin, payload)


@router.patch("/courses/{course_id}", response_model=AdminCourseRead)
def admin_course_update(
    course_id: int,
    payload: AdminCourseUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> AdminCourseRead:
    return update_course(db, admin, course_id, payload)


@router.get("/lessons")
def admin_lessons(
    topic_slug: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[dict[str, object]]:
    return list_lessons(db, topic_slug)


@router.post("/lessons", status_code=status.HTTP_201_CREATED)
def admin_lesson_create(
    payload: AdminLessonCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> dict[str, object]:
    return create_lesson(db, admin, payload)


@router.patch("/lessons/{lesson_id}")
def admin_lesson_update(
    lesson_id: int,
    payload: AdminLessonUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> dict[str, object]:
    return update_lesson(db, admin, lesson_id, payload)
@router.get("/questions", response_model=list[AdminQuestionRead])
def admin_questions(
    assessment_id: int | None = None,
    topic_slug: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[AdminQuestionRead]:
    return list_questions(db, assessment_id, topic_slug)


@router.post("/questions", response_model=AdminQuestionRead, status_code=status.HTTP_201_CREATED)
def admin_question_create(
    payload: AdminQuestionCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> AdminQuestionRead:
    return create_question(db, admin, payload)


@router.patch("/questions/{question_id}", response_model=AdminQuestionRead)
def admin_question_update(
    question_id: int,
    payload: AdminQuestionUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> AdminQuestionRead:
    return update_question(db, admin, question_id, payload)


@router.get("/feedback", response_model=list[FeedbackModerationRead])
def admin_feedback(
    category: str | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[FeedbackModerationRead]:
    return list_feedback(db, category, status_filter)


@router.patch("/feedback/{category}/{feedback_id}", response_model=FeedbackModerationRead)
def admin_feedback_moderate(
    category: str,
    feedback_id: int,
    payload: FeedbackModerationUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> FeedbackModerationRead:
    return moderate_feedback(db, admin, category, feedback_id, payload)


@router.get("/internships")
def admin_internships(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[dict[str, object]]:
    return list_internships(db)


@router.get("/internships/applications", response_model=AdminInternshipApplicationListRead)
def admin_all_internship_applications(
    search: str | None = None,
    status_filter: str | None = None,
    opportunity_id: int | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AdminInternshipApplicationListRead:
    return list_all_internship_applications(db, search, status_filter, opportunity_id, page, page_size)


@router.get("/internships/{opportunity_id}/applications", response_model=list[AdminInternshipApplicationRead])
def admin_internship_applications(
    opportunity_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> list[AdminInternshipApplicationRead]:
    return list_internship_applications(db, opportunity_id)


@router.patch(
    "/internships/{opportunity_id}/applications/{application_id}",
    response_model=AdminInternshipApplicationRead,
)
def admin_internship_application_update(
    opportunity_id: int,
    application_id: int,
    payload: AdminInternshipApplicationStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> AdminInternshipApplicationRead:
    return update_internship_application(db, admin, opportunity_id, application_id, payload)


@router.patch("/internships/{opportunity_id}")
def admin_internship_update(
    opportunity_id: int,
    payload: AdminInternshipUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
    _: None = Depends(require_csrf),
) -> dict[str, object]:
    return update_internship(db, admin, opportunity_id, payload)


@router.get("/gamification")
def admin_gamification(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, object]:
    return gamification_stats(db)


@router.get("/ai-monitoring")
def admin_ai_monitoring(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, object]:
    return ai_monitoring(db)


@router.get("/audit")
def admin_audit(
    action: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict[str, object]:
    return list_audit(db, action, page, page_size)
