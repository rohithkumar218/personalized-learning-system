from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.assessment import UTCDateTime


course_topics = Table(
    "course_topics",
    Base.metadata,
    Column("course_id", ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True),
    Column("topic_slug", ForeignKey("learning_topics.slug", ondelete="RESTRICT"), primary_key=True),
)


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(String(1000), nullable=False)
    detailed_description: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
    )
    category: Mapped[str] = mapped_column(String(100), default="Professional Skills", nullable=False)
    level_range: Mapped[str] = mapped_column(String(80), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="beginner", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    prerequisites: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    learning_objectives: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    completion_criteria: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CourseModule(Base):
    __tablename__ = "course_modules"
    __table_args__ = (
        UniqueConstraint("course_id", "slug", name="uq_course_module_slug"),
        UniqueConstraint("course_id", "sort_order", name="uq_course_module_order"),
        CheckConstraint("sort_order > 0", name="ck_course_module_order"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class LessonSection(Base):
    __tablename__ = "lesson_sections"
    __table_args__ = (
        UniqueConstraint("lesson_id", "slug", name="uq_lesson_section_slug"),
        UniqueConstraint("lesson_id", "sort_order", name="uq_lesson_section_order"),
        CheckConstraint("section_type IN ('text', 'code')", name="ck_lesson_section_type"),
        CheckConstraint("sort_order > 0", name="ck_lesson_section_order"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    section_type: Mapped[str] = mapped_column(String(20), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    code: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)


class LessonBookmark(Base):
    __tablename__ = "lesson_bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson_bookmark"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), nullable=False,
    )


class LessonReadingProgress(Base):
    __tablename__ = "lesson_reading_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson_reading_progress"),
        CheckConstraint("progress_percent >= 0 AND progress_percent <= 100",
                        name="ck_reading_progress_percent"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    last_section_id: Mapped[int | None] = mapped_column(
        ForeignKey("lesson_sections.id", ondelete="SET NULL"), nullable=True,
    )
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False,
    )


class LessonExercise(Base):
    __tablename__ = "lesson_exercises"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_lesson_exercise_global_slug"),
        UniqueConstraint("lesson_id", "slug", name="uq_lesson_exercise_slug"),
        CheckConstraint("exercise_type = 'multiple_choice'", name="ck_lesson_exercise_type"),
        CheckConstraint(
            "correct_option_index >= 0 AND correct_option_index <= 3",
            name="ck_lesson_exercise_correct_option",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    slug: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt: Mapped[str] = mapped_column(String(2000), nullable=False)
    options: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    correct_option_index: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(String(1000), nullable=False)
    exercise_type: Mapped[str] = mapped_column(String(30), default="multiple_choice", nullable=False)


class ExerciseAttempt(Base):
    __tablename__ = "lesson_exercise_attempts"
    __table_args__ = (
        CheckConstraint(
            "selected_option_index >= 0 AND selected_option_index <= 3",
            name="ck_exercise_attempt_option",
        ),
        Index("ix_exercise_attempt_user_created", "user_id", "attempted_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    exercise_id: Mapped[int] = mapped_column(
        ForeignKey("lesson_exercises.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    selected_option_index: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    feedback: Mapped[str] = mapped_column(String(1000), nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), nullable=False,
    )


class TopicAssessment(Base):
    __tablename__ = "topic_assessments"
    __table_args__ = (
        UniqueConstraint("topic_slug", "difficulty", name="uq_topic_assessment_difficulty"),
        CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced')",
            name="ck_topic_assessment_difficulty",
        ),
        CheckConstraint("duration_seconds > 0", name="ck_topic_assessment_duration"),
        CheckConstraint("pass_percent >= 0 AND pass_percent <= 100",
                        name="ck_topic_assessment_pass_percent"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True, index=True, nullable=False)
    topic_slug: Mapped[str] = mapped_column(
        ForeignKey("learning_topics.slug", ondelete="RESTRICT"), index=True, nullable=False,
    )
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    instructions: Mapped[str] = mapped_column(String(1000), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=600, nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    pass_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("70"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class TopicAssessmentAttempt(Base):
    __tablename__ = "topic_assessment_attempts"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "topic_assessment_id", "attempt_number",
            name="uq_user_topic_assessment_attempt_number",
        ),
        CheckConstraint(
            "status IN ('in_progress', 'submitted', 'expired')",
            name="ck_topic_assessment_attempt_status",
        ),
        CheckConstraint("attempt_number > 0", name="ck_topic_assessment_attempt_number"),
        CheckConstraint(
            "score_percent IS NULL OR (score_percent >= 0 AND score_percent <= 100)",
            name="ck_topic_assessment_attempt_score",
        ),
        Index(
            "uq_user_active_topic_assessment_attempt",
            "user_id",
            "topic_assessment_id",
            unique=True,
            sqlite_where=text("status = 'in_progress'"),
            postgresql_where=text("status = 'in_progress'"),
        ),
        Index("ix_topic_assessment_attempt_user_submitted", "user_id", "submitted_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    topic_assessment_id: Mapped[int] = mapped_column(
        ForeignKey("topic_assessments.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="in_progress", nullable=False)
    question_order: Mapped[list[int]] = mapped_column(JSON, nullable=False)
    total_questions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    attempted_questions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    correct_answers: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    proficiency_classification: Mapped[str | None] = mapped_column(String(30), nullable=True)
    adaptive_path_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    auto_submitted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class TopicAssessmentAnswer(Base):
    __tablename__ = "topic_assessment_answers"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_topic_attempt_question"),
        CheckConstraint(
            "selected_option_index IS NULL OR "
            "(selected_option_index >= 0 AND selected_option_index <= 3)",
            name="ck_topic_attempt_answer_option",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[str] = mapped_column(
        ForeignKey("topic_assessment_attempts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_questions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    selected_option_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False,
    )
