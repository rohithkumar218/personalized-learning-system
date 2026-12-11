from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from app.schemas.career import ApplicationStatus


class AdminOverviewRead(BaseModel):
    total_students: int
    active_students_30d: int
    total_courses: int
    total_lessons: int
    total_assessment_attempts: int
    average_assessment_score: float | None
    total_xp_awarded: int
    achievements_unlocked: int
    feedback_submissions: int
    average_feedback_rating: float | None
    active_internships: int
    total_applications: int
    topic_performance_chart: list[dict[str, object]] = Field(default_factory=list)
    assessment_attempts_chart: list[dict[str, object]] = Field(default_factory=list)
    application_status_chart: list[dict[str, object]] = Field(default_factory=list)
    feedback_moderation_chart: list[dict[str, object]] = Field(default_factory=list)
class AdminStudentRead(BaseModel):
    id: int
    full_name: str
    email: str
    is_active: bool
    role: str
    created_at: datetime
    overall_level: str | None
    total_xp: int
    current_streak: int
    completed_lessons: int


class AdminStudentListRead(BaseModel):
    items: list[AdminStudentRead]
    total: int
    page: int
    page_size: int


class AdminStudentDetailRead(BaseModel):
    student: AdminStudentRead
    educational_qualification: str | None = None
    learning_interests: list[str] = Field(default_factory=list)
    learning_goals: str | None = None
    longest_streak: int = 0
    in_progress_lessons: int = 0
    pending_lessons: int = 0
    total_lessons: int = 0
    course_progress_percent: float = 0.0
    completed_lesson_titles: list[str] = Field(default_factory=list)
    pending_lesson_titles: list[str] = Field(default_factory=list)
    achievements_count: int = 0
    topic_proficiencies: list[dict[str, object]] = Field(default_factory=list)


class AdminStudentAssessmentHistoryRead(BaseModel):
    diagnostic_results: list[dict[str, object]] = Field(default_factory=list)
    topic_attempts: list[dict[str, object]] = Field(default_factory=list)
    topic_performance: list[dict[str, object]] = Field(default_factory=list)
class AdminCourseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    title: str = Field(min_length=2, max_length=200)
    summary: str = Field(min_length=10, max_length=1000)
    level_range: str = Field(min_length=2, max_length=80)
    estimated_minutes: int = Field(ge=1, le=10000)
    is_active: bool = True
    topic_slugs: list[str] = Field(default_factory=list, max_length=30)


class AdminCourseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=2, max_length=200)
    summary: str | None = Field(default=None, min_length=10, max_length=1000)
    level_range: str | None = Field(default=None, min_length=2, max_length=80)
    estimated_minutes: int | None = Field(default=None, ge=1, le=10000)
    is_active: bool | None = None
    topic_slugs: list[str] | None = Field(default=None, max_length=30)


class AdminCourseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    summary: str
    level_range: str
    estimated_minutes: int
    is_active: bool
    topic_slugs: list[str] = Field(default_factory=list)
class AdminLessonCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    topic_slug: str = Field(min_length=2, max_length=100)
    title: str = Field(min_length=2, max_length=200)
    summary: str = Field(min_length=5, max_length=500)
    content: str = Field(min_length=10)
    difficulty: Literal["beginner", "intermediate", "advanced"] = "beginner"
    sequence: int = Field(ge=1, le=500)
    learning_objectives: list[str] = Field(default_factory=list, max_length=20)
    practice_exercises: list[str] = Field(default_factory=list, max_length=20)
    assessment_recommendation: str = Field(default="Complete the topic check after practicing.", min_length=3, max_length=500)
    estimated_minutes: int = Field(default=15, ge=1, le=1000)
    is_active: bool = True
    prerequisite_ids: list[int] = Field(default_factory=list, max_length=20)


class AdminLessonUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=2, max_length=200)
    summary: str | None = Field(default=None, min_length=5, max_length=500)
    content: str | None = Field(default=None, min_length=10)
    is_active: bool | None = None
    difficulty: Literal["beginner", "intermediate", "advanced"] | None = None
    sequence: int | None = Field(default=None, ge=1, le=500)
    learning_objectives: list[str] | None = Field(default=None, max_length=20)
    practice_exercises: list[str] | None = Field(default=None, max_length=20)
    assessment_recommendation: str | None = Field(default=None, min_length=3, max_length=500)
    estimated_minutes: int | None = Field(default=None, ge=1, le=1000)
    prerequisite_ids: list[int] | None = Field(default=None, max_length=20)
class AdminQuestionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    assessment_id: int | None = None
    question_key: str | None = Field(default=None, min_length=2, max_length=100)
    topic_slug: str = Field(min_length=2, max_length=100)
    topic_name: str = Field(min_length=2, max_length=120)
    question_text: str = Field(min_length=5, max_length=2000)
    options: list[str] = Field(min_length=2, max_length=4)
    correct_option_index: int = Field(ge=0, le=3)
    difficulty: Literal["easy", "medium", "difficult"] = "medium"
    marks: int = Field(default=1, ge=1, le=50)
    explanation: str = Field(min_length=3, max_length=1000)
    is_active: bool = True


class AdminQuestionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_text: str | None = Field(default=None, min_length=5, max_length=2000)
    options: list[str] | None = Field(default=None, min_length=2, max_length=4)
    correct_option_index: int | None = Field(default=None, ge=0, le=3)
    difficulty: Literal["easy", "medium", "difficult"] | None = None
    marks: int | None = Field(default=None, ge=1, le=50)
    explanation: str | None = Field(default=None, min_length=3, max_length=1000)
    topic_slug: str | None = Field(default=None, min_length=2, max_length=100)
    topic_name: str | None = Field(default=None, min_length=2, max_length=120)
    is_active: bool | None = None


class AdminQuestionRead(BaseModel):
    id: int
    assessment_id: int
    question_key: str
    topic_slug: str
    topic_name: str
    question_text: str
    options: list[str]
    correct_option_index: int
    difficulty: str
    marks: int
    explanation: str
    is_active: bool
class FeedbackModerationRead(BaseModel):
    id: int
    category: Literal["lesson", "course", "assessment", "platform"]
    rating: int | None
    comments: str | None
    moderation_status: Literal["visible", "pending", "hidden"]
    created_at: datetime
    updated_at: datetime


class FeedbackModerationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    moderation_status: Literal["visible", "pending", "hidden"]


class AdminInternshipUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=2, max_length=200)
    company_name: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=5000)
    required_skills: list[str] | None = Field(default=None, min_length=1, max_length=30)
    preferred_skills: list[str] | None = Field(default=None, max_length=30)
    eligibility_criteria: str | None = Field(default=None, min_length=5, max_length=2000)
    location: str | None = Field(default=None, min_length=2, max_length=200)
    work_mode: Literal["Remote", "Hybrid", "On-site"] | None = None
    duration: str | None = Field(default=None, min_length=2, max_length=100)
    stipend: str | None = Field(default=None, max_length=200)
    application_deadline: date | None = None
    application_url: HttpUrl | None = None
    status: Literal["active", "expired", "closed"] | None = None


class AdminInternshipApplicationRead(BaseModel):
    id: int
    user_id: int
    student_name: str
    student_email: str
    opportunity_id: int
    opportunity_title: str
    company_name: str
    status: ApplicationStatus
    application_date: date
    external_application_url: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime


class AdminInternshipApplicationListRead(BaseModel):
    items: list[AdminInternshipApplicationRead]
    total: int
    page: int
    page_size: int


class AdminInternshipApplicationStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: ApplicationStatus
    notes: str | None = Field(default=None, max_length=3000)


class AdminAuditRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    admin_name: str
    action: str
    resource_type: str
    resource_id: str
    result: str
    details: str | None
    created_at: datetime
