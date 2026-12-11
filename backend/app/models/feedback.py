from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.assessment import UTCDateTime


class LessonFeedback(Base):
    __tablename__ = "lesson_feedback"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_lesson_feedback_user_lesson"),
        CheckConstraint("rating BETWEEN 1 AND 5", name="ck_lesson_feedback_rating"),
        CheckConstraint("clarity_rating BETWEEN 1 AND 5", name="ck_lesson_clarity_rating"),
        CheckConstraint("difficulty_rating BETWEEN 1 AND 5", name="ck_lesson_difficulty_rating"),
        CheckConstraint("moderation_status IN ('visible','pending','hidden')", name="ck_lesson_feedback_moderation"),
        Index("ix_lesson_feedback_lesson_created", "lesson_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    clarity_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    helpful: Mapped[bool] = mapped_column(Boolean, nullable=False)
    comments: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(20), default="visible", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False)


class CourseFeedback(Base):
    __tablename__ = "course_feedback"
    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_course_feedback_user_course"),
        CheckConstraint("overall_rating BETWEEN 1 AND 5", name="ck_course_overall_rating"),
        CheckConstraint("content_quality BETWEEN 1 AND 5", name="ck_course_content_quality"),
        CheckConstraint("learning_experience BETWEEN 1 AND 5", name="ck_course_learning_experience"),
        CheckConstraint("difficulty_level BETWEEN 1 AND 5", name="ck_course_difficulty_level"),
        CheckConstraint("moderation_status IN ('visible','pending','hidden')", name="ck_course_feedback_moderation"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True, nullable=False)
    overall_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    content_quality: Mapped[int] = mapped_column(Integer, nullable=False)
    learning_experience: Mapped[int] = mapped_column(Integer, nullable=False)
    difficulty_level: Mapped[int] = mapped_column(Integer, nullable=False)
    suggestions: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    comments: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(20), default="visible", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False)


class AssessmentFeedback(Base):
    __tablename__ = "assessment_feedback"
    __table_args__ = (
        UniqueConstraint("user_id", "attempt_id", name="uq_assessment_feedback_user_attempt"),
        CheckConstraint("difficulty_rating BETWEEN 1 AND 5", name="ck_assessment_difficulty_rating"),
        CheckConstraint("question_clarity BETWEEN 1 AND 5", name="ck_assessment_question_clarity"),
        CheckConstraint("time_limit_suitability BETWEEN 1 AND 5", name="ck_assessment_time_suitability"),
        CheckConstraint("experience_rating BETWEEN 1 AND 5", name="ck_assessment_experience_rating"),
        CheckConstraint("moderation_status IN ('visible','pending','hidden')", name="ck_assessment_feedback_moderation"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    attempt_id: Mapped[str] = mapped_column(ForeignKey("topic_assessment_attempts.id", ondelete="CASCADE"), index=True, nullable=False)
    difficulty_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    question_clarity: Mapped[int] = mapped_column(Integer, nullable=False)
    time_limit_suitability: Mapped[int] = mapped_column(Integer, nullable=False)
    experience_rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comments: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(20), default="visible", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False)


class PlatformFeedback(Base):
    __tablename__ = "platform_feedback"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_platform_feedback_user"),
        CheckConstraint("overall_satisfaction BETWEEN 1 AND 5", name="ck_platform_overall_satisfaction"),
        CheckConstraint("interface_usability BETWEEN 1 AND 5", name="ck_platform_interface_usability"),
        CheckConstraint("chat_experience BETWEEN 1 AND 5", name="ck_platform_chat_experience"),
        CheckConstraint("personalized_learning BETWEEN 1 AND 5", name="ck_platform_personalized_learning"),
        CheckConstraint("gamification_experience BETWEEN 1 AND 5", name="ck_platform_gamification"),
        CheckConstraint("moderation_status IN ('visible','pending','hidden')", name="ck_platform_feedback_moderation"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    overall_satisfaction: Mapped[int] = mapped_column(Integer, nullable=False)
    interface_usability: Mapped[int] = mapped_column(Integer, nullable=False)
    chat_experience: Mapped[int] = mapped_column(Integer, nullable=False)
    personalized_learning: Mapped[int] = mapped_column(Integer, nullable=False)
    gamification_experience: Mapped[int] = mapped_column(Integer, nullable=False)
    suggestions: Mapped[str | None] = mapped_column(String(3000), nullable=True)
    moderation_status: Mapped[str] = mapped_column(String(20), default="visible", nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False)
