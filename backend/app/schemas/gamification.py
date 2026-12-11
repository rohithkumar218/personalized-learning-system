from datetime import date, datetime

from pydantic import BaseModel


class XPActivityRead(BaseModel):
    id: int
    xp_delta: int
    source_type: str
    source_key: str
    description: str
    created_at: datetime


class AchievementRead(BaseModel):
    slug: str
    name: str
    description: str
    icon_name: str
    unlocked: bool
    unlocked_at: datetime | None


class ChallengeRead(BaseModel):
    slug: str
    title: str
    description: str
    period: str
    metric: str
    target_count: int
    progress_count: int
    xp_reward: int
    status: str
    period_start: date
    period_end: date
    completed_at: datetime | None


class GamificationProfileRead(BaseModel):
    total_xp: int
    current_streak: int
    longest_streak: int
    last_activity_date: date | None
    level: int


class LeaderboardEntryRead(BaseModel):
    rank: int
    user_id: int
    display_name: str
    total_xp: int
    is_current_user: bool


class LeaderboardRead(BaseModel):
    period: str
    entries: list[LeaderboardEntryRead]
    own_rank: int | None
    own_xp: int


class GamificationSummaryRead(BaseModel):
    profile: GamificationProfileRead
    achievements: list[AchievementRead]
    challenges: list[ChallengeRead]
    recent_xp: list[XPActivityRead]
