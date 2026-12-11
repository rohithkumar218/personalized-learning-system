from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    TypeDecorator,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UTCDateTime(TypeDecorator[datetime]):
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, _dialect: Any) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, _dialect: Any) -> datetime | None:
        if value is None or value.tzinfo is not None:
            return value
        return value.replace(tzinfo=timezone.utc)


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (
        CheckConstraint("duration_seconds > 0", name="ck_assessments_duration_positive"),
        CheckConstraint(
            "beginner_max_percent >= 0 AND moderate_max_percent > beginner_max_percent "
            "AND moderate_max_percent <= 100",
            name="ck_assessments_classification_thresholds",
        ),
        CheckConstraint(
            "weak_topic_max_percent >= 0 AND strong_topic_min_percent <= 100 "
            "AND strong_topic_min_percent > weak_topic_max_percent",
            name="ck_assessments_topic_thresholds",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    instructions: Mapped[str] = mapped_column(String(1000), nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=1800, nullable=False)
    beginner_max_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("40"), nullable=False)
    moderate_max_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("70"), nullable=False)
    weak_topic_max_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("60"), nullable=False)
    strong_topic_min_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("80"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now())

    questions: Mapped[list["AssessmentQuestion"]] = relationship(
        back_populates="assessment",
        cascade="all, delete-orphan",
        order_by="AssessmentQuestion.id",
    )


class AssessmentQuestion(Base):
    __tablename__ = "assessment_questions"
    __table_args__ = (
        UniqueConstraint("assessment_id", "question_key", name="uq_assessment_question_key"),
        CheckConstraint(
            "correct_option_index >= 0 AND correct_option_index <= 3",
            name="ck_question_correct_option",
        ),
        CheckConstraint("marks > 0", name="ck_question_marks_positive"),
        CheckConstraint(
            "difficulty IN ('easy', 'medium', 'difficult')",
            name="ck_question_difficulty",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_key: Mapped[str] = mapped_column(String(100), nullable=False)
    question_text: Mapped[str] = mapped_column(String(2000), nullable=False)
    options: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    correct_option_index: Mapped[int] = mapped_column(Integer, nullable=False)
    topic_slug: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    topic_name: Mapped[str] = mapped_column(String(120), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    marks: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(String(1000), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    assessment: Mapped[Assessment] = relationship(back_populates="questions")


class AssessmentSession(Base):
    __tablename__ = "assessment_sessions"
    __table_args__ = (
        UniqueConstraint("user_id", "assessment_id", name="uq_user_initial_assessment_session"),
        CheckConstraint(
            "status IN ('in_progress', 'submitted', 'expired')",
            name="ck_assessment_session_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="in_progress", nullable=False)
    question_order: Mapped[list[int]] = mapped_column(JSON, nullable=False)

    assessment: Mapped[Assessment] = relationship()
    answers: Mapped[list["AssessmentAnswer"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )
    result: Mapped["AssessmentResult | None"] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        uselist=False,
    )


class AssessmentAnswer(Base):
    __tablename__ = "assessment_answers"
    __table_args__ = (
        UniqueConstraint("session_id", "question_id", name="uq_session_question_answer"),
        CheckConstraint(
            "selected_option_index IS NULL OR "
            "(selected_option_index >= 0 AND selected_option_index <= 3)",
            name="ck_answer_option_index",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    selected_option_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        server_default=func.now(),
        onupdate=func.now(),
    )

    session: Mapped[AssessmentSession] = relationship(back_populates="answers")
    question: Mapped[AssessmentQuestion] = relationship()


class AssessmentResult(Base):
    __tablename__ = "assessment_results"
    __table_args__ = (
        UniqueConstraint("session_id", name="uq_assessment_result_session"),
        CheckConstraint("total_questions > 0", name="ck_result_question_count"),
        CheckConstraint(
            "attempted_questions >= 0 AND correct_answers >= 0 "
            "AND incorrect_answers >= 0 AND unanswered_questions >= 0",
            name="ck_result_answer_counts_nonnegative",
        ),
        CheckConstraint("score_percent >= 0 AND score_percent <= 100", name="ck_result_score_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    attempted_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False)
    incorrect_answers: Mapped[int] = mapped_column(Integer, nullable=False)
    unanswered_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    total_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    earned_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    score_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    proficiency_level: Mapped[str] = mapped_column(String(20), nullable=False)
    recommendation: Mapped[str] = mapped_column(String(1000), nullable=False)
    auto_submitted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    session: Mapped[AssessmentSession] = relationship(back_populates="result")
    topic_performance: Mapped[list["TopicPerformance"]] = relationship(
        back_populates="result",
        cascade="all, delete-orphan",
        order_by="TopicPerformance.topic_name",
    )


class TopicPerformance(Base):
    __tablename__ = "topic_performance"
    __table_args__ = (
        UniqueConstraint("result_id", "topic_slug", name="uq_result_topic_performance"),
        CheckConstraint(
            "performance IN ('strong', 'developing', 'needs_practice')",
            name="ck_topic_performance_level",
        ),
        CheckConstraint("score_percent >= 0 AND score_percent <= 100", name="ck_topic_score_range"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    result_id: Mapped[int] = mapped_column(
        ForeignKey("assessment_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    topic_slug: Mapped[str] = mapped_column(String(100), nullable=False)
    topic_name: Mapped[str] = mapped_column(String(120), nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    attempted_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False)
    total_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    earned_marks: Mapped[int] = mapped_column(Integer, nullable=False)
    score_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    performance: Mapped[str] = mapped_column(String(20), nullable=False)

    result: Mapped[AssessmentResult] = relationship(back_populates="topic_performance")
