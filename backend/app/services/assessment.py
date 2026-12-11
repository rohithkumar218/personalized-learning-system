import random
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.data.initial_questions import INITIAL_ASSESSMENT, build_initial_questions
from app.models import (
    Assessment,
    AssessmentAnswer,
    AssessmentQuestion,
    AssessmentResult,
    AssessmentSession,
    TopicPerformance,
    User,
)
from app.schemas.assessment import (
    AssessmentQuestionRead,
    AssessmentResultRead,
    AssessmentStartResponse,
    AssessmentStatusResponse,
    AssessmentSessionRead,
    TopicPerformanceRead,
)


INITIAL_ASSESSMENT_SLUG = INITIAL_ASSESSMENT["slug"]


def seed_initial_assessment(db: Session) -> None:
    assessment = db.scalar(select(Assessment).where(Assessment.slug == INITIAL_ASSESSMENT_SLUG))
    if assessment is None:
        assessment = Assessment(
            slug=INITIAL_ASSESSMENT_SLUG,
            title=INITIAL_ASSESSMENT["title"],
            instructions=INITIAL_ASSESSMENT["instructions"],
        )
        db.add(assessment)
        db.flush()

    existing_keys = set(
        db.scalars(
            select(AssessmentQuestion.question_key).where(
                AssessmentQuestion.assessment_id == assessment.id,
            )
        ).all()
    )
    for question_data in build_initial_questions():
        if question_data["question_key"] in existing_keys:
            continue
        options = question_data["options"]
        answer_index = question_data["correct_option_index"]
        if not isinstance(options, list) or len(options) != 4:
            raise ValueError(f"Question {question_data['question_key']} must have exactly four options.")
        if not isinstance(answer_index, int) or answer_index not in range(4):
            raise ValueError(f"Question {question_data['question_key']} has an invalid answer key.")
        db.add(AssessmentQuestion(assessment_id=assessment.id, **question_data))
    db.commit()


def classify_proficiency(
    score_percent: Decimal | float | int,
    beginner_max_percent: Decimal | float = Decimal("40"),
    moderate_max_percent: Decimal | float = Decimal("70"),
) -> str:
    score = Decimal(str(score_percent))
    beginner_max = Decimal(str(beginner_max_percent))
    moderate_max = Decimal(str(moderate_max_percent))
    if score <= beginner_max:
        return "Beginner"
    if score <= moderate_max:
        return "Moderate"
    return "Advanced"


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def get_initial_assessment(db: Session) -> Assessment:
    assessment = db.scalar(
        select(Assessment).where(
            Assessment.slug == INITIAL_ASSESSMENT_SLUG,
            Assessment.is_active.is_(True),
        )
    )
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The initial diagnostic assessment is not configured.",
        )
    return assessment


def _get_questions(db: Session, assessment: Assessment) -> list[AssessmentQuestion]:
    questions = list(
        db.scalars(
            select(AssessmentQuestion)
            .where(
                AssessmentQuestion.assessment_id == assessment.id,
                AssessmentQuestion.is_active.is_(True),
            )
            .order_by(AssessmentQuestion.id)
        ).all()
    )
    if not questions:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The diagnostic question bank is empty.",
        )
    return questions


def _serialize_result(result: AssessmentResult) -> AssessmentResultRead:
    topics = [TopicPerformanceRead.model_validate(topic) for topic in result.topic_performance]
    return AssessmentResultRead(
        id=result.id,
        session_id=result.session_id,
        total_questions=result.total_questions,
        attempted_questions=result.attempted_questions,
        correct_answers=result.correct_answers,
        incorrect_answers=result.incorrect_answers,
        unanswered_questions=result.unanswered_questions,
        total_marks=result.total_marks,
        earned_marks=result.earned_marks,
        score_percent=result.score_percent,
        proficiency_level=result.proficiency_level,
        recommendation=result.recommendation,
        auto_submitted=result.auto_submitted,
        submitted_at=result.submitted_at,
        topic_performance=topics,
        strong_topics=[topic.topic_name for topic in topics if topic.performance == "strong"],
        weak_topics=[topic.topic_name for topic in topics if topic.performance == "needs_practice"],
    )


def _result_for_session(db: Session, session_id: str) -> AssessmentResult | None:
    return db.scalar(
        select(AssessmentResult)
        .options(selectinload(AssessmentResult.topic_performance))
        .where(AssessmentResult.session_id == session_id)
    )


def _get_owned_session(db: Session, user: User, session_id: str) -> AssessmentSession:
    assessment_session = db.scalar(
        select(AssessmentSession)
        .options(joinedload(AssessmentSession.assessment))
        .where(
            AssessmentSession.id == session_id,
            AssessmentSession.user_id == user.id,
        )
    )
    if assessment_session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment session not found.")
    return assessment_session


def _topic_level(score_percent: Decimal, assessment: Assessment) -> str:
    if score_percent <= assessment.weak_topic_max_percent:
        return "needs_practice"
    if score_percent >= assessment.strong_topic_min_percent:
        return "strong"
    return "developing"


def submit_session(
    db: Session,
    assessment_session: AssessmentSession,
    auto_submitted: bool = False,
) -> AssessmentResult:
    existing_result = _result_for_session(db, assessment_session.id)
    if existing_result is not None:
        return existing_result

    question_map = {
        question.id: question
        for question in db.scalars(
            select(AssessmentQuestion).where(
                AssessmentQuestion.id.in_(assessment_session.question_order),
            )
        ).all()
    }
    if len(question_map) != len(assessment_session.question_order):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The assessment question set changed before submission.",
        )
    answer_map = {
        answer.question_id: answer.selected_option_index
        for answer in db.scalars(
            select(AssessmentAnswer).where(AssessmentAnswer.session_id == assessment_session.id)
        ).all()
    }
    topic_questions: dict[str, list[AssessmentQuestion]] = defaultdict(list)
    for question_id in assessment_session.question_order:
        question_map[question_id]
        topic_questions[question_map[question_id].topic_slug].append(question_map[question_id])

    total_questions = len(assessment_session.question_order)
    total_marks = sum(question.marks for question in question_map.values())
    if total_marks <= 0:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assessment has no scorable questions.")
    attempted_questions = sum(
        question_id in answer_map and answer_map[question_id] is not None
        for question_id in assessment_session.question_order
    )
    correct_questions = [
        question_map[question_id]
        for question_id in assessment_session.question_order
        if answer_map.get(question_id) is not None
        and answer_map[question_id] == question_map[question_id].correct_option_index
    ]
    earned_marks = sum(question.marks for question in correct_questions)
    score_percent = Decimal(earned_marks * 100) / Decimal(total_marks)
    assessment = assessment_session.assessment
    proficiency_level = classify_proficiency(
        score_percent,
        assessment.beginner_max_percent,
        assessment.moderate_max_percent,
    )

    topic_performance: list[TopicPerformance] = []
    weak_names: list[str] = []
    for topic_slug, questions in topic_questions.items():
        topic_total_marks = sum(question.marks for question in questions)
        correct = [
            question
            for question in questions
            if answer_map.get(question.id) is not None
            and answer_map[question.id] == question.correct_option_index
        ]
        topic_earned_marks = sum(question.marks for question in correct)
        topic_percent = Decimal(topic_earned_marks * 100) / Decimal(topic_total_marks)
        performance = _topic_level(topic_percent, assessment)
        topic_name = questions[0].topic_name
        if performance == "needs_practice":
            weak_names.append(topic_name)
        topic_performance.append(
            TopicPerformance(
                user_id=assessment_session.user_id,
                topic_slug=topic_slug,
                topic_name=topic_name,
                total_questions=len(questions),
                attempted_questions=sum(
                    question.id in answer_map and answer_map[question.id] is not None
                    for question in questions
                ),
                correct_answers=len(correct),
                total_marks=topic_total_marks,
                earned_marks=topic_earned_marks,
                score_percent=topic_percent,
                performance=performance,
            )
        )

    if weak_names:
        recommendation = (
            "Begin with focused lessons and practice in "
            + ", ".join(sorted(weak_names))
            + ". Your learning path can build on these areas first."
        )
    elif proficiency_level == "Advanced":
        recommendation = "You have a strong foundation. Continue with challenging Python projects and advanced topics."
    elif proficiency_level == "Moderate":
        recommendation = "You have a growing foundation. Review any developing topics, then progress to intermediate practice."
    else:
        recommendation = "Start with the Python fundamentals lessons and build confidence one concept at a time."

    submitted_at = datetime.now(timezone.utc)
    assessment_session.status = "expired" if auto_submitted else "submitted"
    assessment_session.submitted_at = submitted_at
    result = AssessmentResult(
        session_id=assessment_session.id,
        assessment_id=assessment_session.assessment_id,
        user_id=assessment_session.user_id,
        total_questions=total_questions,
        attempted_questions=attempted_questions,
        correct_answers=len(correct_questions),
        incorrect_answers=attempted_questions - len(correct_questions),
        unanswered_questions=total_questions - attempted_questions,
        total_marks=total_marks,
        earned_marks=earned_marks,
        score_percent=score_percent,
        proficiency_level=proficiency_level,
        recommendation=recommendation,
        auto_submitted=auto_submitted,
        submitted_at=submitted_at,
        topic_performance=topic_performance,
    )
    db.add(result)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        persisted_result = _result_for_session(db, assessment_session.id)
        if persisted_result is None:
            raise
        return persisted_result
    db.refresh(result)
    return result


def _complete_if_expired(db: Session, assessment_session: AssessmentSession) -> AssessmentResult | None:
    if assessment_session.status != "in_progress":
        return _result_for_session(db, assessment_session.id)
    if _as_utc(assessment_session.expires_at) > datetime.now(timezone.utc):
        return None
    return submit_session(db, assessment_session, auto_submitted=True)


def get_initial_status(db: Session, user: User) -> AssessmentStatusResponse:
    assessment = get_initial_assessment(db)
    active_question_count = len(_get_questions(db, assessment))
    assessment_session = db.scalar(
        select(AssessmentSession)
        .options(joinedload(AssessmentSession.assessment))
        .where(
            AssessmentSession.user_id == user.id,
            AssessmentSession.assessment_id == assessment.id,
        )
    )
    if assessment_session is None:
        return AssessmentStatusResponse(
            status="not_started",
            title=assessment.title,
            instructions=assessment.instructions,
            question_count=active_question_count,
            duration_seconds=assessment.duration_seconds,
            beginner_max_percent=assessment.beginner_max_percent,
            moderate_max_percent=assessment.moderate_max_percent,
        )

    result = _complete_if_expired(db, assessment_session)
    if result is None and assessment_session.status == "in_progress":
        return AssessmentStatusResponse(
            status="in_progress",
            title=assessment.title,
            instructions=assessment.instructions,
            question_count=len(assessment_session.question_order),
            duration_seconds=assessment.duration_seconds,
            beginner_max_percent=assessment.beginner_max_percent,
            moderate_max_percent=assessment.moderate_max_percent,
            session_id=assessment_session.id,
        )
    if result is None:
        result = _result_for_session(db, assessment_session.id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Assessment was closed without a saved result.",
        )
    return AssessmentStatusResponse(
        status="completed",
        title=assessment.title,
        instructions=assessment.instructions,
        question_count=result.total_questions,
        duration_seconds=assessment.duration_seconds,
        beginner_max_percent=assessment.beginner_max_percent,
        moderate_max_percent=assessment.moderate_max_percent,
        session_id=assessment_session.id,
        result_id=result.id,
    )


def start_initial_assessment(db: Session, user: User) -> AssessmentStartResponse:
    current_status = get_initial_status(db, user)
    if current_status.status == "completed":
        return AssessmentStartResponse(
            status="completed",
            result_id=current_status.result_id,
            question_count=current_status.question_count,
            duration_seconds=current_status.duration_seconds,
        )
    if current_status.status == "in_progress":
        assessment_session = _get_owned_session(db, user, current_status.session_id or "")
        return AssessmentStartResponse(
            status="in_progress",
            session_id=assessment_session.id,
            started_at=assessment_session.started_at,
            expires_at=assessment_session.expires_at,
            question_count=len(assessment_session.question_order),
            duration_seconds=assessment_session.assessment.duration_seconds,
        )

    assessment = get_initial_assessment(db)
    questions = _get_questions(db, assessment)
    question_ids = [question.id for question in questions]
    random.SystemRandom().shuffle(question_ids)
    started_at = datetime.now(timezone.utc)
    assessment_session = AssessmentSession(
        id=str(uuid4()),
        user_id=user.id,
        assessment_id=assessment.id,
        started_at=started_at,
        expires_at=started_at + timedelta(seconds=assessment.duration_seconds),
        status="in_progress",
        question_order=question_ids,
    )
    db.add(assessment_session)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        assessment_session = db.scalar(
            select(AssessmentSession)
            .options(joinedload(AssessmentSession.assessment))
            .where(
                AssessmentSession.user_id == user.id,
                AssessmentSession.assessment_id == assessment.id,
            )
        )
        if assessment_session is None:
            raise
        result = _complete_if_expired(db, assessment_session)
        if result is not None:
            return AssessmentStartResponse(
                status="completed",
                result_id=result.id,
                question_count=result.total_questions,
                duration_seconds=assessment.duration_seconds,
            )
        return AssessmentStartResponse(
            status="in_progress",
            session_id=assessment_session.id,
            started_at=assessment_session.started_at,
            expires_at=assessment_session.expires_at,
            question_count=len(assessment_session.question_order),
            duration_seconds=assessment.duration_seconds,
        )
    return AssessmentStartResponse(
        status="in_progress",
        session_id=assessment_session.id,
        started_at=assessment_session.started_at,
        expires_at=assessment_session.expires_at,
        question_count=len(question_ids),
        duration_seconds=assessment.duration_seconds,
    )


def get_assessment_session(db: Session, user: User, session_id: str) -> AssessmentSessionRead:
    assessment_session = _get_owned_session(db, user, session_id)
    result = _complete_if_expired(db, assessment_session)
    if assessment_session.status != "in_progress":
        result = result or _result_for_session(db, assessment_session.id)
        if result is None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Assessment result is unavailable.")
        return AssessmentSessionRead(
            status="completed",
            session_id=assessment_session.id,
            started_at=assessment_session.started_at,
            expires_at=assessment_session.expires_at,
            question_count=len(assessment_session.question_order),
            duration_seconds=assessment_session.assessment.duration_seconds,
            result_id=result.id,
        )

    question_map = {
        question.id: question
        for question in db.scalars(
            select(AssessmentQuestion).where(
                AssessmentQuestion.id.in_(assessment_session.question_order),
            )
        ).all()
    }
    answers = db.scalars(
        select(AssessmentAnswer).where(AssessmentAnswer.session_id == assessment_session.id)
    ).all()
    return AssessmentSessionRead(
        status="in_progress",
        session_id=assessment_session.id,
        started_at=assessment_session.started_at,
        expires_at=assessment_session.expires_at,
        question_count=len(assessment_session.question_order),
        duration_seconds=assessment_session.assessment.duration_seconds,
        questions=[
            AssessmentQuestionRead.model_validate(question_map[question_id])
            for question_id in assessment_session.question_order
        ],
        saved_answers={answer.question_id: answer.selected_option_index for answer in answers},
    )


def save_answer(
    db: Session,
    user: User,
    session_id: str,
    question_id: int,
    selected_option_index: int | None,
) -> None:
    assessment_session = _get_owned_session(db, user, session_id)
    expired_result = _complete_if_expired(db, assessment_session)
    if expired_result is not None or assessment_session.status != "in_progress":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This assessment is already closed.")
    if question_id not in assessment_session.question_order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found in this assessment.")

    question = db.get(AssessmentQuestion, question_id)
    if question is None or (
        selected_option_index is not None and selected_option_index >= len(question.options)
    ):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid answer option.")
    answer = db.scalar(
        select(AssessmentAnswer).where(
            AssessmentAnswer.session_id == session_id,
            AssessmentAnswer.question_id == question_id,
        )
    )
    if answer is None:
        if selected_option_index is not None:
            db.add(
                AssessmentAnswer(
                    session_id=session_id,
                    question_id=question_id,
                    selected_option_index=selected_option_index,
                )
            )
    elif selected_option_index is None:
        db.delete(answer)
    else:
        answer.selected_option_index = selected_option_index
    db.commit()


def submit_assessment(
    db: Session,
    user: User,
    session_id: str,
) -> AssessmentResultRead:
    assessment_session = _get_owned_session(db, user, session_id)
    result = _result_for_session(db, assessment_session.id)
    if result is None:
        is_expired = _as_utc(assessment_session.expires_at) <= datetime.now(timezone.utc)
        result = submit_session(db, assessment_session, auto_submitted=is_expired)
    return _serialize_result(result)


def get_result_for_user(db: Session, user: User, result_id: int) -> AssessmentResultRead:
    result = db.scalar(
        select(AssessmentResult)
        .options(selectinload(AssessmentResult.topic_performance))
        .where(AssessmentResult.id == result_id, AssessmentResult.user_id == user.id)
    )
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment result not found.")
    return _serialize_result(result)


def get_latest_result(db: Session, user: User) -> AssessmentResultRead:
    result = db.scalar(
        select(AssessmentResult)
        .options(selectinload(AssessmentResult.topic_performance))
        .where(AssessmentResult.user_id == user.id)
        .order_by(AssessmentResult.submitted_at.desc())
        .limit(1)
    )
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No completed assessment was found.")
    return _serialize_result(result)


def get_assessment_history(db: Session, user: User) -> list[AssessmentResultRead]:
    results = db.scalars(
        select(AssessmentResult)
        .options(joinedload(AssessmentResult.topic_performance))
        .where(AssessmentResult.user_id == user.id)
        .order_by(AssessmentResult.submitted_at.desc())
    ).unique().all()
    return [_serialize_result(result) for result in results]


def get_topic_performance(db: Session, user: User) -> list[TopicPerformanceRead]:
    performance = db.scalars(
        select(TopicPerformance)
        .where(TopicPerformance.user_id == user.id)
        .order_by(TopicPerformance.topic_name)
    ).all()
    return [TopicPerformanceRead.model_validate(topic) for topic in performance]
