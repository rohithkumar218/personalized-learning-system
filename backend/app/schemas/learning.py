from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.adaptive import LearningDifficulty, TopicClassification


LessonSectionType = Literal["text", "code"]
ExerciseType = Literal["multiple_choice"]
TopicAssessmentStatus = Literal["in_progress", "submitted", "expired"]


class LessonCatalogItemRead(BaseModel):
    slug: str
    title: str
    summary: str
    difficulty: LearningDifficulty
    estimated_minutes: int


class TopicCatalogRead(BaseModel):
    slug: str
    name: str
    description: str
    lessons: list[LessonCatalogItemRead]


class CourseCatalogRead(BaseModel):
    slug: str
    title: str
    summary: str
    detailed_description: str = ""
    category: str = "Professional Skills"
    level_range: str
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
    estimated_minutes: int
    prerequisites: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    completion_criteria: list[str] = Field(default_factory=list)
    topics: list[TopicCatalogRead]


class CourseLessonRead(LessonCatalogItemRead):
    status: Literal["locked", "recommended", "upcoming", "in_progress", "completed"]
    is_locked: bool
    lock_reason: str | None
    is_bookmarked: bool
    reading_progress_percent: int


class CourseTopicRead(BaseModel):
    slug: str
    name: str
    description: str
    score_percent: Decimal | None
    classification: TopicClassification | None
    recommended_difficulty: LearningDifficulty | None
    recommendation_reason: str | None
    lessons: list[CourseLessonRead]


class LearningCourseRead(BaseModel):
    slug: str
    title: str
    summary: str
    detailed_description: str = ""
    category: str = "Professional Skills"
    level_range: str
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
    estimated_minutes: int
    prerequisites: list[str] = Field(default_factory=list)
    learning_objectives: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    completion_criteria: list[str] = Field(default_factory=list)
    completed_lessons: int
    total_lessons: int
    progress_percent: Decimal
    topics: list[CourseTopicRead]


class LessonSectionRead(BaseModel):
    slug: str
    title: str
    section_type: LessonSectionType
    body: str
    code: str | None
    sort_order: int


class ExerciseAttemptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    selected_option_index: int
    is_correct: bool
    feedback: str
    attempted_at: datetime


class LessonExerciseRead(BaseModel):
    slug: str
    prompt: str
    options: list[str]
    exercise_type: ExerciseType
    latest_attempt: ExerciseAttemptRead | None


class LessonRead(BaseModel):
    slug: str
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
    prerequisites: list[str]
    sections: list[LessonSectionRead]
    exercise: LessonExerciseRead
    is_bookmarked: bool
    learning_status: Literal["not_started", "in_progress", "completed"]
    reading_progress_percent: int
    last_section_slug: str | None


class LessonReadingProgressUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    last_section_slug: str | None = Field(default=None, max_length=100)
    progress_percent: int = Field(ge=0, le=100)


class LessonReadingProgressRead(BaseModel):
    lesson_slug: str
    last_section_slug: str | None
    progress_percent: int
    updated_at: datetime | None


class ExerciseAttemptCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_option_index: int = Field(ge=0, le=3)


class LessonBookmarkRead(BaseModel):
    lesson_slug: str
    lesson_title: str
    topic_name: str
    created_at: datetime


class LessonProgressSummaryRead(BaseModel):
    completed_lessons: int
    total_lessons: int
    progress_percent: Decimal
    bookmarked_lessons: int
    completed_topic_assessments: int


class TopicAssessmentRecommendationRead(BaseModel):
    topic_slug: str
    topic_name: str
    difficulty: LearningDifficulty
    latest_score_percent: Decimal | None
    attempt_count: int
    reason: str


class TopicAssessmentQuestionRead(BaseModel):
    id: int
    question_text: str
    options: list[str]
    topic_slug: str
    topic_name: str
    difficulty: Literal["easy", "medium", "difficult"]
    marks: int


class TopicAssessmentStartRead(BaseModel):
    status: Literal["in_progress"]
    attempt_id: str
    attempt_number: int
    topic_slug: str
    topic_name: str
    title: str
    difficulty: LearningDifficulty
    started_at: datetime
    expires_at: datetime
    duration_seconds: int
    questions: list[TopicAssessmentQuestionRead]
    saved_answers: dict[int, int | None]


class TopicAssessmentAnswerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_option_index: int | None = Field(default=None, ge=0, le=3)


class TopicAssessmentQuestionReviewRead(TopicAssessmentQuestionRead):
    selected_option_index: int | None
    correct_option_index: int
    is_correct: bool
    explanation: str


class TopicAssessmentResultRead(BaseModel):
    attempt_id: str
    attempt_number: int
    topic_slug: str
    topic_name: str
    difficulty: LearningDifficulty
    status: Literal["submitted", "expired"]
    total_questions: int
    attempted_questions: int
    correct_answers: int
    score_percent: Decimal
    passed: bool
    auto_submitted: bool
    submitted_at: datetime
    updated_proficiency: TopicClassification
    adaptive_path_version: int | None
    questions: list[TopicAssessmentQuestionReviewRead]


class TopicAssessmentAttemptRead(BaseModel):
    status: TopicAssessmentStatus
    attempt_id: str
    attempt_number: int
    topic_slug: str
    topic_name: str
    title: str
    difficulty: LearningDifficulty
    started_at: datetime
    expires_at: datetime
    duration_seconds: int
    questions: list[TopicAssessmentQuestionRead] = Field(default_factory=list)
    saved_answers: dict[int, int | None] = Field(default_factory=dict)
    result: TopicAssessmentResultRead | None = None


class TopicAssessmentHistoryRead(BaseModel):
    results: list[TopicAssessmentResultRead]


class LearningProgressRead(BaseModel):
    summary: LessonProgressSummaryRead
    bookmarks: list[LessonBookmarkRead]
    recent_topic_assessments: list[TopicAssessmentResultRead]
