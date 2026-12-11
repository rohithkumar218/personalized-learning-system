from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


WorkMode = Literal["Remote", "Hybrid", "On-site"]
OpportunityStatus = Literal["active", "expired", "closed"]
ApplicationStatus = Literal["Interested", "Applied", "Assessment", "Interview", "Selected", "Rejected", "Withdrawn"]


class OpportunityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=2, max_length=200)
    company_name: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=10, max_length=5000)
    required_skills: list[str] = Field(min_length=1, max_length=30)
    preferred_skills: list[str] = Field(default_factory=list, max_length=30)
    eligibility_criteria: str = Field(min_length=5, max_length=2000)
    location: str = Field(min_length=2, max_length=200)
    work_mode: WorkMode
    duration: str = Field(min_length=2, max_length=100)
    stipend: str | None = Field(default=None, max_length=200)
    application_deadline: date
    application_url: HttpUrl
    status: OpportunityStatus = "active"
    is_sample: bool = False


class OpportunityRead(BaseModel):
    id: int
    title: str
    company_name: str
    description: str
    required_skills: list[str]
    preferred_skills: list[str]
    eligibility_criteria: str
    location: str
    work_mode: WorkMode
    duration: str
    stipend: str | None
    application_deadline: date
    application_url: str
    status: OpportunityStatus
    is_sample: bool
    is_saved: bool = False
    match_score: int | None = None
    match_reason: str | None = None
    skills_have: list[str] = Field(default_factory=list)
    skills_missing: list[str] = Field(default_factory=list)
    suggested_lessons: list[str] = Field(default_factory=list)


class CareerProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    preferred_location: str | None = Field(default=None, max_length=200)
    preferred_work_mode: WorkMode | None = None
    career_interests: list[str] = Field(default_factory=list, max_length=30)
    demonstrated_skills: list[str] = Field(default_factory=list, max_length=30)
    project_experience: str | None = Field(default=None, max_length=3000)


class CareerProfileRead(BaseModel):
    preferred_location: str | None
    preferred_work_mode: WorkMode | None
    career_interests: list[str]
    demonstrated_skills: list[str]
    project_experience: str | None
    completed_topics: list[str]
    topic_proficiency: dict[str, float]
    demonstrated_topic_skills: list[str]
    completed_courses: list[str]
    completed_lessons: list[str]
    assessment_average: float | None


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opportunity_id: int
    status: ApplicationStatus = "Interested"
    application_date: date | None = None
    external_application_url: HttpUrl | None = None
    notes: str | None = Field(default=None, max_length=3000)


class ApplicationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: ApplicationStatus
    notes: str | None = Field(default=None, max_length=3000)
    external_application_url: HttpUrl | None = None


class ApplicationRead(BaseModel):
    id: int
    opportunity_id: int
    opportunity_title: str
    company_name: str
    status: ApplicationStatus
    application_date: date
    external_application_url: str | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
