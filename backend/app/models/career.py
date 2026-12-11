from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.assessment import UTCDateTime


class InternshipOpportunity(Base):
    __tablename__ = "internship_opportunities"
    __table_args__ = (
        CheckConstraint("work_mode IN ('Remote','Hybrid','On-site')", name="ck_internship_work_mode"),
        CheckConstraint("status IN ('active','expired','closed')", name="ck_internship_status"),
        Index("ix_internship_search", "title", "company_name", "location"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    required_skills: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    preferred_skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    eligibility_criteria: Mapped[str] = mapped_column(String(2000), nullable=False)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    work_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    duration: Mapped[str] = mapped_column(String(100), nullable=False)
    stipend: Mapped[str | None] = mapped_column(String(200), nullable=True)
    application_deadline: Mapped[date] = mapped_column(nullable=False)
    application_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False)


class CareerProfile(Base):
    __tablename__ = "career_profiles"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    preferred_location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    preferred_work_mode: Mapped[str | None] = mapped_column(String(20), nullable=True)
    career_interests: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    demonstrated_skills: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    project_experience: Mapped[str | None] = mapped_column(String(3000), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False)


class SavedOpportunity(Base):
    __tablename__ = "saved_opportunities"
    __table_args__ = (
        UniqueConstraint("user_id", "opportunity_id", name="uq_saved_opportunity"),
        Index("ix_saved_opportunity_user_created", "user_id", "saved_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("internship_opportunities.id", ondelete="CASCADE"), index=True, nullable=False)
    saved_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), nullable=False)


class InternshipApplication(Base):
    __tablename__ = "internship_applications"
    __table_args__ = (
        UniqueConstraint("user_id", "opportunity_id", name="uq_application_opportunity"),
        CheckConstraint(
            "status IN ('Interested','Applied','Assessment','Interview','Selected','Rejected','Withdrawn')",
            name="ck_internship_application_status",
        ),
        Index("ix_application_user_updated", "user_id", "updated_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("internship_opportunities.id", ondelete="CASCADE"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="Interested", nullable=False)
    application_date: Mapped[date] = mapped_column(nullable=False)
    external_application_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(3000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), server_default=func.now(), onupdate=func.now(), nullable=False)
