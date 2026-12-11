from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.models import (
    AdaptiveLearningHistory,
    AdaptivePolicy,
    AssessmentResult,
    LearnerProficiency,
    LearningPath,
    LearningPathItem,
    LearningTopic,
    Lesson,
    LessonProgress,
    TopicAssessment,
    TopicAssessmentAttempt,
    TopicRecommendation,
)
from app.schemas.adaptive import (
    AdaptiveLearningEventRead,
    LearnerProficiencyRead,
    LearningPathItemRead,
    LearningPathRead,
    LearningPathSummaryRead,
    TopicProficiencyRead,
    TopicRecommendationRead,
)
from app.models.user import User
from app.services.gamification import (
    XP_REWARDS,
    award_xp,
    record_learning_activity,
)


_PATH_OPTIONS = (
    selectinload(LearningPath.items)
    .selectinload(LearningPathItem.lesson)
    .selectinload(Lesson.topic),
    selectinload(LearningPath.items)
    .selectinload(LearningPathItem.lesson)
    .selectinload(Lesson.prerequisites),
    selectinload(LearningPath.topic_recommendations)
    .selectinload(TopicRecommendation.topic),
)


def classify_topic_score(
    score_percent: Decimal | float | int | None,
    policy: AdaptivePolicy,
) -> tuple[str, str, bool, bool]:
    if score_percent is None:
        return "needs_improvement", "beginner", True, False

    score = Decimal(str(score_percent))
    if score < 0 or score > 100:
        raise ValueError("Topic scores must be between 0 and 100.")
    if score <= policy.needs_improvement_max:
        return "needs_improvement", "beginner", True, False
    if score <= policy.developing_max:
        return "developing", "intermediate", True, False
    if score <= policy.proficient_max:
        return "proficient", "advanced", False, True
    return "strong", "advanced", False, True


def _get_policy(db: Session) -> AdaptivePolicy:
    policy = db.get(AdaptivePolicy, 1)
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Adaptive learning policy is not configured.",
        )
    return policy


def _get_recent_results(
    db: Session,
    user: User,
    limit: int,
) -> list[AssessmentResult]:
    return list(
        db.scalars(
            select(AssessmentResult)
            .options(selectinload(AssessmentResult.topic_performance))
            .where(AssessmentResult.user_id == user.id)
            .order_by(AssessmentResult.submitted_at.desc(), AssessmentResult.id.desc())
            .limit(limit)
        ).all()
    )


def _get_current_path(db: Session, user: User) -> LearningPath | None:
    return db.scalar(
        select(LearningPath)
        .options(*_PATH_OPTIONS)
        .where(
            LearningPath.user_id == user.id,
            LearningPath.is_current.is_(True),
        )
    )


def _completed_lessons_count(db: Session, user: User) -> int:
    return db.scalar(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == user.id,
            LessonProgress.status == "completed",
        )
    ) or 0


def _need_path_refresh(
    db: Session,
    user: User,
    path: LearningPath | None,
    latest_result: AssessmentResult,
    policy: AdaptivePolicy,
) -> bool:
    if (
        path is None
        or path.source_result_id != latest_result.id
        or path.policy_revision != policy.revision
        or path.completed_lessons_count != _completed_lessons_count(db, user)
    ):
        return True

    latest_topic_attempt_id = db.scalar(
        select(TopicAssessmentAttempt.id)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.score_percent.is_not(None),
        )
        .order_by(
            TopicAssessmentAttempt.submitted_at.desc(),
            TopicAssessmentAttempt.id.desc(),
        )
        .limit(1)
    )
    if latest_topic_attempt_id is None:
        return False
    generation_event = db.scalar(
        select(AdaptiveLearningHistory)
        .where(
            AdaptiveLearningHistory.user_id == user.id,
            AdaptiveLearningHistory.path_id == path.id,
            AdaptiveLearningHistory.event_type == "learning_path_generated",
        )
        .order_by(AdaptiveLearningHistory.id.desc())
        .limit(1)
    )
    generated_from_attempt = (
        generation_event.details.get("latest_topic_assessment_attempt_id")
        if generation_event is not None
        else None
    )
    return generated_from_attempt != latest_topic_attempt_id


def _recent_topic_attempt_scores(
    db: Session,
    user: User,
    per_topic_limit: int,
) -> list[tuple[TopicAssessmentAttempt, str]]:
    ranked_attempts = (
        select(
            TopicAssessmentAttempt.id.label("attempt_id"),
            TopicAssessment.topic_slug.label("topic_slug"),
            func.row_number()
            .over(
                partition_by=TopicAssessment.topic_slug,
                order_by=(
                    TopicAssessmentAttempt.submitted_at.desc(),
                    TopicAssessmentAttempt.id.desc(),
                ),
            )
            .label("topic_rank"),
        )
        .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.score_percent.is_not(None),
        )
        .subquery()
    )
    rows = db.execute(
        select(TopicAssessmentAttempt, ranked_attempts.c.topic_slug)
        .join(ranked_attempts, ranked_attempts.c.attempt_id == TopicAssessmentAttempt.id)
        .where(ranked_attempts.c.topic_rank <= per_topic_limit)
        .order_by(
            TopicAssessmentAttempt.submitted_at.desc(),
            TopicAssessmentAttempt.id.desc(),
        )
    ).all()
    return [(attempt, topic_slug) for attempt, topic_slug in rows]


def _score_map(result: AssessmentResult) -> dict[str, Decimal]:
    return {
        topic.topic_slug: Decimal(str(topic.score_percent))
        for topic in result.topic_performance
    }


def _format_percent(score: Decimal) -> str:
    return format(score, "f").rstrip("0").rstrip(".")


def _topic_reason(
    topic: LearningTopic,
    score: Decimal | None,
    difficulty: str,
    repeated_poor: int,
    attempts: int,
    policy: AdaptivePolicy,
) -> str:
    if score is None:
        return (
            f"No scored result is recorded for {topic.name}; we selected {difficulty} "
            "material as a cautious starting point."
        )
    if repeated_poor >= policy.repeated_poor_attempts:
        return (
            f"We prioritized {topic.name} because your score was at or below "
            f"{policy.needs_improvement_max}% in {repeated_poor} of your last "
            f"{attempts} assessments. Your latest score was {_format_percent(score)}%, "
            f"so {difficulty} material is appropriate."
        )
    if difficulty == "beginner":
        return (
            f"We recommended beginner-level lessons in {topic.name} because "
            f"your latest assessment score was {_format_percent(score)}%."
        )
    if difficulty == "intermediate":
        return (
            f"We recommended intermediate lessons in {topic.name} because your latest "
            f"assessment score was {_format_percent(score)}%."
        )
    return (
        f"We recommended advanced material in {topic.name} because your latest "
        f"assessment score was {_format_percent(score)}% and this topic is ready "
        "for advancement."
    )


def _topic_proficiency(
    db: Session,
    user: User,
    topic: LearningTopic,
    latest_result: AssessmentResult,
    score: Decimal | None,
    classification: str,
    difficulty: str,
    repeated_poor: int,
    needs_revision: bool,
    ready_for_advancement: bool,
) -> LearnerProficiency:
    proficiency = db.scalar(
        select(LearnerProficiency).where(
            LearnerProficiency.user_id == user.id,
            LearnerProficiency.topic_slug == topic.slug,
        )
    )
    if proficiency is None:
        proficiency = LearnerProficiency(
            user_id=user.id,
            topic_slug=topic.slug,
            latest_result_id=latest_result.id,
            score_percent=score,
            classification=classification,
            recommended_difficulty=difficulty,
            repeated_poor_attempts=repeated_poor,
            needs_revision=needs_revision,
            ready_for_advancement=ready_for_advancement,
        )
        db.add(proficiency)
    else:
        proficiency.latest_result_id = latest_result.id
        proficiency.score_percent = score
        proficiency.classification = classification
        proficiency.recommended_difficulty = difficulty
        proficiency.repeated_poor_attempts = repeated_poor
        proficiency.needs_revision = needs_revision
        proficiency.ready_for_advancement = ready_for_advancement
    return proficiency


def _is_mastered(topic_slug: str, scores: dict[str, Decimal], policy: AdaptivePolicy) -> bool:
    score = scores.get(topic_slug)
    return score is not None and score > policy.developing_max


def _create_learning_path(
    db: Session,
    user: User,
    latest_result: AssessmentResult,
    policy: AdaptivePolicy,
) -> LearningPath:
    topics = list(
        db.scalars(
            select(LearningTopic)
            .options(
                selectinload(LearningTopic.lessons)
                .selectinload(Lesson.prerequisites)
                .selectinload(Lesson.topic),
            )
            .where(LearningTopic.is_active.is_(True))
            .order_by(LearningTopic.sort_order)
        ).all()
    )
    if not topics:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The adaptive learning catalog is empty.",
        )

    recent_results = _get_recent_results(db, user, policy.history_window)
    topic_attempt_scores = _recent_topic_attempt_scores(db, user, policy.history_window)
    score_history: dict[str, list[tuple[datetime, Decimal]]] = {}
    for result in recent_results:
        for performance in result.topic_performance:
            score_history.setdefault(performance.topic_slug, []).append(
                (result.submitted_at, Decimal(str(performance.score_percent)))
            )
    for attempt, topic_slug in topic_attempt_scores:
        score_history.setdefault(topic_slug, []).append(
            (attempt.submitted_at, Decimal(str(attempt.score_percent)))
        )
    recent_topic_scores = {
        topic_slug: sorted(events, key=lambda event: event[0], reverse=True)[:policy.history_window]
        for topic_slug, events in score_history.items()
    }
    latest_scores = {
        topic_slug: events[0][1]
        for topic_slug, events in recent_topic_scores.items()
        if events
    }
    latest_topic_attempt_id = (
        max(
            (attempt for attempt, _ in topic_attempt_scores),
            key=lambda attempt: (attempt.submitted_at, attempt.id),
        ).id
        if topic_attempt_scores
        else None
    )
    progress_rows = list(
        db.scalars(
            select(LessonProgress)
            .where(LessonProgress.user_id == user.id)
        ).all()
    )
    progress_by_lesson = {row.lesson_id: row for row in progress_rows}
    completed_lesson_ids = {
        row.lesson_id for row in progress_rows if row.status == "completed"
    }

    topic_context: dict[str, dict[str, object]] = {}
    for topic in topics:
        topic_history = recent_topic_scores.get(topic.slug, [])
        score = topic_history[0][1] if topic_history else None
        classification, difficulty, needs_revision, ready_for_advancement = classify_topic_score(
            score,
            policy,
        )
        repeated_poor = sum(
            1
            for _, attempt_score in topic_history
            if attempt_score <= policy.needs_improvement_max
        )
        target_lessons = [
            lesson
            for lesson in topic.lessons
            if lesson.is_active
            and lesson.difficulty == difficulty
            and lesson.id not in completed_lesson_ids
        ]
        reason = _topic_reason(
            topic,
            score,
            difficulty,
            repeated_poor,
            len(topic_history),
            policy,
        )
        topic_context[topic.slug] = {
            "topic": topic,
            "score": score,
            "classification": classification,
            "difficulty": difficulty,
            "needs_revision": needs_revision,
            "ready_for_advancement": ready_for_advancement,
            "repeated_poor": repeated_poor,
            "reason": reason,
            "targets": target_lessons,
        }
        _topic_proficiency(
            db,
            user,
            topic,
            latest_result,
            score,
            classification,
            difficulty,
            repeated_poor,
            needs_revision,
            ready_for_advancement,
        )

    priority_order = sorted(
        topics,
        key=lambda topic: (
            0
            if topic_context[topic.slug]["repeated_poor"] >= policy.repeated_poor_attempts
            else 1,
            -int(topic_context[topic.slug]["repeated_poor"]),
            {
                "needs_improvement": 0,
                "developing": 1,
                "proficient": 2,
                "strong": 3,
            }[str(topic_context[topic.slug]["classification"])],
            topic_context[topic.slug]["score"]
            if topic_context[topic.slug]["score"] is not None
            else Decimal("-1"),
            topic.sort_order,
        ),
    )
    priority_by_topic = {topic.slug: index + 1 for index, topic in enumerate(priority_order)}

    selected_reasons: dict[int, str] = {}
    for topic in priority_order:
        context = topic_context[topic.slug]
        for lesson in context["targets"]:
            selected_reasons[lesson.id] = str(context["reason"])

    visiting: set[int] = set()

    def add_unmet_prerequisites(lesson: Lesson, target: Lesson) -> None:
        if lesson.id in visiting:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The lesson catalog contains a prerequisite cycle.",
            )
        visiting.add(lesson.id)
        for prerequisite in lesson.prerequisites:
            if prerequisite.id in completed_lesson_ids or _is_mastered(
                prerequisite.topic_slug,
                latest_scores,
                policy,
            ):
                continue
            prerequisite_score = latest_scores.get(prerequisite.topic_slug)
            assessment_context = (
                f"your latest {prerequisite.topic.name} score was "
                f"{_format_percent(prerequisite_score)}%"
                if prerequisite_score is not None
                else f"no scored assessment is recorded for {prerequisite.topic.name}"
            )
            selected_reasons.setdefault(
                prerequisite.id,
                (
                    f"We included {prerequisite.title} as a prerequisite for "
                    f"{target.title}; {assessment_context}. Completing it builds "
                    "the foundation required for that advanced material."
                ),
            )
            add_unmet_prerequisites(prerequisite, target)
        visiting.remove(lesson.id)

    original_targets = [
        lesson
        for topic in priority_order
        for lesson in topic_context[topic.slug]["targets"]
    ]
    for target in original_targets:
        add_unmet_prerequisites(target, target)

    completed_lessons = [
        lesson
        for topic in priority_order
        for lesson in topic.lessons
        if lesson.is_active and lesson.id in completed_lesson_ids
    ]
    lesson_by_id = {
        lesson.id: lesson
        for topic in topics
        for lesson in topic.lessons
        if lesson.id in selected_reasons
    }
    for lesson in completed_lessons:
        lesson_by_id[lesson.id] = lesson
        selected_reasons.setdefault(
            lesson.id,
            f"You completed {lesson.title}; it remains here as part of your learning history.",
        )
    if len(lesson_by_id) != len(selected_reasons):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="A recommended lesson is missing from the active catalog.",
        )

    dependencies: dict[int, set[int]] = {}
    for lesson_id, lesson in lesson_by_id.items():
        if lesson_id in completed_lesson_ids:
            continue
        dependencies[lesson_id] = {
            prerequisite.id
            for prerequisite in lesson.prerequisites
            if prerequisite.id in selected_reasons
            and prerequisite.id not in completed_lesson_ids
            and not _is_mastered(prerequisite.topic_slug, latest_scores, policy)
        }

    ordered_ids: list[int] = []
    remaining_ids = set(dependencies)
    while remaining_ids:
        ready_ids = [
            lesson_id
            for lesson_id in remaining_ids
            if dependencies[lesson_id].issubset(set(ordered_ids))
        ]
        if not ready_ids:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The lesson catalog contains an unsatisfied prerequisite cycle.",
            )
        ready_ids.sort(
            key=lambda lesson_id: (
                priority_by_topic.get(lesson_by_id[lesson_id].topic_slug, len(topics) + 1),
                lesson_by_id[lesson_id].sequence,
                lesson_by_id[lesson_id].title,
            ),
        )
        next_id = ready_ids[0]
        ordered_ids.append(next_id)
        remaining_ids.remove(next_id)

    ordered_ids = [lesson.id for lesson in completed_lessons] + ordered_ids

    current_path = db.scalar(
        select(LearningPath).where(
            LearningPath.user_id == user.id,
            LearningPath.is_current.is_(True),
        )
    )
    if current_path is not None:
        current_path.is_current = False
    latest_version = db.scalar(
        select(func.max(LearningPath.version)).where(LearningPath.user_id == user.id)
    )
    completed_count = _completed_lessons_count(db, user)
    path = LearningPath(
        user_id=user.id,
        source_result_id=latest_result.id,
        policy_revision=policy.revision,
        completed_lessons_count=completed_count,
        version=(latest_version or 0) + 1,
        overall_proficiency_level=latest_result.proficiency_level,
        is_current=True,
    )
    db.add(path)
    db.flush()

    for topic in topics:
        context = topic_context[topic.slug]
        target_count = len(context["targets"])
        repeated_poor = int(context["repeated_poor"])
        score = context["score"]
        db.add(
            TopicRecommendation(
                path_id=path.id,
                user_id=user.id,
                topic_slug=topic.slug,
                score_percent=score,
                classification=str(context["classification"]),
                recommended_difficulty=str(context["difficulty"]),
                priority=priority_by_topic[topic.slug],
                repeated_poor_attempts=repeated_poor,
                recommended_lesson_count=target_count,
                is_recommended=target_count > 0,
                needs_revision=bool(context["needs_revision"]),
                ready_for_advancement=bool(context["ready_for_advancement"]),
                reason=str(context["reason"]),
            )
        )

    has_in_progress = any(
        progress_by_lesson.get(lesson_id) is not None
        and progress_by_lesson[lesson_id].status == "in_progress"
        for lesson_id in ordered_ids
    )
    recommended_assigned = has_in_progress
    for position, lesson_id in enumerate(ordered_ids, start=1):
        lesson = lesson_by_id[lesson_id]
        progress = progress_by_lesson.get(lesson_id)
        unsatisfied = [] if progress is not None and progress.status == "completed" else [
            prerequisite
            for prerequisite in lesson.prerequisites
            if prerequisite.id not in completed_lesson_ids
            and not _is_mastered(prerequisite.topic_slug, latest_scores, policy)
        ]
        if progress is not None and progress.status == "completed":
            item_status = "completed"
        elif progress is not None and progress.status == "in_progress":
            item_status = "in_progress"
        elif unsatisfied:
            item_status = "locked"
        elif not recommended_assigned:
            item_status = "recommended"
            recommended_assigned = True
        else:
            item_status = "upcoming"

        lock_reason = None
        if unsatisfied:
            prerequisite_names = ", ".join(item.title for item in unsatisfied)
            lock_reason = f"Complete {prerequisite_names} first or demonstrate proficiency in those topics."
        db.add(
            LearningPathItem(
                path_id=path.id,
                lesson_id=lesson.id,
                position=position,
                status=item_status,
                recommendation_reason=selected_reasons[lesson_id],
                lock_reason=lock_reason,
            )
        )

    db.add(
        AdaptiveLearningHistory(
            user_id=user.id,
            path_id=path.id,
            event_type="learning_path_generated",
            details={
                "version": path.version,
                "source_result_id": latest_result.id,
                "overall_proficiency_level": latest_result.proficiency_level,
                "lesson_count": len(ordered_ids),
                "latest_topic_assessment_attempt_id": latest_topic_attempt_id,
                "topic_scores": {
                    slug: str(score) if score is not None else None
                    for slug, score in latest_scores.items()
                },
            },
        )
    )
    db.flush()
    return path


def _load_path(db: Session, user: User, path_id: int) -> LearningPath:
    path = db.scalar(
        select(LearningPath)
        .options(*_PATH_OPTIONS)
        .where(LearningPath.id == path_id, LearningPath.user_id == user.id)
    )
    if path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Learning path not found.",
        )
    return path


def _serialize_path(db: Session, path: LearningPath) -> LearningPathRead:
    completed_lessons = db.scalar(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == path.user_id,
            LessonProgress.status == "completed",
        )
    ) or 0
    total_lessons = db.scalar(
        select(func.count(Lesson.id)).where(Lesson.is_active.is_(True))
    ) or 0
    progress_percent = (
        (Decimal(completed_lessons) * Decimal("100") / Decimal(total_lessons)).quantize(
            Decimal("0.01"),
        )
        if total_lessons
        else Decimal("0")
    )
    topic_recommendations = [
        TopicRecommendationRead(
            topic_slug=item.topic_slug,
            topic_name=item.topic.name,
            score_percent=item.score_percent,
            classification=item.classification,
            recommended_difficulty=item.recommended_difficulty,
            priority=item.priority,
            repeated_poor_attempts=item.repeated_poor_attempts,
            recommended_lesson_count=item.recommended_lesson_count,
            is_recommended=item.is_recommended,
            needs_revision=item.needs_revision,
            ready_for_advancement=item.ready_for_advancement,
            reason=item.reason,
        )
        for item in path.topic_recommendations
    ]
    items = [
        LearningPathItemRead(
            id=item.id,
            position=item.position,
            lesson_slug=item.lesson.slug,
            title=item.lesson.title,
            topic_slug=item.lesson.topic_slug,
            topic_name=item.lesson.topic.name,
            summary=item.lesson.summary,
            content=item.lesson.content,
            difficulty=item.lesson.difficulty,
            estimated_minutes=item.lesson.estimated_minutes,
            learning_objectives=item.lesson.learning_objectives,
            practice_exercises=item.lesson.practice_exercises,
            assessment_recommendation=item.lesson.assessment_recommendation,
            prerequisite_slugs=sorted(prerequisite.slug for prerequisite in item.lesson.prerequisites),
            status=item.status,
            is_locked=item.status == "locked",
            lock_reason=item.lock_reason,
            recommendation_reason=item.recommendation_reason,
        )
        for item in path.items
    ]
    strong_topics = [
        item.topic_name
        for item in topic_recommendations
        if item.ready_for_advancement
    ]
    weak_topics = [
        item.topic_name
        for item in topic_recommendations
        if item.needs_revision
    ]
    return LearningPathRead(
        id=path.id,
        version=path.version,
        source_result_id=path.source_result_id,
        generated_at=path.generated_at,
        overall_proficiency_level=path.overall_proficiency_level,
        completed_lessons=completed_lessons,
        total_lessons=total_lessons,
        overall_progress_percent=progress_percent,
        strong_topics=strong_topics,
        weak_topics=weak_topics,
        topic_recommendations=topic_recommendations,
        items=items,
    )


def generate_learning_path(db: Session, user: User, force: bool = False) -> LearningPathRead:
    policy = _get_policy(db)
    recent_results = _get_recent_results(db, user, 1)
    if not recent_results:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complete an assessment before generating a personalized learning path.",
        )
    latest_result = recent_results[0]
    current_path = _get_current_path(db, user)
    if not force and not _need_path_refresh(db, user, current_path, latest_result, policy):
        return _serialize_path(db, current_path)

    try:
        path = _create_learning_path(db, user, latest_result, policy)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return _serialize_path(db, _load_path(db, user, path.id))


def get_current_learning_path(db: Session, user: User) -> LearningPathRead:
    return generate_learning_path(db, user)


def get_learner_proficiency(db: Session, user: User) -> LearnerProficiencyRead:
    path = get_current_learning_path(db, user)
    rows = db.execute(
        select(LearnerProficiency, LearningTopic)
        .join(LearningTopic, LearnerProficiency.topic_slug == LearningTopic.slug)
        .where(LearnerProficiency.user_id == user.id)
        .order_by(LearningTopic.sort_order)
    ).all()
    return LearnerProficiencyRead(
        overall_proficiency_level=path.overall_proficiency_level,
        latest_result_id=path.source_result_id,
        topics=[
            TopicProficiencyRead(
                topic_slug=proficiency.topic_slug,
                topic_name=topic.name,
                score_percent=proficiency.score_percent,
                classification=proficiency.classification,
                recommended_difficulty=proficiency.recommended_difficulty,
                repeated_poor_attempts=proficiency.repeated_poor_attempts,
                needs_revision=proficiency.needs_revision,
                ready_for_advancement=proficiency.ready_for_advancement,
                explanation=next(
                    (
                        recommendation.reason
                        for recommendation in path.topic_recommendations
                        if recommendation.topic_slug == proficiency.topic_slug
                    ),
                    "",
                ),
            )
            for proficiency, topic in rows
        ],
    )


def get_topic_recommendations(db: Session, user: User) -> list[TopicRecommendationRead]:
    return get_current_learning_path(db, user).topic_recommendations


def _prerequisite_lock_reason(
    db: Session,
    user: User,
    lesson: Lesson,
) -> str | None:
    policy = _get_policy(db)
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
        return None
    names = ", ".join(item.title for item in unsatisfied)
    return f"Complete {names} first or demonstrate proficiency in those topics."


def update_lesson_progress(
    db: Session,
    user: User,
    lesson_slug: str,
    new_status: str,
    allow_unplanned: bool = False,
) -> LearningPathRead:
    current_path = get_current_learning_path(db, user)
    lesson = db.scalar(
        select(Lesson)
        .options(selectinload(Lesson.prerequisites))
        .where(Lesson.slug == lesson_slug, Lesson.is_active.is_(True))
    )
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")

    progress = db.scalar(
        select(LessonProgress).where(
            LessonProgress.user_id == user.id,
            LessonProgress.lesson_id == lesson.id,
        )
    )
    if progress is not None and progress.status == "completed":
        if new_status == "completed":
            return current_path
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A completed lesson cannot be moved back to in progress.",
        )

    path_item = db.scalar(
        select(LearningPathItem).where(
            LearningPathItem.path_id == current_path.id,
            LearningPathItem.lesson_id == lesson.id,
        )
    )
    if path_item is not None and path_item.status == "locked":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=path_item.lock_reason or "Complete the lesson prerequisites first.",
        )
    if path_item is None and not allow_unplanned:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This lesson is not part of your current learning path.",
        )
    if path_item is None:
        lock_reason = _prerequisite_lock_reason(db, user, lesson)
        if lock_reason is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=lock_reason)
    if (
        progress is not None
        and progress.status == new_status
        and path_item.status == new_status
    ):
        return current_path

    now = datetime.now(timezone.utc)
    previous_status = progress.status if progress is not None else "not_started"
    try:
        if progress is None:
            progress = LessonProgress(
                user_id=user.id,
                lesson_id=lesson.id,
                status=new_status,
                started_at=now,
                completed_at=now if new_status == "completed" else None,
            )
            db.add(progress)
        else:
            progress.status = new_status
            progress.started_at = progress.started_at or now
            progress.completed_at = now if new_status == "completed" else None
        if path_item is not None:
            path_item.status = new_status
            path_item.updated_at = now
        db.add(
            AdaptiveLearningHistory(
                user_id=user.id,
                path_id=current_path.id,
                event_type="lesson_progress_updated",
                details={
                    "lesson_slug": lesson.slug,
                    "lesson_title": lesson.title,
                    "previous_status": previous_status,
                    "new_status": new_status,
                },
            )
        )
        db.flush()
        if new_status == "completed":
            award_xp(
                db,
                user,
                "lesson_completed",
                lesson.slug,
                XP_REWARDS["lesson_completed"],
                f"Completed lesson: {lesson.title}",
            )
            record_learning_activity(
                db,
                user,
                "lesson_completed",
                lesson.slug,
            )
            latest_result = _get_recent_results(db, user, 1)[0]
            policy = _get_policy(db)
            _create_learning_path(db, user, latest_result, policy)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    refreshed_path = db.scalar(
        select(LearningPath.id).where(
            LearningPath.user_id == user.id,
            LearningPath.is_current.is_(True),
        )
    )
    if refreshed_path is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The learning path could not be refreshed after progress was saved.",
        )
    return _serialize_path(db, _load_path(db, user, refreshed_path))


def refresh_learning_path(db: Session, user: User) -> LearningPathRead:
    return generate_learning_path(db, user, force=True)


def get_adaptive_history(db: Session, user: User) -> tuple[list[LearningPathSummaryRead], list[AdaptiveLearningEventRead]]:
    paths = list(
        db.scalars(
            select(LearningPath)
            .options(selectinload(LearningPath.items))
            .where(LearningPath.user_id == user.id)
            .order_by(LearningPath.generated_at.desc(), LearningPath.id.desc())
            .limit(25)
        ).all()
    )
    events = list(
        db.scalars(
            select(AdaptiveLearningHistory)
            .where(AdaptiveLearningHistory.user_id == user.id)
            .order_by(AdaptiveLearningHistory.created_at.desc(), AdaptiveLearningHistory.id.desc())
            .limit(50)
        ).all()
    )
    return (
        [
            LearningPathSummaryRead(
                id=path.id,
                version=path.version,
                source_result_id=path.source_result_id,
                overall_proficiency_level=path.overall_proficiency_level,
                is_current=path.is_current,
                generated_at=path.generated_at,
                item_count=len(path.items),
            )
            for path in paths
        ],
        [
            AdaptiveLearningEventRead(
                id=event.id,
                path_id=event.path_id,
                event_type=event.event_type,
                details=event.details,
                created_at=event.created_at,
            )
            for event in events
        ],
    )
