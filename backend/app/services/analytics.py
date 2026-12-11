from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    AdaptivePolicy,
    AssessmentResult,
    GamificationProfile,
    LearnerProficiency,
    LearningPath,
    LearningPathItem,
    LearningTopic,
    Lesson,
    LessonProgress,
    StudentAchievement,
    StudentChallenge,
    TopicAssessment,
    TopicAssessmentAttempt,
    TopicPerformance,
    XPTransaction,
)
from app.models.user import User
from app.schemas.analytics import (
    ActivityTimelineRead,
    AnalyticsSummaryRead,
    AssessmentHistoryRead,
    PersonalInsightsRead,
    InsightRecommendationRead,
    TopicAnalyticsRead,
    WeeklyActivityRead,
    XPHistoryRead,
)


def _as_float(value: Decimal | float | int | None) -> float | None:
    return None if value is None else float(value)


def get_analytics_summary(db: Session, user: User) -> AnalyticsSummaryRead:
    total_lessons = db.scalar(
        select(func.count(Lesson.id)).where(Lesson.is_active.is_(True))
    ) or 0
    lessons_completed = db.scalar(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == user.id,
            LessonProgress.status == "completed",
        )
    ) or 0
    topic_assessments_completed = db.scalar(
        select(func.count(TopicAssessmentAttempt.id)).where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.score_percent.is_not(None),
        )
    ) or 0
    average_score = db.scalar(
        select(func.avg(AssessmentResult.score_percent)).where(
            AssessmentResult.user_id == user.id
        )
    )
    topic_attempt_average = db.scalar(
        select(func.avg(TopicAssessmentAttempt.score_percent)).where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
        )
    )
    initial_scores = [Decimal(str(average_score))] if average_score is not None else []
    if topic_attempt_average is not None:
        initial_scores.append(Decimal(str(topic_attempt_average)))
    average_assessment_score = (
        float(sum(initial_scores) / len(initial_scores))
        if initial_scores
        else None
    )

    profile = db.get(GamificationProfile, user.id)
    proficiency_rows = db.scalars(
        select(LearnerProficiency).where(LearnerProficiency.user_id == user.id)
    ).all()
    topics_completed = 0
    topics_in_progress = 0
    topic_progress = {}
    for proficiency in proficiency_rows:
        topic_progress[proficiency.topic_slug] = proficiency
    for topic in db.scalars(select(LearningTopic).where(LearningTopic.is_active.is_(True))).all():
        progress_rows = db.execute(
            select(LessonProgress.status)
            .join(Lesson, Lesson.id == LessonProgress.lesson_id)
            .where(
                LessonProgress.user_id == user.id,
                Lesson.topic_slug == topic.slug,
            )
        ).all()
        statuses = [row.status for row in progress_rows]
        if statuses and all(status == "completed" for status in statuses):
            topics_completed += 1
        elif "in_progress" in statuses:
            topics_in_progress += 1

    topics_total = db.scalar(
        select(func.count(LearningTopic.slug)).where(LearningTopic.is_active.is_(True))
    ) or 0
    return AnalyticsSummaryRead(
        overall_progress_percent=(
            round(lessons_completed * 100 / total_lessons, 2) if total_lessons else 0
        ),
        lessons_completed=lessons_completed,
        lessons_total=total_lessons,
        topic_assessments_completed=topic_assessments_completed,
        average_assessment_score=average_assessment_score,
        total_xp=profile.total_xp if profile else 0,
        current_streak=profile.current_streak if profile else 0,
        longest_streak=profile.longest_streak if profile else 0,
        time_spent_minutes=None,
        topics_completed=topics_completed,
        topics_in_progress=topics_in_progress,
        topics_total=topics_total,
    )


def get_topic_analytics(db: Session, user: User) -> list[TopicAnalyticsRead]:
    policy = db.get(AdaptivePolicy, 1)
    topics = db.scalars(
        select(LearningTopic)
        .where(LearningTopic.is_active.is_(True))
        .order_by(LearningTopic.sort_order)
    ).all()
    result = []
    for topic in topics:
        proficiency = db.scalar(
            select(LearnerProficiency).where(
                LearnerProficiency.user_id == user.id,
                LearnerProficiency.topic_slug == topic.slug,
            )
        )
        attempt_scores = [
            float(score)
            for (score,) in db.execute(
                select(TopicAssessmentAttempt.score_percent)
                .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
                .where(
                    TopicAssessmentAttempt.user_id == user.id,
                    TopicAssessment.topic_slug == topic.slug,
                    TopicAssessmentAttempt.status.in_(("submitted", "expired")),
                    TopicAssessmentAttempt.score_percent.is_not(None),
                )
                .order_by(
                    TopicAssessmentAttempt.submitted_at,
                    TopicAssessmentAttempt.id,
                )
            ).all()
        ]
        diagnostic_scores = [
            float(score)
            for (score,) in db.execute(
                select(TopicPerformance.score_percent)
                .join(AssessmentResult, AssessmentResult.id == TopicPerformance.result_id)
                .where(
                    TopicPerformance.user_id == user.id,
                    TopicPerformance.topic_slug == topic.slug,
                )
                .order_by(
                    AssessmentResult.submitted_at,
                    AssessmentResult.id,
                )
            ).all()
        ]
        history = diagnostic_scores + attempt_scores
        latest = history[-1] if history else None
        if len(history) >= 2:
            change = history[-1] - history[-2]
            trend = "improving" if change > 0 else "declining" if change < 0 else "steady"
        else:
            trend = "insufficient_data"

        lessons = db.scalars(
            select(Lesson).where(
                Lesson.topic_slug == topic.slug,
                Lesson.is_active.is_(True),
            )
        ).all()
        lesson_statuses = {
            row.lesson_id: row.status
            for row in db.scalars(
                select(LessonProgress).where(
                    LessonProgress.user_id == user.id,
                    LessonProgress.lesson_id.in_([lesson.id for lesson in lessons]),
                )
            ).all()
        } if lessons else {}
        completed = sum(
            1 for lesson in lessons if lesson_statuses.get(lesson.id) == "completed"
        )
        in_progress = sum(
            1 for lesson in lessons if lesson_statuses.get(lesson.id) == "in_progress"
        )

        classification = proficiency.classification if proficiency else None
        difficulty = proficiency.recommended_difficulty if proficiency else "beginner"
        labels = {
            "needs_improvement": "Needs Improvement",
            "developing": "Developing",
            "proficient": "Proficient",
            "strong": "Strong",
        }
        status_label = labels.get(classification, "Not Assessed")
        if latest is None:
            explanation = "No scored assessment evidence exists for this topic yet."
        elif classification == "strong":
            explanation = f"The latest available score is {latest:.1f}%, so this topic is Strong."
        elif classification == "proficient":
            explanation = f"The latest available score is {latest:.1f}%, so this topic is Proficient."
        elif classification == "developing":
            explanation = f"The latest available score is {latest:.1f}%, so this topic is Developing."
        else:
            explanation = f"The latest available score is {latest:.1f}%, so this topic needs improvement."
        result.append(TopicAnalyticsRead(
            topic_slug=topic.slug,
            topic_name=topic.name,
            current_proficiency=status_label,
            recommended_difficulty=difficulty,
            latest_assessment_score=latest,
            status=status_label,
            trend=trend,
            explanation=explanation,
            completed_lessons=completed,
            total_lessons=len(lessons),
            in_progress_lessons=in_progress,
            assessment_attempts=history,
        ))
    return result


def get_assessment_history(db: Session, user: User, limit: int = 20) -> list[AssessmentHistoryRead]:
    history: list[AssessmentHistoryRead] = []
    initial_results = db.scalars(
        select(AssessmentResult)
        .where(AssessmentResult.user_id == user.id)
        .order_by(AssessmentResult.submitted_at.desc(), AssessmentResult.id.desc())
        .limit(limit)
    ).all()
    for result in initial_results:
        history.append(AssessmentHistoryRead(
            id=f"initial-{result.id}",
            kind="initial",
            title="Initial diagnostic",
            topic_name=None,
            score_percent=float(result.score_percent),
            submitted_at=result.submitted_at,
        ))
    topic_attempts = db.execute(
        select(TopicAssessmentAttempt, TopicAssessment)
        .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.score_percent.is_not(None),
        )
        .order_by(
            TopicAssessmentAttempt.submitted_at.desc(),
            TopicAssessmentAttempt.id.desc(),
        )
        .limit(limit)
    ).all()
    for attempt, assessment in topic_attempts:
        history.append(AssessmentHistoryRead(
            id=f"topic-{attempt.id}",
            kind="topic",
            title=f"{assessment.topic_slug.replace('-', ' ').title()} check",
            topic_name=assessment.topic_slug,
            score_percent=float(attempt.score_percent or 0),
            submitted_at=attempt.submitted_at,
        ))
    history.sort(key=lambda item: item.submitted_at, reverse=True)
    return history[:limit]


def get_weekly_activity(db: Session, user: User, days: int = 56) -> list[WeeklyActivityRead]:
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=days - 1)
    lesson_rows = db.execute(
        select(LessonProgress.completed_at)
        .where(
            LessonProgress.user_id == user.id,
            LessonProgress.status == "completed",
            LessonProgress.completed_at.is_not(None),
        )
    ).all()
    assessment_rows = db.execute(
        select(TopicAssessmentAttempt.submitted_at)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.submitted_at.is_not(None),
        )
    ).all()
    xp_rows = db.execute(
        select(XPTransaction.created_at, XPTransaction.xp_delta).where(
            XPTransaction.user_id == user.id,
        )
    ).all()
    result = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        lesson_count = sum(
            1 for (completed_at,) in lesson_rows
            if completed_at is not None and completed_at.date() == day
        )
        assessment_count = sum(
            1 for (submitted_at,) in assessment_rows
            if submitted_at is not None and submitted_at.date() == day
        )
        xp_count = sum(
            int(xp) for created_at, xp in xp_rows
            if created_at is not None and created_at.date() == day
        )
        result.append(WeeklyActivityRead(
            date=day,
            lessons_completed=lesson_count,
            assessments_completed=assessment_count,
            xp_earned=xp_count,
            activity_count=lesson_count + assessment_count + (1 if xp_count > 0 else 0),
        ))
    return result


def get_xp_history(db: Session, user: User, limit: int = 30) -> list[XPHistoryRead]:
    rows = db.execute(
        select(XPTransaction.created_at, XPTransaction.xp_delta, XPTransaction.description)
        .where(XPTransaction.user_id == user.id)
        .order_by(XPTransaction.created_at.desc(), XPTransaction.id.desc())
        .limit(limit)
    ).all()
    return [
        XPHistoryRead(
            date=created_at.date(),
            xp_earned=int(xp),
            description=description,
        )
        for created_at, xp, description in rows
    ]


def get_activity_timeline(db: Session, user: User, limit: int = 30) -> list[ActivityTimelineRead]:
    events: list[ActivityTimelineRead] = []
    lesson_rows = db.execute(
        select(Lesson, LessonProgress.completed_at)
        .join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
        .where(
            LessonProgress.user_id == user.id,
            LessonProgress.status == "completed",
            LessonProgress.completed_at.is_not(None),
        )
    ).all()
    for lesson, completed_at in lesson_rows:
        events.append(ActivityTimelineRead(
            event_id=f"lesson-{lesson.id}",
            event_type="lesson_completed",
            title=f"Completed {lesson.title}",
            description=f"Lesson completion in {lesson.topic_slug}",
            occurred_at=completed_at,
        ))
    assessment_rows = db.execute(
        select(TopicAssessmentAttempt, TopicAssessment)
        .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.submitted_at.is_not(None),
        )
    ).all()
    for attempt, assessment in assessment_rows:
        events.append(ActivityTimelineRead(
            event_id=f"assessment-{attempt.id}",
            event_type="assessment_completed",
            title=f"Completed {assessment.topic_slug.replace('-', ' ').title()} assessment",
            description=f"Score: {float(attempt.score_percent or 0):.1f}%",
            occurred_at=attempt.submitted_at,
        ))
    achievements = db.execute(
        select(StudentAchievement.achievement_slug, StudentAchievement.unlocked_at)
        .where(StudentAchievement.user_id == user.id)
    ).all()
    for slug, unlocked_at in achievements:
        events.append(ActivityTimelineRead(
            event_id=f"achievement-{slug}",
            event_type="achievement_unlocked",
            title=slug.replace("_", " ").title(),
            description="Achievement unlocked",
            occurred_at=unlocked_at,
        ))
    challenges = db.execute(
        select(StudentChallenge.challenge_slug, StudentChallenge.completed_at)
        .where(
            StudentChallenge.user_id == user.id,
            StudentChallenge.status == "completed",
            StudentChallenge.completed_at.is_not(None),
        )
    ).all()
    for slug, completed_at in challenges:
        events.append(ActivityTimelineRead(
            event_id=f"challenge-{slug}",
            event_type="challenge_completed",
            title=slug.replace("_", " ").title(),
            description="Challenge completed",
            occurred_at=completed_at,
        ))
    xp_rows = db.execute(
        select(XPTransaction.id, XPTransaction.description, XPTransaction.created_at)
        .where(XPTransaction.user_id == user.id)
    ).all()
    for xp_id, description, created_at in xp_rows:
        events.append(ActivityTimelineRead(
            event_id=f"xp-{xp_id}",
            event_type="xp_earned",
            title="XP earned",
            description=description,
            occurred_at=created_at,
        ))
    events.sort(key=lambda event: event.occurred_at, reverse=True)
    return events[:limit]


def get_personal_insights(db: Session, user: User) -> PersonalInsightsRead:
    topics = get_topic_analytics(db, user)
    strong = [topic.topic_name for topic in topics if topic.status == "Strong"]
    weak = [
        topic.topic_name
        for topic in topics
        if topic.status in ("Needs Improvement", "Developing")
        and topic.latest_assessment_score is not None
    ]
    improving = [topic.topic_name for topic in topics if topic.trend == "improving"]
    declining = [topic.topic_name for topic in topics if topic.trend == "declining"]

    incomplete_rows = db.execute(
        select(Lesson.slug, Lesson.title)
        .join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
        .where(
            LessonProgress.user_id == user.id,
            LessonProgress.status == "in_progress",
        )
        .order_by(Lesson.topic_slug, Lesson.sequence)
    ).all()
    incomplete_slugs = [slug for slug, _ in incomplete_rows]
    if not incomplete_slugs:
        incomplete_slugs = [
            lesson_slug
            for (lesson_slug,) in db.execute(
                select(Lesson.slug)
                .where(Lesson.is_active.is_(True))
                .where(
                    ~Lesson.id.in_(
                        select(LessonProgress.lesson_id).where(
                            LessonProgress.user_id == user.id,
                            LessonProgress.status == "completed",
                        )
                    )
                )
                .order_by(Lesson.topic_slug, Lesson.sequence)
                .limit(5)
            ).all()
        ]

    recommendations = []
    for topic in topics:
        if topic.status in ("Needs Improvement", "Developing"):
            recommendations.append(InsightRecommendationRead(
                code="revise_topic",
                title=f"Revise {topic.topic_name}",
                description=topic.explanation,
                topic_slug=topic.topic_slug,
            ))
    if incomplete_slugs:
        recommendations.append(InsightRecommendationRead(
            code="continue_lesson",
            title="Continue an unfinished lesson",
            description="Complete the first unfinished lesson in the course sequence.",
            lesson_slug=incomplete_slugs[0],
        ))

    path = db.scalar(
        select(LearningPath).where(
            LearningPath.user_id == user.id,
            LearningPath.is_current.is_(True),
        )
    )
    if path is not None:
        next_item = db.scalar(
            select(LearningPathItem).where(
                LearningPathItem.path_id == path.id,
                LearningPathItem.status.in_(("recommended", "in_progress")),
            ).order_by(LearningPathItem.position)
        )
        if next_item is not None:
            lesson = db.get(Lesson, next_item.lesson_id)
            if lesson is not None:
                recommendations.append(InsightRecommendationRead(
                    code="adaptive_next",
                    title="Continue your adaptive path",
                    description=next_item.recommendation_reason,
                    lesson_slug=lesson.slug,
                    topic_slug=lesson.topic_slug,
                ))
    return PersonalInsightsRead(
        strong_topics=strong,
        weak_topics=weak,
        improving_topics=improving,
        declining_topics=declining,
        incomplete_lessons=incomplete_slugs,
        recommendations=recommendations[:8],
    )
