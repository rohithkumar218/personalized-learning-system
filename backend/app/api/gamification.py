from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_student
from app.models.user import User
from app.schemas.gamification import GamificationSummaryRead, LeaderboardRead
from app.services.gamification import get_gamification_summary, get_leaderboard


router = APIRouter(prefix="/gamification", tags=["Gamification"])


@router.get("/summary", response_model=GamificationSummaryRead)
def gamification_summary(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> GamificationSummaryRead:
    return get_gamification_summary(db, user)


@router.get("/leaderboard", response_model=LeaderboardRead)
def leaderboard(
    period: str = Query(default="all_time"),
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> LeaderboardRead:
    try:
        return get_leaderboard(db, user, period)
    except ValueError as exc:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from None
