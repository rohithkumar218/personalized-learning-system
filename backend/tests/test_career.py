from collections.abc import Generator
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import (
    CareerProfile,
    InternshipOpportunity,
    LearnerProficiency,
    LearningTopic,
    User,
    UserProfile,
)
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog


@pytest.fixture
def career_database() -> Generator[sessionmaker, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with test_session() as db:
        seed_initial_assessment(db)
        seed_learning_catalog(db)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield test_session
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def career_client(career_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, email: str, role: str = "student") -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    registration = client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "full_name": "Career Learner",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Prepare for internships.",
        },
    )
    assert registration.status_code == 201
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    ).status_code == 200
    return {"X-CSRF-Token": csrf}


def opportunity_payload(title: str = "Python Internship") -> dict[str, object]:
    return {
        "title": title,
        "company_name": "Example Learning Company",
        "description": "A validated test opportunity for a Python learning internship.",
        "required_skills": ["Python", "Functions"],
        "preferred_skills": ["Loops"],
        "eligibility_criteria": "Students who have studied Python fundamentals.",
        "location": "Remote",
        "work_mode": "Remote",
        "duration": "12 weeks",
        "stipend": "Test stipend",
        "application_deadline": (date.today() + timedelta(days=30)).isoformat(),
        "application_url": "https://example.com/application",
        "status": "active",
        "is_sample": True,
    }


def test_opportunity_validation_filtering_save_and_application(
    career_client: TestClient,
    career_database: sessionmaker,
) -> None:
    csrf = register_and_login(career_client, "career-owner@example.com")
    invalid = career_client.post(
        "/career/admin/opportunities",
        headers=csrf,
        json={**opportunity_payload(), "work_mode": "Unknown"},
    )
    assert invalid.status_code == 403

    with career_database() as db:
        from app.core.security import hash_password
        admin = User(
            full_name="Career Admin",
            email="career-admin@example.com",
            hashed_password=hash_password("SecurePass123"),
            role="admin",
            profile=UserProfile(
                educational_qualification="Administrator",
                learning_interests=[],
                learning_goals="Manage the platform.",
            ),
        )
        db.add(admin)
        db.commit()

    admin_csrf = career_client.get("/auth/csrf").json()["csrf_token"]
    career_client.post("/auth/logout", headers={"X-CSRF-Token": admin_csrf})
    admin_login_csrf = career_client.get("/auth/csrf").json()["csrf_token"]
    assert career_client.post(
        "/auth/login",
        headers={"X-CSRF-Token": admin_login_csrf},
        json={"email": "career-admin@example.com", "password": "SecurePass123", "remember_me": False},
    ).status_code == 200
    admin_csrf = career_client.get("/auth/csrf").json()["csrf_token"]
    created = career_client.post(
        "/career/admin/opportunities",
        headers={"X-CSRF-Token": admin_csrf},
        json=opportunity_payload(),
    )
    assert created.status_code == 201
    opportunity_id = created.json()["id"]

    logout_csrf = career_client.get("/auth/csrf").json()["csrf_token"]
    career_client.post("/auth/logout", headers={"X-CSRF-Token": logout_csrf})
    student_csrf = register_and_login(career_client, "career-second@example.com")
    listing = career_client.get(
        "/career/opportunities",
        headers=student_csrf,
        params={"search": "Python", "work_mode": "Remote", "sort": "relevance"},
    )
    assert listing.status_code == 200
    assert any(item["id"] == opportunity_id for item in listing.json())

    saved = career_client.put(
        f"/career/opportunities/{opportunity_id}/save",
        headers=student_csrf,
    )
    assert saved.status_code == 200
    assert career_client.get("/career/saved").json()[0]["id"] == opportunity_id

    duplicate_save = career_client.put(
        f"/career/opportunities/{opportunity_id}/save",
        headers=student_csrf,
    )
    assert duplicate_save.status_code == 200

    application = career_client.post(
        "/career/applications",
        headers=student_csrf,
        json={
            "opportunity_id": opportunity_id,
            "status": "Interested",
            "notes": "Review after studying functions.",
        },
    )
    assert application.status_code == 201
    application_id = application.json()["id"]

    duplicate_application = career_client.post(
        "/career/applications",
        headers=student_csrf,
        json={"opportunity_id": opportunity_id, "status": "Applied"},
    )
    assert duplicate_application.status_code == 409

    updated = career_client.patch(
        f"/career/applications/{application_id}",
        headers=student_csrf,
        json={"status": "Applied", "notes": "Submitted my sample application."},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "Applied"


def test_match_score_skills_and_student_isolation(
    career_client: TestClient,
    career_database: sessionmaker,
) -> None:
    first_csrf = register_and_login(career_client, "career-match-first@example.com")
    profile = career_client.put(
        "/career/profile",
        headers=first_csrf,
        json={
            "preferred_location": "Remote",
            "preferred_work_mode": "Remote",
            "career_interests": ["Python"],
            "demonstrated_skills": ["Python"],
            "project_experience": "Built a small Python exercise.",
        },
    )
    assert profile.status_code == 200
    assert profile.json()["demonstrated_skills"] == ["Python"]

    with career_database() as db:
        opportunity = InternshipOpportunity(
            title="Isolation Test Python Role",
            company_name="Test Company",
            description="A test opportunity.",
            required_skills=["Python", "Functions"],
            preferred_skills=["Loops"],
            eligibility_criteria="Test eligibility",
            location="Remote",
            work_mode="Remote",
            duration="10 weeks",
            stipend="Test",
            application_deadline=date.today() + timedelta(days=30),
            application_url="https://example.com/test",
            status="active",
            is_sample=True,
        )
        db.add(opportunity)
        db.commit()
        opportunity_id = opportunity.id

    detail = career_client.get(f"/career/opportunities/{opportunity_id}")
    assert detail.status_code == 200
    assert detail.json()["match_score"] is not None
    assert "Python" in detail.json()["skills_have"]
    assert "Functions" in detail.json()["skills_missing"]
    assert len(detail.json()["match_reason"]) > 20

    career_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": career_client.get("/auth/csrf").json()["csrf_token"]},
    )
    second_csrf = register_and_login(career_client, "career-match-second@example.com")
    assert career_client.get("/career/applications").json() == []
    assert career_client.get("/career/saved").json() == []
