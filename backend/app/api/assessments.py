from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_csrf, require_student
from app.models import User
from app.schemas.assessment import (
    AssessmentAnswerRead,
    AssessmentAnswerUpdate,
    AssessmentHistoryResponse,
    AssessmentResultRead,
    AssessmentSessionRead,
    AssessmentStartResponse,
    AssessmentStatusResponse,
    TopicPerformanceRead,
)
from app.services.assessment import (
    get_assessment_history,
    get_assessment_session,
    get_initial_status,
    get_latest_result,
    get_result_for_user,
    get_topic_performance,
    save_answer,
    start_initial_assessment,
    submit_assessment,
)


router = APIRouter(prefix="/assessments", tags=["Initial Assessment"])


@router.get("/initial/status", response_model=AssessmentStatusResponse)
def initial_assessment_status(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> AssessmentStatusResponse:
    return get_initial_status(db, user)


@router.post(
    "/initial/start",
    response_model=AssessmentStartResponse,
    status_code=status.HTTP_200_OK,
)
def start_initial(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> AssessmentStartResponse:
    return start_initial_assessment(db, user)


@router.get("/sessions/{session_id}", response_model=AssessmentSessionRead)
def read_session(
    session_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> AssessmentSessionRead:
    return get_assessment_session(db, user, session_id)


@router.put(
    "/sessions/{session_id}/answers/{question_id}",
    response_model=AssessmentAnswerRead,
)
def update_answer(
    session_id: str,
    question_id: int,
    payload: AssessmentAnswerUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> AssessmentAnswerRead:
    save_answer(db, user, session_id, question_id, payload.selected_option_index)
    return AssessmentAnswerRead(
        question_id=question_id,
        selected_option_index=payload.selected_option_index,
        saved=True,
    )


@router.post("/sessions/{session_id}/submit", response_model=AssessmentResultRead)
def submit_session(
    session_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> AssessmentResultRead:
    return submit_assessment(db, user, session_id)


@router.get("/results/latest", response_model=AssessmentResultRead)
def latest_result(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> AssessmentResultRead:
    return get_latest_result(db, user)


@router.get("/results/{result_id}", response_model=AssessmentResultRead)
def read_result(
    result_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> AssessmentResultRead:
    return get_result_for_user(db, user, result_id)


@router.get("/history", response_model=AssessmentHistoryResponse)
def assessment_history(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> AssessmentHistoryResponse:
    return AssessmentHistoryResponse(results=get_assessment_history(db, user))


@router.get("/topics/performance", response_model=list[TopicPerformanceRead])
def topic_performance(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[TopicPerformanceRead]:
    return get_topic_performance(db, user)
