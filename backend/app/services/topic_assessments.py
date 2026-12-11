from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import (
    AdaptiveLearningHistory,
    AdaptivePolicy,
    AssessmentQuestion,
    LearnerProficiency,
    LearningTopic,
    TopicAssessment,
    TopicAssessmentAnswer,
    TopicAssessmentAttempt,
)
from app.models.user import User
from app.schemas.learning import (
    TopicAssessmentAttemptRead,
    TopicAssessmentHistoryRead,
    TopicAssessmentQuestionRead,
    TopicAssessmentQuestionReviewRead,
    TopicAssessmentRecommendationRead,
    TopicAssessmentResultRead,
    TopicAssessmentStartRead,
)
from app.services.adaptive import (
    classify_topic_score,
    get_current_learning_path,
    refresh_learning_path,
)
from app.services.gamification import (
    XP_REWARDS,
    award_xp,
    record_learning_activity,
)


_QUESTION_DIFFICULTY_RANK = {"easy": 0, "medium": 1, "difficult": 2}
_TARGET_DIFFICULTY_RANK = {"beginner": 0, "intermediate": 1, "advanced": 2}


def _topic_assessment(db: Session, topic_slug: str, difficulty: str) -> TopicAssessment:
    assessment = db.scalar(
        select(TopicAssessment).where(
            TopicAssessment.topic_slug == topic_slug,
            TopicAssessment.difficulty == difficulty,
            TopicAssessment.is_active.is_(True),
        )
    )
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No topic assessment is available for this learning level.",
        )
    return assessment


def _get_owned_attempt(db: Session, user: User, attempt_id: str) -> TopicAssessmentAttempt:
    attempt = db.scalar(
        select(TopicAssessmentAttempt).where(
            TopicAssessmentAttempt.id == attempt_id,
            TopicAssessmentAttempt.user_id == user.id,
        )
    )
    if attempt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment attempt not found.")
    return attempt


def _attempt_questions(
    db: Session,
    attempt: TopicAssessmentAttempt,
) -> list[AssessmentQuestion]:
    questions = list(
        db.scalars(
            select(AssessmentQuestion).where(
                AssessmentQuestion.id.in_(attempt.question_order),
                AssessmentQuestion.is_active.is_(True),
            )
        ).all()
    )
    questions_by_id = {question.id: question for question in questions}
    ordered_questions = [
        questions_by_id[question_id]
        for question_id in attempt.question_order
        if question_id in questions_by_id
    ]
    if len(ordered_questions) != len(attempt.question_order):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The topic assessment question bank is incomplete.",
        )
    return ordered_questions


def _serialize_questions(
    questions: list[AssessmentQuestion],
) -> list[TopicAssessmentQuestionRead]:
    return [
        TopicAssessmentQuestionRead(
            id=question.id,
            question_text=question.question_text,
            options=question.options,
            topic_slug=question.topic_slug,
            topic_name=question.topic_name,
            difficulty=question.difficulty,
            marks=question.marks,
        )
        for question in questions
    ]


def _serialize_result(
    db: Session,
    user: User,
    attempt: TopicAssessmentAttempt,
) -> TopicAssessmentResultRead:
    if attempt.status not in ("submitted", "expired") or attempt.submitted_at is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Submit the assessment before requesting its result.",
        )
    if attempt.adaptive_path_version is None:
        refreshed_path = get_current_learning_path(db, user)
        attempt.adaptive_path_version = refreshed_path.version
        try:
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise

    assessment = db.get(TopicAssessment, attempt.topic_assessment_id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The topic assessment configuration is unavailable.",
        )
    topic = db.get(LearningTopic, assessment.topic_slug)
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The topic assessment is not linked to a learning topic.",
        )
    answers = db.scalars(
        select(TopicAssessmentAnswer).where(TopicAssessmentAnswer.attempt_id == attempt.id)
    ).all()
    answers_by_question = {answer.question_id: answer for answer in answers}
    question_reviews = []
    for question in _attempt_questions(db, attempt):
        answer = answers_by_question.get(question.id)
        selected_option_index = answer.selected_option_index if answer else None
        question_reviews.append(
            TopicAssessmentQuestionReviewRead(
                id=question.id,
                question_text=question.question_text,
                options=question.options,
                topic_slug=question.topic_slug,
                topic_name=question.topic_name,
                difficulty=question.difficulty,
                marks=question.marks,
                selected_option_index=selected_option_index,
                correct_option_index=question.correct_option_index,
                is_correct=selected_option_index == question.correct_option_index,
                explanation=question.explanation,
            )
        )
    return TopicAssessmentResultRead(
        attempt_id=attempt.id,
        attempt_number=attempt.attempt_number,
        topic_slug=assessment.topic_slug,
        topic_name=topic.name,
        difficulty=assessment.difficulty,
        status=attempt.status,
        total_questions=attempt.total_questions or len(question_reviews),
        attempted_questions=attempt.attempted_questions or 0,
        correct_answers=attempt.correct_answers or 0,
        score_percent=attempt.score_percent or Decimal("0"),
        passed=bool(attempt.passed),
        auto_submitted=attempt.auto_submitted,
        submitted_at=attempt.submitted_at,
        updated_proficiency=attempt.proficiency_classification or "needs_improvement",
        adaptive_path_version=attempt.adaptive_path_version,
        questions=question_reviews,
    )


def _serialize_attempt(
    db: Session,
    user: User,
    attempt: TopicAssessmentAttempt,
) -> TopicAssessmentAttemptRead:
    assessment = db.get(TopicAssessment, attempt.topic_assessment_id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The topic assessment configuration is unavailable.",
        )
    topic = db.get(LearningTopic, assessment.topic_slug)
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The topic assessment is not linked to a learning topic.",
        )
    result = None
    question_reads = []
    saved_answers: dict[int, int | None] = {}
    if attempt.status == "in_progress":
        questions = _attempt_questions(db, attempt)
        question_reads = _serialize_questions(questions)
        saved_answers = {
            answer.question_id: answer.selected_option_index
            for answer in db.scalars(
                select(TopicAssessmentAnswer).where(
                    TopicAssessmentAnswer.attempt_id == attempt.id,
                )
            ).all()
        }
    else:
        result = _serialize_result(db, user, attempt)
    return TopicAssessmentAttemptRead(
        status=attempt.status,
        attempt_id=attempt.id,
        attempt_number=attempt.attempt_number,
        topic_slug=assessment.topic_slug,
        topic_name=topic.name,
        title=assessment.title,
        difficulty=assessment.difficulty,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        duration_seconds=assessment.duration_seconds,
        questions=question_reads,
        saved_answers=saved_answers,
        result=result,
    )


def get_topic_assessment_recommendation(
    db: Session,
    user: User,
    topic_slug: str,
) -> TopicAssessmentRecommendationRead:
    path = get_current_learning_path(db, user)
    recommendation = next(
        (
            item
            for item in path.topic_recommendations
            if item.topic_slug == topic_slug
        ),
        None,
    )
    if recommendation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
    latest = db.scalar(
        select(TopicAssessmentAttempt)
        .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessment.topic_slug == topic_slug,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.score_percent.is_not(None),
        )
        .order_by(
            TopicAssessmentAttempt.submitted_at.desc(),
            TopicAssessmentAttempt.id.desc(),
        )
        .limit(1)
    )
    attempt_count = db.scalar(
        select(func.count(TopicAssessmentAttempt.id))
        .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessment.topic_slug == topic_slug,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
        )
    ) or 0
    topic = db.get(LearningTopic, topic_slug)
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
    return TopicAssessmentRecommendationRead(
        topic_slug=topic_slug,
        topic_name=topic.name,
        difficulty=recommendation.recommended_difficulty,
        latest_score_percent=latest.score_percent if latest is not None else None,
        attempt_count=attempt_count,
        reason=recommendation.reason,
    )


def start_topic_assessment(
    db: Session,
    user: User,
    topic_slug: str,
) -> TopicAssessmentStartRead:
    path = get_current_learning_path(db, user)
    recommendation = next(
        (
            item
            for item in path.topic_recommendations
            if item.topic_slug == topic_slug
        ),
        None,
    )
    if recommendation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
    assessment = _topic_assessment(db, topic_slug, recommendation.recommended_difficulty)
    now = datetime.now(timezone.utc)
    active_attempt = db.scalar(
        select(TopicAssessmentAttempt).where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.topic_assessment_id == assessment.id,
            TopicAssessmentAttempt.status == "in_progress",
        )
    )
    if active_attempt is not None:
        if active_attempt.expires_at <= now:
            _submit_topic_assessment(db, user, active_attempt, auto_submitted=True)
            path = get_current_learning_path(db, user)
            recommendation = next(
                item for item in path.topic_recommendations if item.topic_slug == topic_slug
            )
            assessment = _topic_assessment(
                db,
                topic_slug,
                recommendation.recommended_difficulty,
            )
        else:
            return TopicAssessmentStartRead(**_serialize_attempt(db, user, active_attempt).model_dump(
                exclude={"result"},
            ))

    bank_questions = list(
        db.scalars(
            select(AssessmentQuestion).where(
                AssessmentQuestion.assessment_id == assessment.assessment_id,
                AssessmentQuestion.topic_slug == topic_slug,
                AssessmentQuestion.is_active.is_(True),
            ).order_by(AssessmentQuestion.question_key)
        ).all()
    )
    if len(bank_questions) < assessment.question_count:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="There are not enough active questions for this topic assessment.",
        )
    previous_attempt_number = db.scalar(
        select(func.max(TopicAssessmentAttempt.attempt_number)).where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.topic_assessment_id == assessment.id,
        )
    ) or 0
    rotation = previous_attempt_number % len(bank_questions)
    bank_questions = bank_questions[rotation:] + bank_questions[:rotation]
    target_rank = _TARGET_DIFFICULTY_RANK[assessment.difficulty]
    question_order = [
        question.id
        for question in sorted(
            bank_questions,
            key=lambda question: (
                abs(_QUESTION_DIFFICULTY_RANK[question.difficulty] - target_rank),
                (
                    -_QUESTION_DIFFICULTY_RANK[question.difficulty]
                    if assessment.difficulty == "intermediate"
                    else _QUESTION_DIFFICULTY_RANK[question.difficulty]
                ),
            ),
        )[:assessment.question_count]
    ]
    attempt = TopicAssessmentAttempt(
        id=str(uuid4()),
        user_id=user.id,
        topic_assessment_id=assessment.id,
        attempt_number=previous_attempt_number + 1,
        started_at=now,
        expires_at=now + timedelta(seconds=assessment.duration_seconds),
        status="in_progress",
        question_order=question_order,
    )
    db.add(attempt)
    try:
        db.commit()
        db.refresh(attempt)
    except IntegrityError:
        db.rollback()
        existing_attempt = db.scalar(
            select(TopicAssessmentAttempt).where(
                TopicAssessmentAttempt.user_id == user.id,
                TopicAssessmentAttempt.topic_assessment_id == assessment.id,
                TopicAssessmentAttempt.status == "in_progress",
            )
        )
        if existing_attempt is not None:
            return TopicAssessmentStartRead(
                **_serialize_attempt(db, user, existing_attempt).model_dump(exclude={"result"}),
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A topic assessment attempt could not be started. Please try again.",
        ) from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return TopicAssessmentStartRead(
        status="in_progress",
        attempt_id=attempt.id,
        attempt_number=attempt.attempt_number,
        topic_slug=topic_slug,
        topic_name=next(item.topic_name for item in path.topic_recommendations if item.topic_slug == topic_slug),
        title=assessment.title,
        difficulty=assessment.difficulty,
        started_at=attempt.started_at,
        expires_at=attempt.expires_at,
        duration_seconds=assessment.duration_seconds,
        questions=_serialize_questions(_attempt_questions(db, attempt)),
        saved_answers={},
    )


def get_topic_assessment_attempt(
    db: Session,
    user: User,
    attempt_id: str,
) -> TopicAssessmentAttemptRead:
    attempt = _get_owned_attempt(db, user, attempt_id)
    if attempt.status == "in_progress" and attempt.expires_at <= datetime.now(timezone.utc):
        _submit_topic_assessment(db, user, attempt, auto_submitted=True)
        attempt = _get_owned_attempt(db, user, attempt_id)
    return _serialize_attempt(db, user, attempt)


def save_topic_assessment_answer(
    db: Session,
    user: User,
    attempt_id: str,
    question_id: int,
    selected_option_index: int | None,
) -> None:
    attempt = _get_owned_attempt(db, user, attempt_id)
    if attempt.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This assessment attempt is already closed.",
        )
    if attempt.expires_at <= datetime.now(timezone.utc):
        _submit_topic_assessment(db, user, attempt, auto_submitted=True)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The assessment time limit has elapsed.",
        )
    if question_id not in attempt.question_order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found in this attempt.")
    question = db.get(AssessmentQuestion, question_id)
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The assessment question is unavailable.",
        )
    if selected_option_index is not None and selected_option_index >= len(question.options):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="The selected answer is not available for this question.",
        )
    answer = db.scalar(
        select(TopicAssessmentAnswer).where(
            TopicAssessmentAnswer.attempt_id == attempt.id,
            TopicAssessmentAnswer.question_id == question_id,
        )
    )
    if answer is None:
        if selected_option_index is not None:
            db.add(
                TopicAssessmentAnswer(
                    attempt_id=attempt.id,
                    question_id=question_id,
                    selected_option_index=selected_option_index,
                )
            )
    elif selected_option_index is None:
        db.delete(answer)
    else:
        answer.selected_option_index = selected_option_index
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def _submit_topic_assessment(
    db: Session,
    user: User,
    attempt: TopicAssessmentAttempt,
    auto_submitted: bool,
) -> TopicAssessmentResultRead:
    if attempt.status in ("submitted", "expired"):
        return _serialize_result(db, user, attempt)
    path = get_current_learning_path(db, user)
    assessment = db.get(TopicAssessment, attempt.topic_assessment_id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The topic assessment configuration is unavailable.",
        )
    answers = db.scalars(
        select(TopicAssessmentAnswer).where(TopicAssessmentAnswer.attempt_id == attempt.id)
    ).all()
    answers_by_question = {answer.question_id: answer for answer in answers}
    questions = _attempt_questions(db, attempt)
    correct_answers = sum(
        1
        for question in questions
        if (
            answer := answers_by_question.get(question.id)
        ) is not None
        and answer.selected_option_index == question.correct_option_index
    )
    attempted_questions = sum(
        1
        for answer in answers
        if answer.selected_option_index is not None
    )
    score_percent = (
        (Decimal(correct_answers) * Decimal("100") / Decimal(len(questions))).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )
        if questions
        else Decimal("0")
    )
    policy = db.get(AdaptivePolicy, 1)
    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Adaptive learning policy is not configured.",
        )
    classification, _, _, _ = classify_topic_score(score_percent, policy)
    now = datetime.now(timezone.utc)
    attempt.status = "expired" if auto_submitted else "submitted"
    attempt.submitted_at = now
    attempt.total_questions = len(questions)
    attempt.attempted_questions = attempted_questions
    attempt.correct_answers = correct_answers
    attempt.score_percent = score_percent
    attempt.passed = score_percent >= assessment.pass_percent
    attempt.proficiency_classification = classification
    attempt.auto_submitted = auto_submitted
    if not auto_submitted and attempt.passed:
        award_xp(
            db,
            user,
            "assessment_completed",
            attempt.id,
            XP_REWARDS["assessment_completed"],
            f"Completed topic assessment: {assessment.topic_slug}",
        )
        if score_percent >= Decimal("90"):
            award_xp(
                db,
                user,
                "high_assessment_score",
                attempt.id,
                XP_REWARDS["high_assessment_score"],
                f"Earned {score_percent}% in {assessment.topic_slug}",
            )
        if score_percent == Decimal("100"):
            award_xp(
                db,
                user,
                "perfect_assessment_score",
                attempt.id,
                XP_REWARDS["perfect_assessment_score"],
                f"Achieved a perfect score in {assessment.topic_slug}",
            )
        record_learning_activity(
            db,
            user,
            "assessment_completed",
            attempt.id,
        )
    db.add(
        AdaptiveLearningHistory(
            user_id=user.id,
            path_id=path.id,
            event_type="topic_assessment_submitted",
            details={
                "attempt_id": attempt.id,
                "attempt_number": attempt.attempt_number,
                "topic_slug": assessment.topic_slug,
                "difficulty": assessment.difficulty,
                "score_percent": str(score_percent),
                "passed": bool(attempt.passed),
                "auto_submitted": auto_submitted,
            },
        )
    )
    try:
        db.commit()
        db.refresh(attempt)
    except SQLAlchemyError:
        db.rollback()
        raise

    updated_path = refresh_learning_path(db, user)
    attempt.adaptive_path_version = updated_path.version
    try:
        db.commit()
        db.refresh(attempt)
    except SQLAlchemyError:
        db.rollback()
        raise
    return _serialize_result(db, user, attempt)


def submit_topic_assessment(
    db: Session,
    user: User,
    attempt_id: str,
) -> TopicAssessmentResultRead:
    attempt = _get_owned_attempt(db, user, attempt_id)
    return _submit_topic_assessment(
        db,
        user,
        attempt,
        auto_submitted=attempt.expires_at <= datetime.now(timezone.utc),
    )


def get_topic_assessment_result(
    db: Session,
    user: User,
    attempt_id: str,
) -> TopicAssessmentResultRead:
    return _serialize_result(db, user, _get_owned_attempt(db, user, attempt_id))


def list_topic_assessment_results(
    db: Session,
    user: User,
    topic_slug: str | None = None,
    limit: int = 20,
) -> list[TopicAssessmentResultRead]:
    query = (
        select(TopicAssessmentAttempt)
        .join(TopicAssessment, TopicAssessment.id == TopicAssessmentAttempt.topic_assessment_id)
        .where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
        )
        .order_by(
            TopicAssessmentAttempt.submitted_at.desc(),
            TopicAssessmentAttempt.id.desc(),
        )
        .limit(limit)
    )
    if topic_slug is not None:
        query = query.where(TopicAssessment.topic_slug == topic_slug)
    attempts = db.scalars(query).all()
    return [_serialize_result(db, user, attempt) for attempt in attempts]


def get_topic_assessment_history(
    db: Session,
    user: User,
    topic_slug: str,
) -> TopicAssessmentHistoryRead:
    topic = db.get(LearningTopic, topic_slug)
    if topic is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
    return TopicAssessmentHistoryRead(
        results=list_topic_assessment_results(db, user, topic_slug=topic_slug),
    )
