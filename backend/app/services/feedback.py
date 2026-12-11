from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import (
    AssessmentFeedback,
    Course,
    CourseFeedback,
    Lesson,
    LessonFeedback,
    LessonProgress,
    PlatformFeedback,
    TopicAssessment,
    TopicAssessmentAttempt,
)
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


def _lesson_owned(db: Session, user: User, lesson_slug: str) -> Lesson:
    lesson = db.scalar(
        select(Lesson).where(Lesson.slug == lesson_slug, Lesson.is_active.is_(True))
    )
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")
    progress = db.scalar(
        select(LessonProgress).where(
            LessonProgress.user_id == user.id,
            LessonProgress.lesson_id == lesson.id,
        )
    )
    if progress is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Study this lesson before submitting lesson feedback.",
        )
    return lesson


def submit_lesson_feedback(
    db: Session,
    user: User,
    lesson_slug: str,
    payload: LessonFeedbackCreate,
) -> LessonFeedbackRead:
    lesson = _lesson_owned(db, user, lesson_slug)
    existing = db.scalar(
        select(LessonFeedback).where(
            LessonFeedback.user_id == user.id,
            LessonFeedback.lesson_id == lesson.id,
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lesson feedback already exists. Edit it from feedback history.",
        )
    row = LessonFeedback(
        user_id=user.id,
        lesson_id=lesson.id,
        rating=payload.rating,
        clarity_rating=payload.clarity_rating,
        difficulty_rating=payload.difficulty_rating,
        helpful=payload.helpful,
        comments=payload.comments,
    )
    db.add(row)
    try:
        db.commit()
        db.refresh(row)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Lesson feedback already exists.") from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return LessonFeedbackRead(
        id=row.id,
        lesson_id=row.lesson_id,
        lesson_slug=lesson.slug,
        lesson_title=lesson.title,
        rating=row.rating,
        clarity_rating=row.clarity_rating,
        difficulty_rating=row.difficulty_rating,
        helpful=row.helpful,
        comments=row.comments,
        moderation_status=row.moderation_status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def get_lesson_feedback(db: Session, user: User, lesson_slug: str) -> LessonFeedbackRead | None:
    lesson = db.scalar(select(Lesson).where(Lesson.slug == lesson_slug))
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")
    row = db.scalar(
        select(LessonFeedback).where(
            LessonFeedback.user_id == user.id,
            LessonFeedback.lesson_id == lesson.id,
        )
    )
    if row is None:
        return None
    return LessonFeedbackRead(
        id=row.id,
        lesson_id=row.lesson_id,
        lesson_slug=lesson.slug,
        lesson_title=lesson.title,
        rating=row.rating,
        clarity_rating=row.clarity_rating,
        difficulty_rating=row.difficulty_rating,
        helpful=row.helpful,
        comments=row.comments,
        moderation_status=row.moderation_status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def submit_course_feedback(
    db: Session,
    user: User,
    course_slug: str,
    payload: CourseFeedbackCreate,
) -> CourseFeedbackRead:
    course = db.scalar(
        select(Course).where(Course.slug == course_slug, Course.is_active.is_(True))
    )
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")
    # Relevant participation is at least one lesson progress row in a topic linked to this course.
    from app.models.learning import course_topics
    participated = db.scalar(
        select(LessonProgress.id)
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
        .join(course_topics, course_topics.c.topic_slug == Lesson.topic_slug)
        .where(
            LessonProgress.user_id == user.id,
            course_topics.c.course_id == course.id,
        )
        .limit(1)
    )
    if participated is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Participate in this course before submitting course feedback.",
        )
    existing = db.scalar(
        select(CourseFeedback).where(
            CourseFeedback.user_id == user.id,
            CourseFeedback.course_id == course.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Course feedback already exists.")
    row = CourseFeedback(
        user_id=user.id,
        course_id=course.id,
        overall_rating=payload.overall_rating,
        content_quality=payload.content_quality,
        learning_experience=payload.learning_experience,
        difficulty_level=payload.difficulty_level,
        suggestions=payload.suggestions,
        comments=payload.comments,
    )
    db.add(row)
    try:
        db.commit()
        db.refresh(row)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Course feedback already exists.") from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return CourseFeedbackRead(
        id=row.id,
        course_id=row.course_id,
        course_slug=course.slug,
        course_title=course.title,
        overall_rating=row.overall_rating,
        content_quality=row.content_quality,
        learning_experience=row.learning_experience,
        difficulty_level=row.difficulty_level,
        suggestions=row.suggestions,
        comments=row.comments,
        moderation_status=row.moderation_status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def submit_assessment_feedback(
    db: Session,
    user: User,
    attempt_id: str,
    payload: AssessmentFeedbackCreate,
) -> AssessmentFeedbackRead:
    attempt = db.scalar(
        select(TopicAssessmentAttempt).where(
            TopicAssessmentAttempt.id == attempt_id,
            TopicAssessmentAttempt.user_id == user.id,
        )
    )
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment attempt not found.")
    if attempt.status not in ("submitted", "expired"):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Submit the assessment before providing feedback.")
    assessment = db.get(TopicAssessment, attempt.topic_assessment_id)
    if assessment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    existing = db.scalar(
        select(AssessmentFeedback).where(
            AssessmentFeedback.user_id == user.id,
            AssessmentFeedback.attempt_id == attempt.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assessment feedback already exists.")
    row = AssessmentFeedback(
        user_id=user.id,
        attempt_id=attempt.id,
        difficulty_rating=payload.difficulty_rating,
        question_clarity=payload.question_clarity,
        time_limit_suitability=payload.time_limit_suitability,
        experience_rating=payload.experience_rating,
        comments=payload.comments,
    )
    db.add(row)
    try:
        db.commit()
        db.refresh(row)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assessment feedback already exists.") from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return AssessmentFeedbackRead(
        id=row.id,
        attempt_id=row.attempt_id,
        topic_slug=assessment.topic_slug,
        topic_name=assessment.topic_slug.replace("-", " ").title(),
        difficulty_rating=row.difficulty_rating,
        question_clarity=row.question_clarity,
        time_limit_suitability=row.time_limit_suitability,
        experience_rating=row.experience_rating,
        comments=row.comments,
        moderation_status=row.moderation_status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def submit_platform_feedback(
    db: Session,
    user: User,
    payload: PlatformFeedbackCreate,
) -> PlatformFeedbackRead:
    existing = db.scalar(select(PlatformFeedback).where(PlatformFeedback.user_id == user.id))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Platform feedback already exists.")
    row = PlatformFeedback(
        user_id=user.id,
        overall_satisfaction=payload.overall_satisfaction,
        interface_usability=payload.interface_usability,
        chat_experience=payload.chat_experience,
        personalized_learning=payload.personalized_learning,
        gamification_experience=payload.gamification_experience,
        suggestions=payload.suggestions,
    )
    db.add(row)
    try:
        db.commit()
        db.refresh(row)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Platform feedback already exists.") from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return PlatformFeedbackRead(
        id=row.id,
        overall_satisfaction=row.overall_satisfaction,
        interface_usability=row.interface_usability,
        chat_experience=row.chat_experience,
        personalized_learning=row.personalized_learning,
        gamification_experience=row.gamification_experience,
        suggestions=row.suggestions,
        moderation_status=row.moderation_status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def get_feedback_history(db: Session, user: User) -> list[FeedbackHistoryRead]:
    history: list[FeedbackHistoryRead] = []
    lessons = db.execute(
        select(LessonFeedback, Lesson)
        .join(Lesson, Lesson.id == LessonFeedback.lesson_id)
        .where(LessonFeedback.user_id == user.id)
    ).all()
    for row, lesson in lessons:
        history.append(FeedbackHistoryRead(
            category="lesson", id=row.id, resource=lesson.title,
            summary=f"{row.rating}/5 rating · {row.comments or 'No written comment'}",
            moderation_status=row.moderation_status, created_at=row.created_at, updated_at=row.updated_at,
        ))
    courses = db.execute(
        select(CourseFeedback, Course)
        .join(Course, Course.id == CourseFeedback.course_id)
        .where(CourseFeedback.user_id == user.id)
    ).all()
    for row, course in courses:
        history.append(FeedbackHistoryRead(
            category="course", id=row.id, resource=course.title,
            summary=f"{row.overall_rating}/5 overall · {row.suggestions or row.comments or 'No written comment'}",
            moderation_status=row.moderation_status, created_at=row.created_at, updated_at=row.updated_at,
        ))
    assessments = db.execute(
        select(AssessmentFeedback, TopicAssessmentAttempt, TopicAssessment)
        .join(TopicAssessmentAttempt, TopicAssessmentAttempt.id == AssessmentFeedback.attempt_id)
        .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
        .where(AssessmentFeedback.user_id == user.id)
    ).all()
    for row, _, assessment in assessments:
        history.append(FeedbackHistoryRead(
            category="assessment", id=row.id, resource=assessment.topic_slug,
            summary=f"{row.experience_rating}/5 experience · {row.comments or 'No written comment'}",
            moderation_status=row.moderation_status, created_at=row.created_at, updated_at=row.updated_at,
        ))
    platform = db.scalar(select(PlatformFeedback).where(PlatformFeedback.user_id == user.id))
    if platform is not None:
        history.append(FeedbackHistoryRead(
            category="platform", id=platform.id, resource="Pathwise platform",
            summary=f"{platform.overall_satisfaction}/5 satisfaction · {platform.suggestions or 'No written comment'}",
            moderation_status=platform.moderation_status, created_at=platform.created_at, updated_at=platform.updated_at,
        ))
    history.sort(key=lambda item: item.updated_at, reverse=True)
    return history


def update_lesson_feedback(db: Session, user: User, feedback_id: int, payload: LessonFeedbackCreate) -> LessonFeedbackRead:
    row = db.scalar(select(LessonFeedback).where(LessonFeedback.id == feedback_id, LessonFeedback.user_id == user.id))
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson feedback not found.")
    lesson = db.get(Lesson, row.lesson_id)
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")
    row.rating, row.clarity_rating, row.difficulty_rating = payload.rating, payload.clarity_rating, payload.difficulty_rating
    row.helpful, row.comments = payload.helpful, payload.comments
    row.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(row)
    return LessonFeedbackRead(
        id=row.id, lesson_id=row.lesson_id, lesson_slug=lesson.slug, lesson_title=lesson.title,
        rating=row.rating, clarity_rating=row.clarity_rating, difficulty_rating=row.difficulty_rating,
        helpful=row.helpful, comments=row.comments, moderation_status=row.moderation_status,
        created_at=row.created_at, updated_at=row.updated_at,
    )


def update_course_feedback(db: Session, user: User, feedback_id: int, payload: CourseFeedbackCreate) -> CourseFeedbackRead:
    row = db.scalar(select(CourseFeedback).where(CourseFeedback.id == feedback_id, CourseFeedback.user_id == user.id))
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course feedback not found.")
    course = db.get(Course, row.course_id)
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")
    row.overall_rating = payload.overall_rating
    row.content_quality = payload.content_quality
    row.learning_experience = payload.learning_experience
    row.difficulty_level = payload.difficulty_level
    row.suggestions = payload.suggestions
    row.comments = payload.comments
    db.commit()
    db.refresh(row)
    return CourseFeedbackRead(
        id=row.id, course_id=row.course_id, course_slug=course.slug, course_title=course.title,
        overall_rating=row.overall_rating, content_quality=row.content_quality,
        learning_experience=row.learning_experience, difficulty_level=row.difficulty_level,
        suggestions=row.suggestions, comments=row.comments, moderation_status=row.moderation_status,
        created_at=row.created_at, updated_at=row.updated_at,
    )


def update_assessment_feedback(db: Session, user: User, feedback_id: int, payload: AssessmentFeedbackCreate) -> AssessmentFeedbackRead:
    row = db.scalar(select(AssessmentFeedback).where(AssessmentFeedback.id == feedback_id, AssessmentFeedback.user_id == user.id))
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment feedback not found.")
    attempt = db.get(TopicAssessmentAttempt, row.attempt_id)
    assessment = db.get(TopicAssessment, attempt.topic_assessment_id) if attempt else None
    if assessment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")
    row.difficulty_rating = payload.difficulty_rating
    row.question_clarity = payload.question_clarity
    row.time_limit_suitability = payload.time_limit_suitability
    row.experience_rating = payload.experience_rating
    row.comments = payload.comments
    db.commit()
    db.refresh(row)
    return AssessmentFeedbackRead(
        id=row.id, attempt_id=row.attempt_id, topic_slug=assessment.topic_slug,
        topic_name=assessment.topic_slug.replace("-", " ").title(),
        difficulty_rating=row.difficulty_rating, question_clarity=row.question_clarity,
        time_limit_suitability=row.time_limit_suitability, experience_rating=row.experience_rating,
        comments=row.comments, moderation_status=row.moderation_status,
        created_at=row.created_at, updated_at=row.updated_at,
    )


def update_platform_feedback(db: Session, user: User, feedback_id: int, payload: PlatformFeedbackCreate) -> PlatformFeedbackRead:
    row = db.scalar(select(PlatformFeedback).where(PlatformFeedback.id == feedback_id, PlatformFeedback.user_id == user.id))
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Platform feedback not found.")
    row.overall_satisfaction = payload.overall_satisfaction
    row.interface_usability = payload.interface_usability
    row.chat_experience = payload.chat_experience
    row.personalized_learning = payload.personalized_learning
    row.gamification_experience = payload.gamification_experience
    row.suggestions = payload.suggestions
    db.commit()
    db.refresh(row)
    return PlatformFeedbackRead(
        id=row.id, overall_satisfaction=row.overall_satisfaction,
        interface_usability=row.interface_usability, chat_experience=row.chat_experience,
        personalized_learning=row.personalized_learning, gamification_experience=row.gamification_experience,
        suggestions=row.suggestions, moderation_status=row.moderation_status,
        created_at=row.created_at, updated_at=row.updated_at,
    )


def delete_feedback(db: Session, user: User, category: str, feedback_id: int) -> None:
    model = {
        "lesson": LessonFeedback,
        "course": CourseFeedback,
        "assessment": AssessmentFeedback,
        "platform": PlatformFeedback,
    }.get(category)
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback category not found.")
    row = db.scalar(select(model).where(model.id == feedback_id, model.user_id == user.id))
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback not found.")
    db.delete(row)
    db.commit()


def get_feedback_aggregates(db: Session) -> FeedbackAggregatesRead:
    lesson_count = db.scalar(select(func.count(LessonFeedback.id))) or 0
    course_count = db.scalar(select(func.count(CourseFeedback.id))) or 0
    assessment_count = db.scalar(select(func.count(AssessmentFeedback.id))) or 0
    platform_count = db.scalar(select(func.count(PlatformFeedback.id))) or 0
    return FeedbackAggregatesRead(
        total_submissions=lesson_count + course_count + assessment_count + platform_count,
        lesson_feedback_count=lesson_count,
        course_feedback_count=course_count,
        assessment_feedback_count=assessment_count,
        platform_feedback_count=platform_count,
        average_lesson_rating=db.scalar(select(func.avg(LessonFeedback.rating))),
        average_course_rating=db.scalar(select(func.avg(CourseFeedback.overall_rating))),
        average_assessment_rating=db.scalar(select(func.avg(AssessmentFeedback.experience_rating))),
    )
