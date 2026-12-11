from datetime import date, datetime, timezone
from decimal import Decimal
import re

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    CareerProfile,
    Course,
    InternshipApplication,
    InternshipOpportunity,
    LearnerProficiency,
    LearningPath,
    LearningPathItem,
    LearningTopic,
    Lesson,
    LessonProgress,
    SavedOpportunity,
    TopicAssessmentAttempt,
)
from app.models.user import User
from app.schemas.career import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationUpdate,
    CareerProfileRead,
    CareerProfileUpdate,
    OpportunityCreate,
    OpportunityRead,
)


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def seed_sample_opportunities(db: Session) -> None:
    settings = get_settings()
    if settings.environment.lower() not in ("development", "test"):
        return
    samples = [
        {
            "title": "Python Learning Intern",
            "company_name": "Sample Learning Lab",
            "description": "A clearly labelled development-only sample role for practicing Python problem-solving and lesson-based skills.",
            "required_skills": ["Python", "Functions", "Loops"],
            "preferred_skills": ["Object-oriented programming"],
            "eligibility_criteria": "Students with basic Python study and a willingness to complete exercises.",
            "location": "Remote",
            "work_mode": "Remote",
            "duration": "12 weeks",
            "stipend": "Development sample only",
            "application_deadline": date.today() + __import__("datetime").timedelta(days=30),
            "application_url": "https://example.com/sample-python-internship",
        },
        {
            "title": "Junior Data Practice Intern",
            "company_name": "Sample Analytics Studio",
            "description": "A development-only sample opportunity focused on lists, dictionaries, Python, and basic data exercises.",
            "required_skills": ["Python", "Basic data structures"],
            "preferred_skills": ["Variables and data types"],
            "eligibility_criteria": "Students who have studied basic Python collections.",
            "location": "Remote",
            "work_mode": "Hybrid",
            "duration": "8 weeks",
            "stipend": "Development sample only",
            "application_deadline": date.today() + __import__("datetime").timedelta(days=45),
            "application_url": "https://example.com/sample-data-internship",
        },
    ]
    for sample in samples:
        existing = db.scalar(
            select(InternshipOpportunity).where(
                InternshipOpportunity.title == sample["title"],
                InternshipOpportunity.company_name == sample["company_name"],
            )
        )
        if existing is None:
            db.add(InternshipOpportunity(
                **sample,
                status="active",
                is_sample=True,
            ))
    db.commit()


def _ensure_profile(db: Session, user: User) -> CareerProfile:
    profile = db.get(CareerProfile, user.id)
    if profile is None:
        profile = CareerProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


def get_career_profile(db: Session, user: User) -> CareerProfileRead:
    profile = _ensure_profile(db, user)
    proficiency_rows = db.scalars(
        select(LearnerProficiency).where(LearnerProficiency.user_id == user.id)
    ).all()
    topic_names = {
        topic.slug: topic.name
        for topic in db.scalars(select(LearningTopic).where(LearningTopic.is_active.is_(True))).all()
    }
    completed_lessons = [
        lesson.title
        for lesson in db.scalars(
            select(Lesson)
            .join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
            .where(
                LessonProgress.user_id == user.id,
                LessonProgress.status == "completed",
            )
            .order_by(Lesson.topic_slug, Lesson.sequence)
        ).all()
    ]
    completed_topic_slugs = [
        slug
        for slug in {lesson.topic_slug for lesson in db.scalars(
            select(Lesson)
            .join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
            .where(
                LessonProgress.user_id == user.id,
                LessonProgress.status == "completed",
            )
        ).all()}
    ]
    completed_topic_names = [topic_names.get(slug, slug) for slug in completed_topic_slugs]
    topic_proficiency = {
        topic_names.get(row.topic_slug, row.topic_slug): float(row.score_percent or 0)
        for row in proficiency_rows
    }
    assessment_scores = db.scalars(
        select(TopicAssessmentAttempt.score_percent).where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status.in_(("submitted", "expired")),
            TopicAssessmentAttempt.score_percent.is_not(None),
        )
    ).all()
    average = (
        float(sum(Decimal(str(score)) for score in assessment_scores) / Decimal(len(assessment_scores)))
        if assessment_scores
        else None
    )
    return CareerProfileRead(
        preferred_location=profile.preferred_location,
        preferred_work_mode=profile.preferred_work_mode,
        career_interests=profile.career_interests,
        demonstrated_skills=profile.demonstrated_skills,
        project_experience=profile.project_experience,
        completed_topics=completed_topic_names,
        topic_proficiency=topic_proficiency,
        demonstrated_topic_skills=[topic_names.get(row.topic_slug, row.topic_slug) for row in proficiency_rows if row.score_percent is not None and row.score_percent >= 70],
        completed_courses=[] if not completed_lessons else ["Python Foundations"],
        completed_lessons=completed_lessons,
        assessment_average=average,
    )


def update_career_profile(db: Session, user: User, payload: CareerProfileUpdate) -> CareerProfileRead:
    profile = _ensure_profile(db, user)
    profile.preferred_location = payload.preferred_location
    profile.preferred_work_mode = payload.preferred_work_mode
    profile.career_interests = payload.career_interests
    profile.demonstrated_skills = payload.demonstrated_skills
    profile.project_experience = payload.project_experience
    db.commit()
    db.refresh(profile)
    return get_career_profile(db, user)


def _profile_skill_set(db: Session, user: User) -> tuple[set[str], dict[str, float]]:
    profile = get_career_profile(db, user)
    skills = {_normalize(skill) for skill in profile.demonstrated_skills}
    for topic in profile.demonstrated_topic_skills:
        skills.add(_normalize(topic))
    for topic, score in profile.topic_proficiency.items():
        if score >= 70:
            skills.add(_normalize(topic))
    return skills, profile.topic_proficiency


def _match_opportunity(db: Session, user: User, opportunity: InternshipOpportunity) -> OpportunityRead:
    today = date.today()
    if opportunity.status != "active" or opportunity.application_deadline < today:
        return OpportunityRead(
            id=opportunity.id,
            title=opportunity.title,
            company_name=opportunity.company_name,
            description=opportunity.description,
            required_skills=opportunity.required_skills,
            preferred_skills=opportunity.preferred_skills,
            eligibility_criteria=opportunity.eligibility_criteria,
            location=opportunity.location,
            work_mode=opportunity.work_mode,
            duration=opportunity.duration,
            stipend=opportunity.stipend,
            application_deadline=opportunity.application_deadline,
            application_url=opportunity.application_url,
            status="expired" if opportunity.status == "active" else opportunity.status,
            is_sample=opportunity.is_sample,
        )

    skill_set, topic_scores = _profile_skill_set(db, user)
    career_profile = db.get(CareerProfile, user.id)
    required = opportunity.required_skills
    preferred = opportunity.preferred_skills
    have_required = [skill for skill in required if _normalize(skill) in skill_set]
    missing_required = [skill for skill in required if _normalize(skill) not in skill_set]
    have_preferred = [skill for skill in preferred if _normalize(skill) in skill_set]

    required_score = len(have_required) / len(required) if required else 1
    preferred_score = len(have_preferred) / len(preferred) if preferred else 1
    preference_score = 0.5
    if career_profile:
        if career_profile.preferred_location:
            preference_score += 0.25 if _normalize(career_profile.preferred_location) in _normalize(opportunity.location) or _normalize(opportunity.location) in _normalize(career_profile.preferred_location) else 0
        if career_profile.preferred_work_mode:
            preference_score += 0.25 if career_profile.preferred_work_mode == opportunity.work_mode else 0
    preference_score = min(preference_score, 1)

    match_score = round((required_score * 60 + preferred_score * 20 + preference_score * 20))
    suggestions = []
    for skill in missing_required:
        topic = db.scalar(select(LearningTopic).where(
            or_(
                LearningTopic.name.ilike(f"%{skill}%"),
                LearningTopic.slug.ilike(f"%{skill.replace(' ', '-')}%"),
            )
        ))
        if topic:
            lesson = db.scalar(
                select(Lesson).where(
                    Lesson.topic_slug == topic.slug,
                    Lesson.is_active.is_(True),
                ).order_by(Lesson.sequence)
            )
            if lesson:
                suggestions.append(lesson.title)

    is_saved = db.scalar(
        select(SavedOpportunity.id).where(
            SavedOpportunity.user_id == user.id,
            SavedOpportunity.opportunity_id == opportunity.id,
        )
    ) is not None
    return OpportunityRead(
        id=opportunity.id,
        title=opportunity.title,
        company_name=opportunity.company_name,
        description=opportunity.description,
        required_skills=required,
        preferred_skills=preferred,
        eligibility_criteria=opportunity.eligibility_criteria,
        location=opportunity.location,
        work_mode=opportunity.work_mode,
        duration=opportunity.duration,
        stipend=opportunity.stipend,
        application_deadline=opportunity.application_deadline,
        application_url=opportunity.application_url,
        status=opportunity.status,
        is_sample=opportunity.is_sample,
        is_saved=is_saved,
        match_score=match_score,
        match_reason=(
            f"Heuristic match: {len(have_required)} of {len(required)} required skills are demonstrated "
            f"through the current course record; {len(have_preferred)} of {len(preferred)} preferred skills "
            "match, with location and work-mode preferences also considered."
        ),
        skills_have=have_required + have_preferred,
        skills_missing=missing_required,
        suggested_lessons=suggestions,
    )


def list_opportunities(
    db: Session,
    user: User,
    search: str | None = None,
    skill: str | None = None,
    location: str | None = None,
    work_mode: str | None = None,
    sort: str = "deadline",
) -> list[OpportunityRead]:
    today = date.today()
    query = select(InternshipOpportunity).where(
        InternshipOpportunity.status == "active",
        InternshipOpportunity.application_deadline >= today,
    )
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(
            InternshipOpportunity.title.ilike(pattern),
            InternshipOpportunity.company_name.ilike(pattern),
        ))
    if location:
        query = query.where(InternshipOpportunity.location.ilike(f"%{location.strip()}%"))
    if work_mode:
        query = query.where(InternshipOpportunity.work_mode == work_mode)
    opportunities = db.scalars(query).all()
    if skill:
        needle = _normalize(skill)
        opportunities = [
            opportunity
            for opportunity in opportunities
            if any(needle in _normalize(item) for item in opportunity.required_skills + opportunity.preferred_skills)
        ]
    matched = [_match_opportunity(db, user, opportunity) for opportunity in opportunities]
    if sort == "relevance":
        matched.sort(key=lambda item: (-(item.match_score or 0), item.application_deadline))
    else:
        matched.sort(key=lambda item: item.application_deadline)
    return matched


def get_opportunity(db: Session, user: User, opportunity_id: int) -> OpportunityRead:
    opportunity = db.get(InternshipOpportunity, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")
    return _match_opportunity(db, user, opportunity)


def save_opportunity(db: Session, user: User, opportunity_id: int) -> OpportunityRead:
    opportunity = db.get(InternshipOpportunity, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")
    existing = db.scalar(
        select(SavedOpportunity).where(
            SavedOpportunity.user_id == user.id,
            SavedOpportunity.opportunity_id == opportunity_id,
        )
    )
    if existing is None:
        db.add(SavedOpportunity(user_id=user.id, opportunity_id=opportunity_id))
        db.commit()
    return _match_opportunity(db, user, opportunity)


def unsave_opportunity(db: Session, user: User, opportunity_id: int) -> None:
    existing = db.scalar(
        select(SavedOpportunity).where(
            SavedOpportunity.user_id == user.id,
            SavedOpportunity.opportunity_id == opportunity_id,
        )
    )
    if existing is not None:
        db.delete(existing)
        db.commit()


def list_saved(db: Session, user: User) -> list[OpportunityRead]:
    opportunity_ids = db.scalars(
        select(SavedOpportunity.opportunity_id)
        .where(SavedOpportunity.user_id == user.id)
        .order_by(SavedOpportunity.saved_at.desc())
    ).all()
    return [
        _match_opportunity(db, user, db.get(InternshipOpportunity, opportunity_id))
        for opportunity_id in opportunity_ids
        if db.get(InternshipOpportunity, opportunity_id) is not None
    ]


def create_opportunity(db: Session, payload: OpportunityCreate) -> OpportunityRead:
    opportunity = InternshipOpportunity(
        title=payload.title,
        company_name=payload.company_name,
        description=payload.description,
        required_skills=payload.required_skills,
        preferred_skills=payload.preferred_skills,
        eligibility_criteria=payload.eligibility_criteria,
        location=payload.location,
        work_mode=payload.work_mode,
        duration=payload.duration,
        stipend=payload.stipend,
        application_deadline=payload.application_deadline,
        application_url=str(payload.application_url),
        status=payload.status,
        is_sample=payload.is_sample,
    )
    db.add(opportunity)
    try:
        db.commit()
        db.refresh(opportunity)
    except SQLAlchemyError:
        db.rollback()
        raise
    return OpportunityRead(
        id=opportunity.id,
        title=opportunity.title,
        company_name=opportunity.company_name,
        description=opportunity.description,
        required_skills=opportunity.required_skills,
        preferred_skills=opportunity.preferred_skills,
        eligibility_criteria=opportunity.eligibility_criteria,
        location=opportunity.location,
        work_mode=opportunity.work_mode,
        duration=opportunity.duration,
        stipend=opportunity.stipend,
        application_deadline=opportunity.application_deadline,
        application_url=opportunity.application_url,
        status=opportunity.status,
        is_sample=opportunity.is_sample,
    )


def create_application(db: Session, user: User, payload: ApplicationCreate) -> ApplicationRead:
    opportunity = db.get(InternshipOpportunity, payload.opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")
    existing = db.scalar(
        select(InternshipApplication).where(
            InternshipApplication.user_id == user.id,
            InternshipApplication.opportunity_id == opportunity.id,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An application already exists for this opportunity.")
    application = InternshipApplication(
        user_id=user.id,
        opportunity_id=opportunity.id,
        status=payload.status,
        application_date=payload.application_date or date.today(),
        external_application_url=str(payload.external_application_url) if payload.external_application_url else opportunity.application_url,
        notes=payload.notes,
    )
    db.add(application)
    try:
        db.commit()
        db.refresh(application)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An application already exists for this opportunity.") from None
    except SQLAlchemyError:
        db.rollback()
        raise
    return ApplicationRead(
        id=application.id,
        opportunity_id=opportunity.id,
        opportunity_title=opportunity.title,
        company_name=opportunity.company_name,
        status=application.status,
        application_date=application.application_date,
        external_application_url=application.external_application_url,
        notes=application.notes,
        created_at=application.created_at,
        updated_at=application.updated_at,
    )


def list_applications(db: Session, user: User) -> list[ApplicationRead]:
    rows = db.execute(
        select(InternshipApplication, InternshipOpportunity)
        .join(InternshipOpportunity, InternshipOpportunity.id == InternshipApplication.opportunity_id)
        .where(InternshipApplication.user_id == user.id)
        .order_by(InternshipApplication.updated_at.desc())
    ).all()
    return [
        ApplicationRead(
            id=application.id,
            opportunity_id=opportunity.id,
            opportunity_title=opportunity.title,
            company_name=opportunity.company_name,
            status=application.status,
            application_date=application.application_date,
            external_application_url=application.external_application_url,
            notes=application.notes,
            created_at=application.created_at,
            updated_at=application.updated_at,
        )
        for application, opportunity in rows
    ]


def update_application(db: Session, user: User, application_id: int, payload: ApplicationUpdate) -> ApplicationRead:
    row = db.scalar(
        select(InternshipApplication).where(
            InternshipApplication.id == application_id,
            InternshipApplication.user_id == user.id,
        )
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    opportunity = db.get(InternshipOpportunity, row.opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Opportunity not found.")
    row.status = payload.status
    row.notes = payload.notes
    if payload.external_application_url is not None:
        row.external_application_url = str(payload.external_application_url)
    db.commit()
    db.refresh(row)
    return ApplicationRead(
        id=row.id,
        opportunity_id=opportunity.id,
        opportunity_title=opportunity.title,
        company_name=opportunity.company_name,
        status=row.status,
        application_date=row.application_date,
        external_application_url=row.external_application_url,
        notes=row.notes,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )
