from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AdminAuditLog,
    Assessment,
    AssessmentQuestion,
    AssessmentResult,
    ChatConversation,
    ChatMessage,
    Course,
    CourseFeedback,
    GamificationProfile,
    InternshipApplication,
    InternshipOpportunity,
    LearnerProficiency,
    LearningActivityDate,
    LearningTopic,
    Lesson,
    LessonProgress,
    PlatformFeedback,
    StudentAchievement,
    StudentChallenge,
    TopicAssessmentAttempt,
    TopicPerformance,
    User,
    XPTransaction,
)
from app.models.adaptive import LearningPath
from app.models.feedback import AssessmentFeedback, LessonFeedback
from app.models.learning import course_topics
from app.schemas.admin import (
    AdminAuditRead,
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
    AdminStudentRead,
    FeedbackModerationRead,
    FeedbackModerationUpdate,
)


def audit(
    db: Session,
    admin: User,
    action: str,
    resource_type: str,
    resource_id: str,
    result: str,
    details: str | None = None,
) -> None:
    db.add(AdminAuditLog(
        admin_user_id=admin.id,
        admin_name=admin.full_name,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        result=result,
        details=details,
    ))
def _build_chart_series(db: Session) -> dict[str, list[dict[str, object]]]:
    topic_rows = db.execute(
        select(
            TopicPerformance.topic_name,
            func.avg(TopicPerformance.score_percent).label("avg_score"),
            func.count(TopicPerformance.id).label("samples"),
        )
        .group_by(TopicPerformance.topic_slug, TopicPerformance.topic_name)
        .order_by(TopicPerformance.topic_name)
    ).all()
    topic_performance_chart = [
        {
            "topic": row.topic_name,
            "average_score": round(float(row.avg_score), 1) if row.avg_score is not None else 0.0,
            "samples": int(row.samples),
        }
        for row in topic_rows
    ]

    diagnostic_count = db.scalar(select(func.count(AssessmentResult.id))) or 0
    topic_attempt_count = db.scalar(
        select(func.count(TopicAssessmentAttempt.id)).where(
            TopicAssessmentAttempt.status.in_(("submitted", "expired"))
        )
    ) or 0
    assessment_attempts_chart = [
        {"category": "Diagnostic", "attempts": int(diagnostic_count)},
        {"category": "Topic Checks", "attempts": int(topic_attempt_count)},
    ]

    app_rows = db.execute(
        select(InternshipApplication.status, func.count(InternshipApplication.id))
        .group_by(InternshipApplication.status)
        .order_by(InternshipApplication.status)
    ).all()
    application_status_chart = [
        {"status": app_status, "count": int(count)}
        for app_status, count in app_rows
    ]

    feedback_rows: list[tuple[str, str]] = []
    for model in (LessonFeedback, CourseFeedback, AssessmentFeedback, PlatformFeedback):
        for status_val, count in db.execute(
            select(model.moderation_status, func.count(model.id)).group_by(model.moderation_status)
        ).all():
            feedback_rows.append((status_val, int(count)))
    totals_by_status: dict[str, int] = {"visible": 0, "pending": 0, "hidden": 0}
    for status_val, count in feedback_rows:
        totals_by_status[status_val] = totals_by_status.get(status_val, 0) + count
    feedback_moderation_chart = [
        {"status": key, "count": val}
        for key, val in totals_by_status.items()
    ]

    return {
        "topic_performance_chart": topic_performance_chart,
        "assessment_attempts_chart": assessment_attempts_chart,
        "application_status_chart": application_status_chart,
        "feedback_moderation_chart": feedback_moderation_chart,
    }


def get_overview(db: Session) -> AdminOverviewRead:
    total_students = db.scalar(select(func.count(User.id)).where(User.role == "student")) or 0
    cutoff = datetime.now(timezone.utc).date() - timedelta(days=30)
    active_students = len(set(
        db.scalars(
            select(LearningActivityDate.user_id).where(
                LearningActivityDate.activity_date >= cutoff
            )
        ).all()
    ))
    total_courses = db.scalar(select(func.count(Course.id))) or 0
    total_lessons = db.scalar(select(func.count(Lesson.id))) or 0
    diagnostic_attempts = db.scalar(select(func.count(AssessmentResult.id))) or 0
    topic_attempts = db.scalar(
        select(func.count(TopicAssessmentAttempt.id)).where(
            TopicAssessmentAttempt.status.in_(("submitted", "expired"))
        )
    ) or 0
    average_diagnostic = db.scalar(select(func.avg(AssessmentResult.score_percent)))
    average_topic = db.scalar(
        select(func.avg(TopicAssessmentAttempt.score_percent)).where(
            TopicAssessmentAttempt.status.in_(("submitted", "expired"))
        )
    )
    averages = [float(value) for value in (average_diagnostic, average_topic) if value is not None]
    average_assessment = sum(averages) / len(averages) if averages else None
    total_xp = db.scalar(select(func.coalesce(func.sum(GamificationProfile.total_xp), 0))) or 0
    achievements = db.scalar(select(func.count(StudentAchievement.id))) or 0
    feedback_count = sum([
        db.scalar(select(func.count(LessonFeedback.id))) or 0,
        db.scalar(select(func.count(CourseFeedback.id))) or 0,
        db.scalar(select(func.count(AssessmentFeedback.id))) or 0,
        db.scalar(select(func.count(PlatformFeedback.id))) or 0,
    ])
    rating_values = [
        db.scalar(select(func.avg(LessonFeedback.rating))),
        db.scalar(select(func.avg(CourseFeedback.overall_rating))),
        db.scalar(select(func.avg(AssessmentFeedback.experience_rating))),
        db.scalar(select(func.avg(PlatformFeedback.overall_satisfaction))),
    ]
    ratings = [float(value) for value in rating_values if value is not None]
    average_feedback = sum(ratings) / len(ratings) if ratings else None
    active_internships = db.scalar(
        select(func.count(InternshipOpportunity.id)).where(
            InternshipOpportunity.status == "active"
        )
    ) or 0
    applications = db.scalar(select(func.count(InternshipApplication.id))) or 0
    charts = _build_chart_series(db)
    return AdminOverviewRead(
        total_students=total_students,
        active_students_30d=active_students,
        total_courses=total_courses,
        total_lessons=total_lessons,
        total_assessment_attempts=diagnostic_attempts + topic_attempts,
        average_assessment_score=average_assessment,
        total_xp_awarded=int(total_xp),
        achievements_unlocked=achievements,
        feedback_submissions=feedback_count,
        average_feedback_rating=average_feedback,
        active_internships=active_internships,
        total_applications=applications,
        **charts,
    )
def _build_student_read(db: Session, user: User) -> AdminStudentRead:
    latest_path = db.scalar(
        select(LearningPath).where(
            LearningPath.user_id == user.id,
            LearningPath.is_current.is_(True),
        )
    )
    level = latest_path.overall_proficiency_level if latest_path else None
    profile = db.get(GamificationProfile, user.id)
    completed = db.scalar(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == user.id,
            LessonProgress.status == "completed",
        )
    ) or 0
    return AdminStudentRead(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        is_active=user.is_active,
        role=user.role,
        created_at=user.created_at,
        overall_level=level,
        total_xp=profile.total_xp if profile else 0,
        current_streak=profile.current_streak if profile else 0,
        completed_lessons=completed,
    )


def list_students(
    db: Session,
    search: str | None,
    learning_level: str | None,
    page: int,
    page_size: int,
) -> AdminStudentListRead:
    query = select(User).where(User.role == "student")
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where((User.full_name.ilike(pattern)) | (User.email.ilike(pattern)))
    students = db.scalars(query.order_by(User.created_at.desc(), User.id.desc())).all()
    items = []
    for user in students:
        summary = _build_student_read(db, user)
        if learning_level and summary.overall_level != learning_level:
            continue
        items.append(summary)
    total = len(items)
    start = (page - 1) * page_size
    return AdminStudentListRead(
        items=items[start:start + page_size],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_student_detail(db: Session, student_id: int) -> AdminStudentDetailRead:
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    summary = _build_student_read(db, student)
    gam_profile = db.get(GamificationProfile, student.id)
    in_progress = db.scalar(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == student.id,
            LessonProgress.status == "in_progress",
        )
    ) or 0
    achievements_count = db.scalar(
        select(func.count(StudentAchievement.id)).where(StudentAchievement.user_id == student.id)
    ) or 0
    proficiencies = db.scalars(
        select(LearnerProficiency).where(LearnerProficiency.user_id == student.id).order_by(LearnerProficiency.topic_slug)
    ).all()
    topic_names = {
        topic.slug: topic.name
        for topic in db.scalars(select(LearningTopic)).all()
    }
    active_lessons = db.scalars(
        select(Lesson).where(Lesson.is_active.is_(True)).order_by(Lesson.topic_slug, Lesson.sequence)
    ).all()
    progress_rows = db.scalars(
        select(LessonProgress).where(LessonProgress.user_id == student.id)
    ).all()
    completed_ids = {row.lesson_id for row in progress_rows if row.status == "completed"}
    completed_titles = [lesson.title for lesson in active_lessons if lesson.id in completed_ids]
    pending_titles = [lesson.title for lesson in active_lessons if lesson.id not in completed_ids]
    total_lesson_count = len(active_lessons)
    progress_pct = round((len(completed_titles) / total_lesson_count) * 100, 1) if total_lesson_count else 0.0
    return AdminStudentDetailRead(
        student=summary,
        educational_qualification=student.profile.educational_qualification if student.profile else None,
        learning_interests=list(student.profile.learning_interests) if student.profile else [],
        learning_goals=student.profile.learning_goals if student.profile else None,
        longest_streak=gam_profile.longest_streak if gam_profile else 0,
        in_progress_lessons=int(in_progress),
        pending_lessons=len(pending_titles),
        total_lessons=total_lesson_count,
        course_progress_percent=progress_pct,
        completed_lesson_titles=completed_titles,
        pending_lesson_titles=pending_titles,
        achievements_count=int(achievements_count),
        topic_proficiencies=[
            {
                "topic_slug": row.topic_slug,
                "topic_name": topic_names.get(row.topic_slug, row.topic_slug),
                "score_percent": float(row.score_percent) if row.score_percent is not None else None,
                "classification": row.classification,
                "recommended_difficulty": row.recommended_difficulty,
                "needs_revision": row.needs_revision,
                "ready_for_advancement": row.ready_for_advancement,
            }
            for row in proficiencies
        ],
    )


def get_student_assessments(db: Session, student_id: int) -> AdminStudentAssessmentHistoryRead:
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    diagnostic_rows = db.scalars(
        select(AssessmentResult)
        .where(AssessmentResult.user_id == student.id)
        .order_by(AssessmentResult.submitted_at.desc(), AssessmentResult.id.desc())
    ).all()
    topic_attempts = db.scalars(
        select(TopicAssessmentAttempt)
        .where(TopicAssessmentAttempt.user_id == student.id)
        .order_by(TopicAssessmentAttempt.started_at.desc())
    ).all()
    perf_rows = db.scalars(
        select(TopicPerformance)
        .where(TopicPerformance.user_id == student.id)
        .order_by(TopicPerformance.id.desc())
    ).all()
    return AdminStudentAssessmentHistoryRead(
        diagnostic_results=[
            {
                "id": row.id,
                "session_id": row.session_id,
                "total_questions": row.total_questions,
                "attempted_questions": row.attempted_questions,
                "correct_answers": row.correct_answers,
                "score_percent": float(row.score_percent),
                "proficiency_level": row.proficiency_level,
                "submitted_at": row.submitted_at.isoformat(),
            }
            for row in diagnostic_rows
        ],
        topic_attempts=[
            {
                "id": row.id,
                "topic_assessment_id": row.topic_assessment_id,
                "attempt_number": row.attempt_number,
                "status": row.status,
                "score_percent": float(row.score_percent) if row.score_percent is not None else None,
                "passed": row.passed,
                "proficiency_classification": row.proficiency_classification,
                "started_at": row.started_at.isoformat(),
                "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
            }
            for row in topic_attempts
        ],
        topic_performance=[
            {
                "id": row.id,
                "result_id": row.result_id,
                "topic_slug": row.topic_slug,
                "topic_name": row.topic_name,
                "score_percent": float(row.score_percent),
                "performance": row.performance,
                "correct_answers": row.correct_answers,
                "total_questions": row.total_questions,
            }
            for row in perf_rows
        ],
    )


def set_student_active(db: Session, admin: User, student_id: int, is_active: bool) -> AdminStudentRead:
    student = db.get(User, student_id)
    if student is None or student.role != "student":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    student.is_active = is_active
    if not is_active:
        student.auth_version += 1
    db.commit()
    db.refresh(student)
    audit(db, admin, "student_status_changed", "student", str(student.id), "success", f"is_active={is_active}")
    db.commit()
    return _build_student_read(db, student)
def _course_topic_slugs(db: Session, course_id: int) -> list[str]:
    return list(
        db.execute(
            select(course_topics.c.topic_slug).where(course_topics.c.course_id == course_id)
        ).scalars()
    )


def _to_course_read(db: Session, course: Course) -> AdminCourseRead:
    return AdminCourseRead(
        id=course.id,
        slug=course.slug,
        title=course.title,
        summary=course.summary,
        level_range=course.level_range,
        estimated_minutes=course.estimated_minutes,
        is_active=course.is_active,
        topic_slugs=_course_topic_slugs(db, course.id),
    )


def list_courses(db: Session) -> list[AdminCourseRead]:
    return [
        _to_course_read(db, course)
        for course in db.scalars(select(Course).order_by(Course.title)).all()
    ]


def create_course(db: Session, admin: User, payload: AdminCourseCreate) -> AdminCourseRead:
    existing = db.scalar(select(Course).where(Course.slug == payload.slug))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A course with this slug already exists.")
    for slug in payload.topic_slugs:
        if db.get(LearningTopic, slug) is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unknown learning topic: {slug}")
    course = Course(
        slug=payload.slug,
        title=payload.title,
        summary=payload.summary,
        level_range=payload.level_range,
        estimated_minutes=payload.estimated_minutes,
        is_active=payload.is_active,
    )
    db.add(course)
    try:
        db.flush()
        for slug in dict.fromkeys(payload.topic_slugs):
            db.execute(course_topics.insert().values(course_id=course.id, topic_slug=slug))
        audit(db, admin, "course_created", "course", str(course.id), "success", f"slug={course.slug}")
        db.commit()
        db.refresh(course)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not create course due to duplicate slug.") from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return _to_course_read(db, course)


def update_course(db: Session, admin: User, course_id: int, payload: AdminCourseUpdate) -> AdminCourseRead:
    course = db.get(Course, course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")
    changes = payload.model_dump(exclude_unset=True)
    topic_slugs = changes.pop("topic_slugs", None)
    for field, value in changes.items():
        setattr(course, field, value)
    if topic_slugs is not None:
        for slug in topic_slugs:
            if db.get(LearningTopic, slug) is None:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unknown learning topic: {slug}")
        db.execute(course_topics.delete().where(course_topics.c.course_id == course.id))
        for slug in dict.fromkeys(topic_slugs):
            db.execute(course_topics.insert().values(course_id=course.id, topic_slug=slug))
    audit(db, admin, "course_updated", "course", str(course.id), "success", "Course fields updated.")
    db.commit()
    db.refresh(course)
    return _to_course_read(db, course)


def _lesson_to_dict(lesson: Lesson) -> dict[str, object]:
    return {
        "id": lesson.id,
        "slug": lesson.slug,
        "title": lesson.title,
        "summary": lesson.summary,
        "content": lesson.content,
        "topic_slug": lesson.topic_slug,
        "difficulty": lesson.difficulty,
        "sequence": lesson.sequence,
        "estimated_minutes": lesson.estimated_minutes,
        "learning_objectives": list(lesson.learning_objectives),
        "practice_exercises": list(lesson.practice_exercises),
        "assessment_recommendation": lesson.assessment_recommendation,
        "is_active": lesson.is_active,
        "prerequisite_ids": [item.id for item in lesson.prerequisites],
    }


def list_lessons(db: Session, topic_slug: str | None = None) -> list[dict[str, object]]:
    query = select(Lesson).options(selectinload(Lesson.prerequisites)).order_by(Lesson.topic_slug, Lesson.sequence)
    if topic_slug:
        query = query.where(Lesson.topic_slug == topic_slug)
    return [_lesson_to_dict(lesson) for lesson in db.scalars(query).all()]


def create_lesson(db: Session, admin: User, payload: AdminLessonCreate) -> dict[str, object]:
    if db.scalar(select(Lesson).where(Lesson.slug == payload.slug)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A lesson with this slug already exists.")
    if db.get(LearningTopic, payload.topic_slug) is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unknown learning topic.")
    seq_exists = db.scalar(
        select(Lesson.id).where(Lesson.topic_slug == payload.topic_slug, Lesson.sequence == payload.sequence)
    )
    if seq_exists is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A lesson with this sequence already exists in the topic.")

    prereqs: list[Lesson] = []
    for prereq_id in dict.fromkeys(payload.prerequisite_ids):
        prereq = db.get(Lesson, prereq_id)
        if prereq is None:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unknown prerequisite lesson: {prereq_id}")
        prereqs.append(prereq)

    lesson = Lesson(
        slug=payload.slug,
        topic_slug=payload.topic_slug,
        title=payload.title,
        summary=payload.summary,
        content=payload.content,
        difficulty=payload.difficulty,
        sequence=payload.sequence,
        learning_objectives=payload.learning_objectives,
        practice_exercises=payload.practice_exercises,
        assessment_recommendation=payload.assessment_recommendation,
        estimated_minutes=payload.estimated_minutes,
        is_active=payload.is_active,
        prerequisites=prereqs,
    )
    db.add(lesson)
    try:
        audit(db, admin, "lesson_created", "lesson", payload.slug, "success", f"topic={payload.topic_slug}")
        db.commit()
        db.refresh(lesson)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Lesson slug or sequence conflict.") from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return _lesson_to_dict(lesson)


def update_lesson(db: Session, admin: User, lesson_id: int, payload: AdminLessonUpdate) -> dict[str, object]:
    lesson = db.scalar(select(Lesson).options(selectinload(Lesson.prerequisites)).where(Lesson.id == lesson_id))
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")
    progress_count = db.scalar(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.lesson_id == lesson.id,
            LessonProgress.status == "completed",
        )
    ) or 0
    if payload.is_active is False and progress_count:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This lesson has completed student progress. Archive it instead of deleting or it may break learning history.",
        )

    changes = payload.model_dump(exclude_unset=True)
    prereq_ids = changes.pop("prerequisite_ids", None)
    if "sequence" in changes and changes["sequence"] != lesson.sequence:
        conflict = db.scalar(
            select(Lesson.id).where(
                Lesson.topic_slug == lesson.topic_slug,
                Lesson.sequence == changes["sequence"],
                Lesson.id != lesson.id,
            )
        )
        if conflict is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Another lesson in this topic already uses that sequence.")

    for field, value in changes.items():
        setattr(lesson, field, value)

    if prereq_ids is not None:
        prereqs: list[Lesson] = []
        for prereq_id in dict.fromkeys(prereq_ids):
            if prereq_id == lesson.id:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A lesson cannot be a prerequisite of itself.")
            prereq = db.get(Lesson, prereq_id)
            if prereq is None:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unknown prerequisite lesson: {prereq_id}")
            prereqs.append(prereq)
        lesson.prerequisites = prereqs

    audit(db, admin, "lesson_updated", "lesson", str(lesson.id), "success", "Lesson fields updated.")
    try:
        db.commit()
        db.refresh(lesson)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Could not update lesson due to constraint conflict.") from None
    return _lesson_to_dict(lesson)
def _question_to_read(item: AssessmentQuestion) -> AdminQuestionRead:
    return AdminQuestionRead(
        id=item.id,
        assessment_id=item.assessment_id,
        question_key=item.question_key,
        topic_slug=item.topic_slug,
        topic_name=item.topic_name,
        question_text=item.question_text,
        options=list(item.options),
        correct_option_index=item.correct_option_index,
        difficulty=item.difficulty,
        marks=item.marks,
        explanation=item.explanation,
        is_active=item.is_active,
    )


def list_questions(db: Session, assessment_id: int | None = None, topic_slug: str | None = None) -> list[AdminQuestionRead]:
    query = select(AssessmentQuestion).order_by(AssessmentQuestion.topic_slug, AssessmentQuestion.id)
    if assessment_id is not None:
        query = query.where(AssessmentQuestion.assessment_id == assessment_id)
    if topic_slug:
        query = query.where(AssessmentQuestion.topic_slug == topic_slug)
    return [_question_to_read(item) for item in db.scalars(query).all()]


def create_question(db: Session, admin: User, payload: AdminQuestionCreate) -> AdminQuestionRead:
    if payload.correct_option_index >= len(payload.options):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Correct answer index is outside the provided options.",
        )
    assessment_id = payload.assessment_id
    if assessment_id is None:
        default_assessment = db.scalar(select(Assessment).order_by(Assessment.id))
        if default_assessment is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No assessment found to attach question.")
        assessment_id = default_assessment.id
    elif db.get(Assessment, assessment_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    key = payload.question_key or f"{payload.topic_slug}-{uuid4().hex[:8]}"
    question = AssessmentQuestion(
        assessment_id=assessment_id,
        question_key=key,
        topic_slug=payload.topic_slug,
        topic_name=payload.topic_name,
        question_text=payload.question_text,
        options=payload.options,
        correct_option_index=payload.correct_option_index,
        difficulty=payload.difficulty,
        marks=payload.marks,
        explanation=payload.explanation,
        is_active=payload.is_active,
    )
    db.add(question)
    try:
        audit(db, admin, "assessment_question_created", "assessment_question", key, "success", f"topic={payload.topic_slug}")
        db.commit()
        db.refresh(question)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A question with this key already exists for the assessment.") from None
    return _question_to_read(question)


def update_question(db: Session, admin: User, question_id: int, payload: AdminQuestionUpdate) -> AdminQuestionRead:
    question = db.get(AssessmentQuestion, question_id)
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
    values = payload.model_dump(exclude_unset=True)
    next_options = values.get("options", question.options)
    next_correct = values.get("correct_option_index", question.correct_option_index)
    if next_correct >= len(next_options):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Correct answer index is outside the updated options.")
    for field, value in values.items():
        setattr(question, field, value)
    audit(
        db,
        admin,
        "assessment_question_updated",
        "assessment_question",
        str(question.id),
        "success",
        "Question metadata/options updated; historical results are preserved.",
    )
    db.commit()
    db.refresh(question)
    return _question_to_read(question)


def list_feedback(db: Session, category: str | None = None, status_filter: str | None = None) -> list[FeedbackModerationRead]:
    rows = []
    sources = [
        ("lesson", LessonFeedback),
        ("course", CourseFeedback),
        ("assessment", AssessmentFeedback),
        ("platform", PlatformFeedback),
    ]
    for source_category, model in sources:
        if category and category != source_category:
            continue
        query = select(model)
        if status_filter:
            query = query.where(model.moderation_status == status_filter)
        for item in db.scalars(query.order_by(model.created_at.desc())).all():
            rating = getattr(
                item,
                "rating",
                getattr(item, "overall_rating", getattr(item, "experience_rating", getattr(item, "overall_satisfaction", None))),
            )
            comments = getattr(item, "comments", getattr(item, "suggestions", None))
            rows.append(FeedbackModerationRead(
                id=item.id,
                category=source_category,
                rating=rating,
                comments=comments,
                moderation_status=item.moderation_status,
                created_at=item.created_at,
                updated_at=item.updated_at,
            ))
    rows.sort(key=lambda item: item.updated_at, reverse=True)
    return rows


def moderate_feedback(
    db: Session,
    admin: User,
    category: str,
    feedback_id: int,
    payload: FeedbackModerationUpdate,
) -> FeedbackModerationRead:
    model = {
        "lesson": LessonFeedback,
        "course": CourseFeedback,
        "assessment": AssessmentFeedback,
        "platform": PlatformFeedback,
    }.get(category)
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback category not found.")
    item = db.get(model, feedback_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found.")
    item.moderation_status = payload.moderation_status
    audit(db, admin, "feedback_moderated", category, str(item.id), "success", f"status={payload.moderation_status}")
    db.commit()
    db.refresh(item)
    rating = getattr(
        item,
        "rating",
        getattr(item, "overall_rating", getattr(item, "experience_rating", getattr(item, "overall_satisfaction", None))),
    )
    comments = getattr(item, "comments", getattr(item, "suggestions", None))
    return FeedbackModerationRead(
        id=item.id,
        category=category,
        rating=rating,
        comments=comments,
        moderation_status=item.moderation_status,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def list_internships(db: Session) -> list[dict[str, object]]:
    from app.models.career import SavedOpportunity
    saved_counts = {}
    app_counts = {}
    for opportunity in db.scalars(select(InternshipOpportunity)).all():
        saved_counts[opportunity.id] = db.scalar(
            select(func.count(SavedOpportunity.id)).where(
                SavedOpportunity.opportunity_id == opportunity.id
            )
        ) or 0
        app_counts[opportunity.id] = db.scalar(
            select(func.count(InternshipApplication.id)).where(
                InternshipApplication.opportunity_id == opportunity.id
            )
        ) or 0
    return [
        {
            "id": opportunity.id,
            "title": opportunity.title,
            "company_name": opportunity.company_name,
            "location": opportunity.location,
            "work_mode": opportunity.work_mode,
            "duration": opportunity.duration,
            "stipend": opportunity.stipend,
            "status": opportunity.status,
            "is_sample": opportunity.is_sample,
            "application_deadline": opportunity.application_deadline,
            "application_url": opportunity.application_url,
            "saved_count": saved_counts.get(opportunity.id, 0),
            "application_count": app_counts.get(opportunity.id, 0),
        }
        for opportunity in db.scalars(
            select(InternshipOpportunity).order_by(
                InternshipOpportunity.application_deadline.desc(),
                InternshipOpportunity.id.desc(),
            )
        ).all()
    ]


def update_internship(
    db: Session,
    admin: User,
    opportunity_id: int,
    payload: AdminInternshipUpdate,
) -> dict[str, object]:
    opportunity = db.get(InternshipOpportunity, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        if field == "application_url" and value is not None:
            value = str(value)
        setattr(opportunity, field, value)
    audit(db, admin, "internship_updated", "internship", str(opportunity.id), "success", "Opportunity fields updated.")
    db.commit()
    db.refresh(opportunity)
    return {
        "id": opportunity.id,
        "title": opportunity.title,
        "company_name": opportunity.company_name,
        "location": opportunity.location,
        "work_mode": opportunity.work_mode,
        "duration": opportunity.duration,
        "stipend": opportunity.stipend,
        "status": opportunity.status,
        "is_sample": opportunity.is_sample,
        "application_deadline": opportunity.application_deadline,
        "application_url": opportunity.application_url,
    }


def list_internship_applications(db: Session, opportunity_id: int) -> list[AdminInternshipApplicationRead]:
    opportunity = db.get(InternshipOpportunity, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")
    rows = db.execute(
        select(InternshipApplication, User)
        .join(User, User.id == InternshipApplication.user_id)
        .where(InternshipApplication.opportunity_id == opportunity.id)
        .order_by(InternshipApplication.updated_at.desc(), InternshipApplication.id.desc())
    ).all()
    return [
        AdminInternshipApplicationRead(
            id=application.id,
            user_id=student.id,
            student_name=student.full_name,
            student_email=student.email,
            opportunity_id=opportunity.id,
            opportunity_title=opportunity.title,
            company_name=opportunity.company_name,
            status=application.status,
            application_date=application.application_date,
            external_application_url=application.external_application_url,
            notes=application.notes,
            created_at=application.created_at,
            updated_at=application.updated_at,
        )
        for application, student in rows
    ]


def list_all_internship_applications(
    db: Session,
    search: str | None = None,
    status_filter: str | None = None,
    opportunity_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> AdminInternshipApplicationListRead:
    query = (
        select(InternshipApplication, User, InternshipOpportunity)
        .join(User, User.id == InternshipApplication.user_id)
        .join(InternshipOpportunity, InternshipOpportunity.id == InternshipApplication.opportunity_id)
    )
    if opportunity_id is not None:
        query = query.where(InternshipApplication.opportunity_id == opportunity_id)
    if status_filter:
        query = query.where(InternshipApplication.status == status_filter)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(
            (User.full_name.ilike(pattern))
            | (User.email.ilike(pattern))
            | (InternshipOpportunity.title.ilike(pattern))
            | (InternshipOpportunity.company_name.ilike(pattern))
        )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(
        query.order_by(InternshipApplication.updated_at.desc(), InternshipApplication.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        AdminInternshipApplicationRead(
            id=application.id,
            user_id=student.id,
            student_name=student.full_name,
            student_email=student.email,
            opportunity_id=opportunity.id,
            opportunity_title=opportunity.title,
            company_name=opportunity.company_name,
            status=application.status,
            application_date=application.application_date,
            external_application_url=application.external_application_url,
            notes=application.notes,
            created_at=application.created_at,
            updated_at=application.updated_at,
        )
        for application, student, opportunity in rows
    ]
    return AdminInternshipApplicationListRead(
        items=items,
        total=int(total),
        page=page,
        page_size=page_size,
    )


def update_internship_application(
    db: Session,
    admin: User,
    opportunity_id: int,
    application_id: int,
    payload: AdminInternshipApplicationStatusUpdate,
) -> AdminInternshipApplicationRead:
    row = db.execute(
        select(InternshipApplication, User, InternshipOpportunity)
        .join(User, User.id == InternshipApplication.user_id)
        .join(InternshipOpportunity, InternshipOpportunity.id == InternshipApplication.opportunity_id)
        .where(
            InternshipApplication.id == application_id,
            InternshipApplication.opportunity_id == opportunity_id,
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Internship application not found.")
    application, student, opportunity = row
    application.status = payload.status
    if payload.notes is not None:
        application.notes = payload.notes
    audit(
        db,
        admin,
        "internship_application_updated",
        "internship_application",
        str(application.id),
        "success",
        f"status={application.status}",
    )
    db.commit()
    db.refresh(application)
    return AdminInternshipApplicationRead(
        id=application.id,
        user_id=student.id,
        student_name=student.full_name,
        student_email=student.email,
        opportunity_id=opportunity.id,
        opportunity_title=opportunity.title,
        company_name=opportunity.company_name,
        status=application.status,
        application_date=application.application_date,
        external_application_url=application.external_application_url,
        notes=application.notes,
        created_at=application.created_at,
        updated_at=application.updated_at,
    )


def gamification_stats(db: Session) -> dict[str, object]:
    return {
        "total_xp_transactions": db.scalar(select(func.count(XPTransaction.id))) or 0,
        "total_xp_awarded": db.scalar(select(func.coalesce(func.sum(XPTransaction.xp_delta), 0))) or 0,
        "achievements_unlocked": db.scalar(select(func.count(StudentAchievement.id))) or 0,
        "active_challenges": db.scalar(
            select(func.count(StudentChallenge.id)).where(StudentChallenge.status == "active")
        ) or 0,
        "completed_challenges": db.scalar(
            select(func.count(StudentChallenge.id)).where(StudentChallenge.status == "completed")
        ) or 0,
    }


def ai_monitoring(db: Session) -> dict[str, object]:
    from app.core.config import get_settings
    settings = get_settings()
    return {
        "provider": settings.llm_provider,
        "model": settings.llm_model,
        "configured": bool(settings.llm_api_key),
        "total_conversations": db.scalar(select(func.count(ChatConversation.id))) or 0,
        "total_messages": db.scalar(select(func.count(ChatMessage.id))) or 0,
        "provider_usage_available": False,
    }


def list_audit(db: Session, action: str | None = None, page: int = 1, page_size: int = 50) -> dict[str, object]:
    query = select(AdminAuditLog)
    if action:
        query = query.where(AdminAuditLog.action.ilike(f"%{action.strip()}%"))
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(
        query.order_by(AdminAuditLog.created_at.desc(), AdminAuditLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [
            AdminAuditRead.model_validate(row)
            for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
