from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


TopicClassification = Literal["needs_improvement", "developing", "proficient", "strong"]
LearningDifficulty = Literal["beginner", "intermediate", "advanced"]
PathItemStatus = Literal["locked", "recommended", "upcoming", "in_progress", "completed"]


class TopicProficiencyRead(BaseModel):
    topic_slug: str
    topic_name: str
    score_percent: Decimal | None
    classification: TopicClassification
    recommended_difficulty: LearningDifficulty
    repeated_poor_attempts: int
    needs_revision: bool
    ready_for_advancement: bool
    explanation: str


class LearnerProficiencyRead(BaseModel):
    overall_proficiency_level: Literal["Beginner", "Moderate", "Advanced"]
    latest_result_id: int
    topics: list[TopicProficiencyRead]


class TopicRecommendationRead(BaseModel):
    topic_slug: str
    topic_name: str
    score_percent: Decimal | None
    classification: TopicClassification
    recommended_difficulty: LearningDifficulty
    priority: int
    repeated_poor_attempts: int
    recommended_lesson_count: int
    is_recommended: bool
    needs_revision: bool
    ready_for_advancement: bool
    reason: str


class LearningPathItemRead(BaseModel):
    id: int
    position: int
    lesson_slug: str
    title: str
    topic_slug: str
    topic_name: str
    summary: str
    content: str
    difficulty: LearningDifficulty
    estimated_minutes: int
    learning_objectives: list[str]
    practice_exercises: list[str]
    assessment_recommendation: str
    prerequisite_slugs: list[str]
    status: PathItemStatus
    is_locked: bool
    lock_reason: str | None
    recommendation_reason: str


class LearningPathRead(BaseModel):
    id: int
    version: int
    source_result_id: int
    generated_at: datetime
    overall_proficiency_level: Literal["Beginner", "Moderate", "Advanced"]
    completed_lessons: int
    total_lessons: int
    overall_progress_percent: Decimal
    strong_topics: list[str]
    weak_topics: list[str]
    topic_recommendations: list[TopicRecommendationRead]
    items: list[LearningPathItemRead]


class LessonProgressUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["in_progress", "completed"]


class AdaptivePolicyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    needs_improvement_max: Decimal = Field(ge=0, le=100)
    developing_max: Decimal = Field(ge=0, le=100)
    proficient_max: Decimal = Field(ge=0, le=100)
    repeated_poor_attempts: int = Field(ge=2, le=10)
    history_window: int = Field(ge=2, le=20)

    @model_validator(mode="after")
    def validate_policy_order(self) -> "AdaptivePolicyUpdate":
        if not (
            self.needs_improvement_max
            < self.developing_max
            < self.proficient_max
        ):
            raise ValueError("Performance thresholds must be strictly increasing.")
        if self.history_window < self.repeated_poor_attempts:
            raise ValueError("History window must include the repeated-poor threshold.")
        return self


class AdaptivePolicyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    needs_improvement_max: Decimal
    developing_max: Decimal
    proficient_max: Decimal
    repeated_poor_attempts: int
    history_window: int
    revision: int


class LearningPathSummaryRead(BaseModel):
    id: int
    version: int
    source_result_id: int
    overall_proficiency_level: Literal["Beginner", "Moderate", "Advanced"]
    is_current: bool
    generated_at: datetime
    item_count: int


class AdaptiveLearningEventRead(BaseModel):
    id: int
    path_id: int | None
    event_type: str
    details: dict[str, object]
    created_at: datetime


class AdaptiveLearningHistoryRead(BaseModel):
    paths: list[LearningPathSummaryRead]
    events: list[AdaptiveLearningEventRead]
