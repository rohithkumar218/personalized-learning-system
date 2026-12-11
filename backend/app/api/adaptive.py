from fastapi import APIRouter, Depends
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_admin, require_csrf, require_student
from app.models import AdaptivePolicy, User
from app.schemas.adaptive import (
    AdaptiveLearningHistoryRead,
    AdaptivePolicyRead,
    AdaptivePolicyUpdate,
    LearnerProficiencyRead,
    LearningPathRead,
    LessonProgressUpdate,
    TopicRecommendationRead,
)
from app.services.adaptive import (
    generate_learning_path,
    get_adaptive_history,
    get_current_learning_path,
    get_learner_proficiency,
    get_topic_recommendations,
    refresh_learning_path,
    update_lesson_progress,
)


router = APIRouter(prefix="/adaptive", tags=["Adaptive Learning"])


@router.get("/paths/current", response_model=LearningPathRead)
def current_path(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> LearningPathRead:
    return get_current_learning_path(db, user)


@router.post("/paths/generate", response_model=LearningPathRead)
def generate_path(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> LearningPathRead:
    return generate_learning_path(db, user)


@router.post("/paths/refresh", response_model=LearningPathRead)
def refresh_path(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> LearningPathRead:
    return refresh_learning_path(db, user)


@router.get("/topics/recommendations", response_model=list[TopicRecommendationRead])
def topic_recommendations(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[TopicRecommendationRead]:
    return get_topic_recommendations(db, user)


@router.get("/proficiency", response_model=LearnerProficiencyRead)
def learner_proficiency(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> LearnerProficiencyRead:
    return get_learner_proficiency(db, user)


@router.patch("/lessons/{lesson_slug}/progress", response_model=LearningPathRead)
def update_progress(
    lesson_slug: str,
    payload: LessonProgressUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> LearningPathRead:
    return update_lesson_progress(db, user, lesson_slug, payload.status)


@router.get("/history", response_model=AdaptiveLearningHistoryRead)
def learning_history(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> AdaptiveLearningHistoryRead:
    paths, events = get_adaptive_history(db, user)
    return AdaptiveLearningHistoryRead(paths=paths, events=events)


@router.patch(
    "/policy",
    response_model=AdaptivePolicyRead,
    dependencies=[Depends(require_admin), Depends(require_csrf)],
)
def update_adaptive_policy(
    payload: AdaptivePolicyUpdate,
    db: Session = Depends(get_db),
) -> AdaptivePolicyRead:
    policy = db.get(AdaptivePolicy, 1)
    if policy is None:
        policy = AdaptivePolicy(id=1)
        db.add(policy)
    policy.needs_improvement_max = payload.needs_improvement_max
    policy.developing_max = payload.developing_max
    policy.proficient_max = payload.proficient_max
    policy.repeated_poor_attempts = payload.repeated_poor_attempts
    policy.history_window = payload.history_window
    policy.revision += 1
    try:
        db.commit()
        db.refresh(policy)
    except SQLAlchemyError:
        db.rollback()
        raise
    return AdaptivePolicyRead.model_validate(policy)
