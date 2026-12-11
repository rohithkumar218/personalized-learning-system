from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_student
from app.models.user import User
from app.schemas.analytics import (
    ActivityTimelineRead,
    AnalyticsSummaryRead,
    AssessmentHistoryRead,
    PersonalInsightsRead,
    TopicAnalyticsRead,
    WeeklyActivityRead,
    XPHistoryRead,
)
from app.services.analytics import (
    get_activity_timeline,
    get_analytics_summary,
    get_assessment_history,
    get_personal_insights,
    get_topic_analytics,
    get_weekly_activity,
    get_xp_history,
)


router = APIRouter(prefix="/analytics", tags=["Student Analytics"])


@router.get("/summary", response_model=AnalyticsSummaryRead)
def analytics_summary(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> AnalyticsSummaryRead:
    return get_analytics_summary(db, user)


@router.get("/topics", response_model=list[TopicAnalyticsRead])
def topic_analytics(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[TopicAnalyticsRead]:
    return get_topic_analytics(db, user)


@router.get("/assessments", response_model=list[AssessmentHistoryRead])
def assessment_history(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[AssessmentHistoryRead]:
    return get_assessment_history(db, user, limit)


@router.get("/weekly", response_model=list[WeeklyActivityRead])
def weekly_activity(
    days: int = Query(default=56, ge=7, le=365),
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[WeeklyActivityRead]:
    return get_weekly_activity(db, user, days)


@router.get("/xp", response_model=list[XPHistoryRead])
def xp_history(
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[XPHistoryRead]:
    return get_xp_history(db, user, limit)


@router.get("/timeline", response_model=list[ActivityTimelineRead])
def activity_timeline(
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[ActivityTimelineRead]:
    return get_activity_timeline(db, user, limit)


@router.get("/insights", response_model=PersonalInsightsRead)
def personal_insights(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> PersonalInsightsRead:
    return get_personal_insights(db, user)
