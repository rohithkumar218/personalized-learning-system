from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models import (
    GamificationProfile,
    Lesson,
    LessonProgress,
    User,
)
from app.services.analytics import get_analytics_summary, get_personal_insights
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog
from app.services.gamification import seed_gamification


@pytest.fixture
def analytics_database() -> Generator[sessionmaker, None, None]:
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
        seed_gamification(db)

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
def analytics_client(analytics_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, email: str) -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "full_name": "Analytics Learner",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Study analytics.",
        },
    ).status_code == 201
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    ).status_code == 200
    return {"X-CSRF-Token": csrf}


def add_user(db, email: str) -> User:
    user = User(
        full_name="Analytics Learner",
        email=email,
        hashed_password=hash_password("SecurePass123"),
        role="student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_empty_student_analytics_are_real_and_safe(
    analytics_database: sessionmaker,
) -> None:
    with analytics_database() as db:
        user = add_user(db, "analytics-empty@example.com")
        summary = get_analytics_summary(db, user)
        insights = get_personal_insights(db, user)
        assert summary.lessons_completed == 0
        assert summary.topic_assessments_completed == 0
        assert summary.average_assessment_score is None
        assert summary.total_xp == 0
        assert summary.time_spent_minutes is None
        assert summary.topics_total == 7
        assert insights.strong_topics == []
        assert insights.weak_topics == []


def test_lesson_progress_and_isolation_feed_analytics(
    analytics_database: sessionmaker,
) -> None:
    with analytics_database() as db:
        owner = add_user(db, "analytics-owner@example.com")
        other = add_user(db, "analytics-other@example.com")
        lesson = db.get(Lesson, 1)
        assert lesson is not None
        db.add(LessonProgress(
            user_id=owner.id,
            lesson_id=lesson.id,
            status="completed",
            completed_at=None,
        ))
        db.commit()
        owner_summary = get_analytics_summary(db, owner)
        other_summary = get_analytics_summary(db, other)
        assert owner_summary.lessons_completed == 1
        assert other_summary.lessons_completed == 0
        assert owner_summary.overall_progress_percent > 0


def test_authenticated_analytics_routes_are_student_isolated(
    analytics_client: TestClient,
    analytics_database: sessionmaker,
) -> None:
    assert analytics_client.get("/analytics/summary").status_code == 401
    csrf = register_and_login(analytics_client, "analytics-api-owner@example.com")
    summary = analytics_client.get("/analytics/summary")
    topics = analytics_client.get("/analytics/topics")
    timeline = analytics_client.get("/analytics/timeline")
    insights = analytics_client.get("/analytics/insights")
    assert summary.status_code == 200
    assert topics.status_code == 200
    assert len(topics.json()) == 7
    assert timeline.status_code == 200
    assert timeline.json() == []
    assert insights.status_code == 200
    assert analytics_client.post(
        "/gamification/summary",
        headers=csrf,
    ).status_code == 405
