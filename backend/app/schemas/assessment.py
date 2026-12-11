from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


AssessmentStatus = Literal["not_started", "in_progress", "completed"]


class AssessmentStatusResponse(BaseModel):
    status: AssessmentStatus
    title: str
    instructions: str
    question_count: int
    duration_seconds: int
    beginner_max_percent: Decimal
    moderate_max_percent: Decimal
    session_id: str | None = None
    result_id: int | None = None


class AssessmentStartResponse(BaseModel):
    status: Literal["in_progress", "completed"]
    session_id: str | None = None
    result_id: int | None = None
    started_at: datetime | None = None
    expires_at: datetime | None = None
    question_count: int
    duration_seconds: int


class AssessmentQuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question_text: str
    options: list[str]
    topic_slug: str
    topic_name: str
    difficulty: Literal["easy", "medium", "difficult"]
    marks: int


class AssessmentSessionRead(BaseModel):
    status: Literal["in_progress", "completed"]
    session_id: str
    started_at: datetime
    expires_at: datetime
    question_count: int
    duration_seconds: int
    questions: list[AssessmentQuestionRead] = Field(default_factory=list)
    saved_answers: dict[int, int | None] = Field(default_factory=dict)
    result_id: int | None = None


class AssessmentAnswerUpdate(BaseModel):
    selected_option_index: int | None = Field(default=None, ge=0, le=3)


class AssessmentAnswerRead(BaseModel):
    question_id: int
    selected_option_index: int | None
    saved: bool


class TopicPerformanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    topic_slug: str
    topic_name: str
    total_questions: int
    attempted_questions: int
    correct_answers: int
    total_marks: int
    earned_marks: int
    score_percent: Decimal
    performance: Literal["strong", "developing", "needs_practice"]


class AssessmentResultRead(BaseModel):
    id: int
    session_id: str
    total_questions: int
    attempted_questions: int
    correct_answers: int
    incorrect_answers: int
    unanswered_questions: int
    total_marks: int
    earned_marks: int
    score_percent: Decimal
    proficiency_level: Literal["Beginner", "Moderate", "Advanced"]
    recommendation: str
    auto_submitted: bool
    submitted_at: datetime
    topic_performance: list[TopicPerformanceRead]
    strong_topics: list[str]
    weak_topics: list[str]


class AssessmentHistoryResponse(BaseModel):
    results: list[AssessmentResultRead]
