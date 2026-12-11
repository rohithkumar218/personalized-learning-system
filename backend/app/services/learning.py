from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AdaptivePolicy,
    Course,
    ExerciseAttempt,
    LearnerProficiency,
    LearningPathItem,
    LearningTopic,
    Lesson,
    LessonBookmark,
    LessonExercise,
    LessonProgress,
    LessonReadingProgress,
    LessonSection,
    TopicAssessmentAttempt,
)
from app.models.learning import course_topics
from app.models.user import User
from app.schemas.learning import (
    CourseCatalogRead,
    CourseLessonRead,
    CourseTopicRead,
    ExerciseAttemptRead,
    LearningCourseRead,
    LearningProgressRead,
    LessonBookmarkRead,
    LessonCatalogItemRead,
    LessonExerciseRead,
    LessonProgressSummaryRead,
    LessonReadingProgressRead,
    LessonRead,
    LessonSectionRead,
    TopicCatalogRead,
)
from app.services.adaptive import get_current_learning_path
from app.services.topic_assessments import list_topic_assessment_results
from app.services.gamification import record_learning_activity


def get_course_catalog(db: Session) -> list[CourseCatalogRead]:
    courses = db.scalars(
        select(Course)
        .where(Course.is_active.is_(True))
        .order_by(Course.title)
    ).all()
    result = []
    for course in courses:
        topics = db.scalars(
            select(LearningTopic)
            .join(course_topics, course_topics.c.topic_slug == LearningTopic.slug)
            .options(selectinload(LearningTopic.lessons))
            .where(
                course_topics.c.course_id == course.id,
                LearningTopic.is_active.is_(True),
            )
            .order_by(LearningTopic.sort_order)
        ).all()
        result.append(
            CourseCatalogRead(
                slug=course.slug,
                title=course.title,
                summary=course.summary,
                detailed_description=course.detailed_description,
                category=course.category,
                level_range=course.level_range,
                difficulty=course.difficulty,
                estimated_minutes=course.estimated_minutes,
                prerequisites=course.prerequisites,
                learning_objectives=course.learning_objectives,
                skills=course.skills,
                completion_criteria=course.completion_criteria,
                topics=[
                    TopicCatalogRead(
                        slug=topic.slug,
                        name=topic.name,
                        description=topic.description,
                        lessons=[
                            LessonCatalogItemRead(
                                slug=lesson.slug,
                                title=lesson.title,
                                summary=lesson.summary,
                                difficulty=lesson.difficulty,
                                estimated_minutes=lesson.estimated_minutes,
                            )
                            for lesson in topic.lessons
                            if lesson.is_active
                        ],
                    )
                    for topic in topics
                ],
            )
        )
    return result


def _lesson_is_unlocked(
    lesson: Lesson,
    completed_lesson_ids: set[int],
    proficiency_by_topic: dict[str, LearnerProficiency],
    policy: AdaptivePolicy,
) -> tuple[bool, str | None]:
    unsatisfied = [
        prerequisite
        for prerequisite in lesson.prerequisites
        if prerequisite.id not in completed_lesson_ids
        and not (
            prerequisite.topic_slug in proficiency_by_topic
            and proficiency_by_topic[prerequisite.topic_slug].score_percent is not None
            and proficiency_by_topic[prerequisite.topic_slug].score_percent > policy.developing_max
        )
    ]
    if not unsatisfied:
        return True, None
    names = ", ".join(prerequisite.title for prerequisite in unsatisfied)
    return False, f"Complete {names} first or demonstrate proficiency in those topics."


def _require_lesson_access(db: Session, user: User, lesson: Lesson) -> None:
    path = get_current_learning_path(db, user)
    path_item = db.scalar(
        select(LearningPathItem).where(
            LearningPathItem.path_id == path.id,
            LearningPathItem.lesson_id == lesson.id,
        )
    )
    progress = db.scalar(
        select(LessonProgress).where(
            LessonProgress.user_id == user.id,
            LessonProgress.lesson_id == lesson.id,
        )
    )
    if progress is not None and progress.status == "completed":
        return
    if path_item is not None and path_item.status == "locked":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=path_item.lock_reason or "Complete the lesson prerequisites first.",
        )

    completed_lesson_ids = set(
        db.scalars(
            select(LessonProgress.lesson_id).where(
                LessonProgress.user_id == user.id,
                LessonProgress.status == "completed",
            )
        ).all()
    )
    proficiency_by_topic = {
        row.topic_slug: row
        for row in db.scalars(
            select(LearnerProficiency).where(LearnerProficiency.user_id == user.id)
        ).all()
    }
    policy = db.get(AdaptivePolicy, 1)
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Adaptive learning policy is not configured.",
        )
    unlocked, reason = _lesson_is_unlocked(
        lesson,
        completed_lesson_ids,
        proficiency_by_topic,
        policy,
    )
    if not unlocked:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=reason)


def get_learning_course(db: Session, user: User, course_slug: str) -> LearningCourseRead:
    path = get_current_learning_path(db, user)
    course = db.scalar(
        select(Course).where(Course.slug == course_slug, Course.is_active.is_(True))
    )
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")

    topics = db.scalars(
        select(LearningTopic)
        .join(course_topics, course_topics.c.topic_slug == LearningTopic.slug)
        .options(
            selectinload(LearningTopic.lessons).selectinload(Lesson.prerequisites),
        )
        .where(
            course_topics.c.course_id == course.id,
            LearningTopic.is_active.is_(True),
        )
        .order_by(LearningTopic.sort_order)
    ).all()
    lessons = [lesson for topic in topics for lesson in topic.lessons if lesson.is_active]
    lesson_ids = [lesson.id for lesson in lessons]
    progress_rows = db.scalars(
        select(LessonProgress).where(
            LessonProgress.user_id == user.id,
            LessonProgress.lesson_id.in_(lesson_ids),
        )
    ).all() if lesson_ids else []
    progress_by_lesson = {row.lesson_id: row for row in progress_rows}
    completed_lesson_ids = {
        row.lesson_id for row in progress_rows if row.status == "completed"
    }
    reading_rows = db.scalars(
        select(LessonReadingProgress).where(
            LessonReadingProgress.user_id == user.id,
            LessonReadingProgress.lesson_id.in_(lesson_ids),
        )
    ).all() if lesson_ids else []
    reading_by_lesson = {row.lesson_id: row for row in reading_rows}
    bookmark_ids = set(
        db.scalars(
            select(LessonBookmark.lesson_id).where(
                LessonBookmark.user_id == user.id,
                LessonBookmark.lesson_id.in_(lesson_ids),
            )
        ).all()
    ) if lesson_ids else set()
    proficiency_by_topic = {
        row.topic_slug: row
        for row in db.scalars(
            select(LearnerProficiency).where(LearnerProficiency.user_id == user.id)
        ).all()
    }
    policy = db.get(AdaptivePolicy, 1)
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Adaptive learning policy is not configured.",
        )
    path_items = {item.lesson_slug: item for item in path.items}
    recommendations = {
        item.topic_slug: item
        for item in path.topic_recommendations
    }
    completed_count = len(completed_lesson_ids)
    total_count = len(lessons)
    progress_percent = (
        Decimal(completed_count * 100) / Decimal(total_count)
        if total_count
        else Decimal("0")
    )

    topic_reads = []
    for topic in topics:
        proficiency = proficiency_by_topic.get(topic.slug)
        recommendation = recommendations.get(topic.slug)
        lesson_reads = []
        for lesson in topic.lessons:
            if not lesson.is_active:
                continue
            progress = progress_by_lesson.get(lesson.id)
            path_item = path_items.get(lesson.slug)
            if progress is not None:
                lesson_status = progress.status
            elif path_item is not None:
                lesson_status = path_item.status
            else:
                lesson_status = "upcoming"
            if progress is not None and progress.status == "completed":
                unlocked, lock_reason = True, None
            else:
                unlocked, lock_reason = _lesson_is_unlocked(
                    lesson,
                    completed_lesson_ids,
                    proficiency_by_topic,
                    policy,
                )
            if (
                path_item is not None
                and path_item.status == "locked"
                and not (progress is not None and progress.status == "completed")
            ):
                unlocked = False
                lock_reason = path_item.lock_reason
            reading = reading_by_lesson.get(lesson.id)
            lesson_reads.append(
                CourseLessonRead(
                    slug=lesson.slug,
                    title=lesson.title,
                    summary=lesson.summary,
                    difficulty=lesson.difficulty,
                    estimated_minutes=lesson.estimated_minutes,
                    status=lesson_status,
                    is_locked=not unlocked,
                    lock_reason=lock_reason,
                    is_bookmarked=lesson.id in bookmark_ids,
                    reading_progress_percent=reading.progress_percent if reading else 0,
                )
            )
        topic_reads.append(
            CourseTopicRead(
                slug=topic.slug,
                name=topic.name,
                description=topic.description,
                score_percent=proficiency.score_percent if proficiency else None,
                classification=proficiency.classification if proficiency else None,
                recommended_difficulty=proficiency.recommended_difficulty if proficiency else None,
                recommendation_reason=recommendation.reason if recommendation else None,
                lessons=lesson_reads,
            )
        )
    return LearningCourseRead(
        slug=course.slug,
        title=course.title,
        summary=course.summary,
        detailed_description=course.detailed_description,
        category=course.category,
        level_range=course.level_range,
        difficulty=course.difficulty,
        estimated_minutes=course.estimated_minutes,
        prerequisites=course.prerequisites,
        learning_objectives=course.learning_objectives,
        skills=course.skills,
        completion_criteria=course.completion_criteria,
        completed_lessons=completed_count,
        total_lessons=total_count,
        progress_percent=progress_percent,
        topics=topic_reads,
    )


def get_lesson(db: Session, user: User, lesson_slug: str) -> LessonRead:
    lesson = db.scalar(
        select(Lesson)
        .options(
            selectinload(Lesson.topic),
            selectinload(Lesson.prerequisites),
        )
        .where(Lesson.slug == lesson_slug, Lesson.is_active.is_(True))
    )
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")
    _require_lesson_access(db, user, lesson)

    sections = db.scalars(
        select(LessonSection)
        .where(LessonSection.lesson_id == lesson.id)
        .order_by(LessonSection.sort_order)
    ).all()
    exercise = db.scalar(
        select(LessonExercise).where(
            LessonExercise.lesson_id == lesson.id,
            LessonExercise.slug == f"{lesson.slug}-knowledge-check",
        )
    )
    if exercise is None or not sections:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="This lesson is missing required learning content.",
        )
    latest_attempt = db.scalar(
        select(ExerciseAttempt)
        .where(
            ExerciseAttempt.user_id == user.id,
            ExerciseAttempt.exercise_id == exercise.id,
        )
        .order_by(ExerciseAttempt.attempted_at.desc(), ExerciseAttempt.id.desc())
        .limit(1)
    )
    bookmark = db.scalar(
        select(LessonBookmark.id).where(
            LessonBookmark.user_id == user.id,
            LessonBookmark.lesson_id == lesson.id,
        )
    )
    progress = db.scalar(
        select(LessonProgress).where(
            LessonProgress.user_id == user.id,
            LessonProgress.lesson_id == lesson.id,
        )
    )
    reading = db.scalar(
        select(LessonReadingProgress).where(
            LessonReadingProgress.user_id == user.id,
            LessonReadingProgress.lesson_id == lesson.id,
        )
    )
    last_section_slug = None
    if reading is not None and reading.last_section_id is not None:
        last_section_slug = db.scalar(
            select(LessonSection.slug).where(LessonSection.id == reading.last_section_id)
        )

    return LessonRead(
        slug=lesson.slug,
        title=lesson.title,
        topic_slug=lesson.topic_slug,
        topic_name=lesson.topic.name,
        summary=lesson.summary,
        content=lesson.content,
        difficulty=lesson.difficulty,
        estimated_minutes=lesson.estimated_minutes,
        learning_objectives=lesson.learning_objectives,
        practice_exercises=lesson.practice_exercises,
        assessment_recommendation=lesson.assessment_recommendation,
        prerequisites=[prerequisite.slug for prerequisite in lesson.prerequisites],
        sections=[
            LessonSectionRead(
                slug=section.slug,
                title=section.title,
                section_type=section.section_type,
                body=section.body,
                code=section.code,
                sort_order=section.sort_order,
            )
            for section in sections
        ],
        exercise=LessonExerciseRead(
            slug=exercise.slug,
            prompt=exercise.prompt,
            options=exercise.options,
            exercise_type=exercise.exercise_type,
            latest_attempt=(
                ExerciseAttemptRead.model_validate(latest_attempt)
                if latest_attempt is not None
                else None
            ),
        ),
        is_bookmarked=bookmark is not None,
        learning_status=progress.status if progress else "not_started",
        reading_progress_percent=reading.progress_percent if reading else 0,
        last_section_slug=last_section_slug,
    )


def update_lesson_reading_progress(
    db: Session,
    user: User,
    lesson_slug: str,
    last_section_slug: str | None,
    progress_percent: int,
):
    lesson = db.scalar(
        select(Lesson).where(Lesson.slug == lesson_slug, Lesson.is_active.is_(True))
    )
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")
    _require_lesson_access(db, user, lesson)
    section = None
    if last_section_slug is not None:
        section = db.scalar(
            select(LessonSection).where(
                LessonSection.lesson_id == lesson.id,
                LessonSection.slug == last_section_slug,
            )
        )
        if section is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="The section does not belong to this lesson.",
            )
    reading = db.scalar(
        select(LessonReadingProgress).where(
            LessonReadingProgress.user_id == user.id,
            LessonReadingProgress.lesson_id == lesson.id,
        )
    )
    if reading is None:
        reading = LessonReadingProgress(
            user_id=user.id,
            lesson_id=lesson.id,
            last_section_id=section.id if section else None,
            progress_percent=progress_percent,
        )
        db.add(reading)
    else:
        reading.last_section_id = section.id if section else None
        reading.progress_percent = progress_percent
    try:
        db.commit()
        db.refresh(reading)
    except SQLAlchemyError:
        db.rollback()
        raise
    return LessonReadingProgressRead(
        lesson_slug=lesson.slug,
        last_section_slug=last_section_slug,
        progress_percent=reading.progress_percent,
        updated_at=reading.updated_at,
    )


def set_lesson_bookmark(db: Session, user: User, lesson_slug: str, bookmarked: bool) -> None:
    lesson = db.scalar(
        select(Lesson).where(Lesson.slug == lesson_slug, Lesson.is_active.is_(True))
    )
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")
    _require_lesson_access(db, user, lesson)
    existing = db.scalar(
        select(LessonBookmark).where(
            LessonBookmark.user_id == user.id,
            LessonBookmark.lesson_id == lesson.id,
        )
    )
    if bookmarked and existing is None:
        db.add(LessonBookmark(user_id=user.id, lesson_id=lesson.id))
    elif not bookmarked and existing is not None:
        db.delete(existing)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def get_lesson_bookmarks(db: Session, user: User) -> list[LessonBookmarkRead]:
    rows = db.execute(
        select(LessonBookmark, Lesson, LearningTopic)
        .join(Lesson, Lesson.id == LessonBookmark.lesson_id)
        .join(LearningTopic, LearningTopic.slug == Lesson.topic_slug)
        .where(LessonBookmark.user_id == user.id)
        .order_by(LessonBookmark.created_at.desc(), LessonBookmark.id.desc())
    ).all()
    return [
        LessonBookmarkRead(
            lesson_slug=lesson.slug,
            lesson_title=lesson.title,
            topic_name=topic.name,
            created_at=bookmark.created_at,
        )
        for bookmark, lesson, topic in rows
    ]


def submit_lesson_exercise(
    db: Session,
    user: User,
    exercise_slug: str,
    selected_option_index: int,
) -> ExerciseAttemptRead:
    exercise_row = db.execute(
        select(LessonExercise, Lesson)
        .join(Lesson, Lesson.id == LessonExercise.lesson_id)
        .where(LessonExercise.slug == exercise_slug)
    ).first()
    if exercise_row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    exercise, lesson = exercise_row
    if not lesson.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise not found.")
    _require_lesson_access(db, user, lesson)
    if selected_option_index >= len(exercise.options):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The selected answer is not available for this exercise.",
        )
    is_correct = selected_option_index == exercise.correct_option_index
    feedback = (
        exercise.explanation
        if is_correct
        else f"Not quite. Review this idea: {exercise.explanation}"
    )
    attempt = ExerciseAttempt(
        user_id=user.id,
        exercise_id=exercise.id,
        selected_option_index=selected_option_index,
        is_correct=is_correct,
        feedback=feedback,
    )
    db.add(attempt)
    try:
        db.flush()
        if is_correct:
            record_learning_activity(
                db,
                user,
                "practice_answered",
                str(attempt.id),
            )
        db.commit()
        db.refresh(attempt)
    except SQLAlchemyError:
        db.rollback()
        raise
    return ExerciseAttemptRead.model_validate(attempt)


def get_learning_progress(db: Session, user: User) -> LearningProgressRead:
    course = db.scalar(
        select(Course)
        .join(course_topics, course_topics.c.course_id == Course.id)
        .where(Course.slug == "python-foundations", Course.is_active.is_(True))
    )
    total_lessons = 0
    if course is not None:
        total_lessons = len(
            db.scalars(
                select(Lesson.id)
                .join(LearningTopic, LearningTopic.slug == Lesson.topic_slug)
                .join(course_topics, course_topics.c.topic_slug == LearningTopic.slug)
                .where(
                    course_topics.c.course_id == course.id,
                    Lesson.is_active.is_(True),
                )
            ).all()
        )
    completed_lessons = len(
        db.scalars(
            select(LessonProgress.id).where(
                LessonProgress.user_id == user.id,
                LessonProgress.status == "completed",
            )
        ).all()
    )
    bookmarked_lessons = len(
        db.scalars(
            select(LessonBookmark.id).where(LessonBookmark.user_id == user.id)
        ).all()
    )
    completed_topic_assessments = len(
        db.scalars(
            select(TopicAssessmentAttempt.id).where(
                TopicAssessmentAttempt.user_id == user.id,
                TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            )
        ).all()
    )
    progress_percent = (
        Decimal(completed_lessons * 100) / Decimal(total_lessons)
        if total_lessons
        else Decimal("0")
    )
    return LearningProgressRead(
        summary=LessonProgressSummaryRead(
            completed_lessons=completed_lessons,
            total_lessons=total_lessons,
            progress_percent=progress_percent,
            bookmarked_lessons=bookmarked_lessons,
            completed_topic_assessments=completed_topic_assessments,
        ),
        bookmarks=get_lesson_bookmarks(db, user),
        recent_topic_assessments=list_topic_assessment_results(db, user, limit=5),
    )
