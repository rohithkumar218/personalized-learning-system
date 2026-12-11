from datetime import datetime
from decimal import Decimal
from typing import Any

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
    text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.assessment import UTCDateTime


lesson_prerequisites = Table(
    "lesson_prerequisites",
    Base.metadata,
    Column("lesson_id", ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True),
    Column("prerequisite_lesson_id", ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True),
    CheckConstraint("lesson_id != prerequisite_lesson_id", name="ck_lesson_prerequisite_not_self"),
)


class AdaptivePolicy(Base):
    __tablename__ = "adaptive_policies"
    __table_args__ = (
        CheckConstraint(
            "needs_improvement_max >= 0 AND developing_max > needs_improvement_max "
            "AND proficient_max >= developing_max AND proficient_max <= 100",
            name="ck_adaptive_policy_threshold_order",
        ),
        CheckConstraint("repeated_poor_attempts >= 2 AND history_window >= repeated_poor_attempts",
                       name="ck_adaptive_policy_history_window"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    needs_improvement_max: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("40"), nullable=False,
    )
    developing_max: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("70"), nullable=False,
    )
    proficient_max: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("85"), nullable=False,
    )
    repeated_poor_attempts: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    history_window: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False,
    )


class LearningTopic(Base):
    __tablename__ = "learning_topics"

    slug: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="topic",
        order_by="Lesson.sequence",
    )


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (
        CheckConstraint(
            "difficulty IN ('beginner', 'intermediate', 'advanced')",
            name="ck_lessons_difficulty",
        ),
        CheckConstraint("estimated_minutes > 0", name="ck_lessons_duration_positive"),
        UniqueConstraint("topic_slug", "sequence", name="uq_topic_lesson_sequence"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    course_module_id: Mapped[int | None] = mapped_column(
        ForeignKey("course_modules.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    topic_slug: Mapped[str] = mapped_column(
        ForeignKey("learning_topics.slug", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    learning_objectives: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    practice_exercises: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    assessment_recommendation: Mapped[str] = mapped_column(String(500), nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    topic: Mapped[LearningTopic] = relationship(back_populates="lessons")
    prerequisites: Mapped[list["Lesson"]] = relationship(
        "Lesson",
        secondary=lesson_prerequisites,
        primaryjoin=lambda: Lesson.id == lesson_prerequisites.c.lesson_id,
        secondaryjoin=lambda: Lesson.id == lesson_prerequisites.c.prerequisite_lesson_id,
        back_populates="dependents",
    )
    dependents: Mapped[list["Lesson"]] = relationship(
        "Lesson",
        secondary=lesson_prerequisites,
        primaryjoin=lambda: Lesson.id == lesson_prerequisites.c.prerequisite_lesson_id,
        secondaryjoin=lambda: Lesson.id == lesson_prerequisites.c.lesson_id,
        back_populates="prerequisites",
    )


class LearnerProficiency(Base):
    __tablename__ = "learner_proficiency"
    __table_args__ = (
        UniqueConstraint("user_id", "topic_slug", name="uq_learner_topic_proficiency"),
        CheckConstraint(
            "classification IN ('needs_improvement', 'developing', 'proficient', 'strong')",
            name="ck_learner_proficiency_classification",
        ),
        CheckConstraint(
            "recommended_difficulty IN ('beginner', 'intermediate', 'advanced')",
            name="ck_learner_proficiency_difficulty",
        ),
        CheckConstraint(
            "score_percent IS NULL OR (score_percent >= 0 AND score_percent <= 100)",
            name="ck_learner_proficiency_score",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    topic_slug: Mapped[str] = mapped_column(
        ForeignKey("learning_topics.slug", ondelete="RESTRICT"), index=True, nullable=False,
    )
    latest_result_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_results.id", ondelete="CASCADE"), nullable=False,
    )
    score_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    classification: Mapped[str] = mapped_column(String(30), nullable=False)
    recommended_difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    repeated_poor_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    needs_revision: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ready_for_advancement: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False,
    )


class LearningPath(Base):
    __tablename__ = "learning_paths"
    __table_args__ = (
        UniqueConstraint("user_id", "version", name="uq_user_learning_path_version"),
        CheckConstraint(
            "overall_proficiency_level IN ('Beginner', 'Moderate', 'Advanced')",
            name="ck_learning_path_overall_level",
        ),
        Index(
            "uq_learning_paths_current_user",
            "user_id",
            unique=True,
            sqlite_where=text("is_current = 1"),
            postgresql_where=text("is_current = true"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    source_result_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_results.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    policy_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    completed_lessons_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_proficiency_level: Mapped[str] = mapped_column(String(20), nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), nullable=False,
    )

    items: Mapped[list["LearningPathItem"]] = relationship(
        back_populates="path",
        cascade="all, delete-orphan",
        order_by="LearningPathItem.position",
    )
    topic_recommendations: Mapped[list["TopicRecommendation"]] = relationship(
        back_populates="path",
        cascade="all, delete-orphan",
        order_by="TopicRecommendation.priority",
    )


class LearningPathItem(Base):
    __tablename__ = "learning_path_items"
    __table_args__ = (
        UniqueConstraint("path_id", "lesson_id", name="uq_learning_path_lesson"),
        UniqueConstraint("path_id", "position", name="uq_learning_path_position"),
        CheckConstraint(
            "status IN ('locked', 'recommended', 'upcoming', 'in_progress', 'completed')",
            name="ck_learning_path_item_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    path_id: Mapped[int] = mapped_column(
        ForeignKey("learning_paths.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="RESTRICT"), index=True, nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="upcoming", nullable=False)
    recommendation_reason: Mapped[str] = mapped_column(String(1000), nullable=False)
    lock_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False,
    )

    path: Mapped[LearningPath] = relationship(back_populates="items")
    lesson: Mapped[Lesson] = relationship()


class TopicRecommendation(Base):
    __tablename__ = "topic_recommendations"
    __table_args__ = (
        UniqueConstraint("path_id", "topic_slug", name="uq_path_topic_recommendation"),
        CheckConstraint(
            "classification IN ('needs_improvement', 'developing', 'proficient', 'strong')",
            name="ck_topic_recommendation_classification",
        ),
        CheckConstraint(
            "recommended_difficulty IN ('beginner', 'intermediate', 'advanced')",
            name="ck_topic_recommendation_difficulty",
        ),
        CheckConstraint(
            "score_percent IS NULL OR (score_percent >= 0 AND score_percent <= 100)",
            name="ck_topic_recommendation_score",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    path_id: Mapped[int] = mapped_column(
        ForeignKey("learning_paths.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    topic_slug: Mapped[str] = mapped_column(
        ForeignKey("learning_topics.slug", ondelete="RESTRICT"), index=True, nullable=False,
    )
    score_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    classification: Mapped[str] = mapped_column(String(30), nullable=False)
    recommended_difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False)
    repeated_poor_attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    recommended_lesson_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_recommended: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    needs_revision: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ready_for_advancement: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reason: Mapped[str] = mapped_column(String(1000), nullable=False)

    path: Mapped[LearningPath] = relationship(back_populates="topic_recommendations")
    topic: Mapped[LearningTopic] = relationship()


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_user_lesson_progress"),
        CheckConstraint(
            "status IN ('in_progress', 'completed')",
            name="ck_lesson_progress_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="RESTRICT"), index=True, nullable=False,
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False,
    )

    lesson: Mapped[Lesson] = relationship()


class AdaptiveLearningHistory(Base):
    __tablename__ = "adaptive_learning_history"
    __table_args__ = (Index("ix_adaptive_history_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False,
    )
    path_id: Mapped[int | None] = mapped_column(
        ForeignKey("learning_paths.id", ondelete="SET NULL"), nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(), server_default=func.now(), nullable=False,
    )
