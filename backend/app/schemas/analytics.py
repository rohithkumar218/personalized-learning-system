from datetime import date, datetime

from pydantic import BaseModel


class AnalyticsSummaryRead(BaseModel):
    overall_progress_percent: float
    lessons_completed: int
    lessons_total: int
    topic_assessments_completed: int
    average_assessment_score: float | None
    total_xp: int
    current_streak: int
    longest_streak: int
    time_spent_minutes: int | None
    topics_completed: int
    topics_in_progress: int
    topics_total: int


class TopicAnalyticsRead(BaseModel):
    topic_slug: str
    topic_name: str
    current_proficiency: str
    recommended_difficulty: str
    latest_assessment_score: float | None
    status: str
    trend: str
    explanation: str
    completed_lessons: int
    total_lessons: int
    in_progress_lessons: int
    assessment_attempts: list[float]


class AssessmentHistoryRead(BaseModel):
    id: str
    kind: str
    title: str
    topic_name: str | None
    score_percent: float
    submitted_at: datetime


class WeeklyActivityRead(BaseModel):
    date: date
    lessons_completed: int
    assessments_completed: int
    xp_earned: int
    activity_count: int


class XPHistoryRead(BaseModel):
    date: date
    xp_earned: int
    description: str


class InsightRecommendationRead(BaseModel):
    code: str
    title: str
    description: str
    lesson_slug: str | None = None
    topic_slug: str | None = None


class PersonalInsightsRead(BaseModel):
    strong_topics: list[str]
    weak_topics: list[str]
    improving_topics: list[str]
    declining_topics: list[str]
    incomplete_lessons: list[str]
    recommendations: list[InsightRecommendationRead]


class ActivityTimelineRead(BaseModel):
    event_id: str
    event_type: str
    title: str
    description: str
    occurred_at: datetime
