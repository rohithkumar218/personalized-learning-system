from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ModerationStatus = Literal["visible", "pending", "hidden"]


class LessonFeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: int = Field(ge=1, le=5)
    clarity_rating: int = Field(ge=1, le=5)
    difficulty_rating: int = Field(ge=1, le=5)
    helpful: bool
    comments: str | None = Field(default=None, max_length=2000)


class LessonFeedbackRead(LessonFeedbackCreate):
    id: int
    lesson_id: int
    lesson_slug: str
    lesson_title: str
    moderation_status: ModerationStatus
    created_at: datetime
    updated_at: datetime


class CourseFeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    overall_rating: int = Field(ge=1, le=5)
    content_quality: int = Field(ge=1, le=5)
    learning_experience: int = Field(ge=1, le=5)
    difficulty_level: int = Field(ge=1, le=5)
    suggestions: str | None = Field(default=None, max_length=2000)
    comments: str | None = Field(default=None, max_length=2000)


class CourseFeedbackRead(CourseFeedbackCreate):
    id: int
    course_id: int
    course_slug: str
    course_title: str
    moderation_status: ModerationStatus
    created_at: datetime
    updated_at: datetime


class AssessmentFeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    difficulty_rating: int = Field(ge=1, le=5)
    question_clarity: int = Field(ge=1, le=5)
    time_limit_suitability: int = Field(ge=1, le=5)
    experience_rating: int = Field(ge=1, le=5)
    comments: str | None = Field(default=None, max_length=2000)


class AssessmentFeedbackRead(AssessmentFeedbackCreate):
    id: int
    attempt_id: str
    topic_slug: str
    topic_name: str
    moderation_status: ModerationStatus
    created_at: datetime
    updated_at: datetime


class PlatformFeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    overall_satisfaction: int = Field(ge=1, le=5)
    interface_usability: int = Field(ge=1, le=5)
    chat_experience: int = Field(ge=1, le=5)
    personalized_learning: int = Field(ge=1, le=5)
    gamification_experience: int = Field(ge=1, le=5)
    suggestions: str | None = Field(default=None, max_length=3000)


class PlatformFeedbackRead(PlatformFeedbackCreate):
    id: int
    moderation_status: ModerationStatus
    created_at: datetime
    updated_at: datetime


class FeedbackHistoryRead(BaseModel):
    category: Literal["lesson", "course", "assessment", "platform"]
    id: int
    resource: str
    summary: str
    moderation_status: ModerationStatus
    created_at: datetime
    updated_at: datetime


class FeedbackAggregatesRead(BaseModel):
    total_submissions: int
    lesson_feedback_count: int
    course_feedback_count: int
    assessment_feedback_count: int
    platform_feedback_count: int
    average_lesson_rating: float | None
    average_course_rating: float | None
    average_assessment_rating: float | None
