from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import (
    Assessment,
    Lesson,
    LessonProgress,
    TopicAssessment,
    TopicAssessmentAttempt,
    User,
)
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog


@pytest.fixture
def feedback_database() -> Generator[sessionmaker, None, None]:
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
def feedback_client(feedback_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, email: str) -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "full_name": "Feedback Learner",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Improve feedback.",
        },
    ).status_code == 201
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    ).status_code == 200
    return {"X-CSRF-Token": csrf}


def lesson_payload() -> dict[str, object]:
    return {
        "rating": 5,
        "clarity_rating": 4,
        "difficulty_rating": 3,
        "helpful": True,
        "comments": "Clear examples.",
    }


def test_lesson_feedback_duplicate_update_delete_and_invalid_rating(
    feedback_client: TestClient,
    feedback_database: sessionmaker,
) -> None:
    csrf = register_and_login(feedback_client, "lesson-feedback@example.com")
    with feedback_database() as db:
        user = db.scalar(select(User).where(User.email == "lesson-feedback@example.com"))
        lesson = db.scalar(select(Lesson).where(Lesson.slug == "algorithmic-thinking"))
        assert user is not None and lesson is not None
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, status="completed"))
        db.commit()

    submitted = feedback_client.post(
        "/feedback/lesson/algorithmic-thinking",
        headers=csrf,
        json=lesson_payload(),
    )
    assert submitted.status_code == 201
    feedback_id = submitted.json()["id"]

    duplicate = feedback_client.post(
        "/feedback/lesson/algorithmic-thinking",
        headers=csrf,
        json=lesson_payload(),
    )
    assert duplicate.status_code == 409

    invalid = feedback_client.post(
        "/feedback/lesson/algorithmic-thinking",
        headers=csrf,
        json={**lesson_payload(), "rating": 6},
    )
    assert invalid.status_code == 422

    updated_payload = {**lesson_payload(), "rating": 3, "comments": "Updated comment."}
    updated = feedback_client.put(
        f"/feedback/lesson/{feedback_id}",
        headers=csrf,
        json=updated_payload,
    )
    assert updated.status_code == 200
    assert updated.json()["rating"] == 3
    assert updated.json()["comments"] == "Updated comment."

    deleted = feedback_client.delete(
        f"/feedback/lesson/{feedback_id}",
        headers=csrf,
    )
    assert deleted.status_code == 204
    assert feedback_client.get("/feedback/history").json() == []


def test_course_participation_assessment_ownership_and_platform_history(
    feedback_client: TestClient,
    feedback_database: sessionmaker,
) -> None:
    csrf = register_and_login(feedback_client, "course-feedback@example.com")
    denied_course = feedback_client.post(
        "/feedback/course/python-foundations",
        headers=csrf,
        json={
            "overall_rating": 5,
            "content_quality": 5,
            "learning_experience": 5,
            "difficulty_level": 3,
            "suggestions": "More examples.",
            "comments": None,
        },
    )
    assert denied_course.status_code == 403

    with feedback_database() as db:
        user = db.scalar(select(User).where(User.email == "course-feedback@example.com"))
        lesson = db.scalar(select(Lesson).where(Lesson.slug == "algorithmic-thinking"))
        assert user is not None and lesson is not None
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, status="in_progress"))

        diagnostic = db.scalar(select(Assessment).where(Assessment.slug == "python-foundations-diagnostic"))
        topic_assessment = db.scalar(select(TopicAssessment).where(TopicAssessment.topic_slug == "loops"))
        if diagnostic is not None:
            pass
        assert topic_assessment is not None
        attempt = TopicAssessmentAttempt(
            id=str(uuid4()),
            user_id=user.id,
            topic_assessment_id=topic_assessment.id,
            attempt_number=1,
            started_at=datetime.now(timezone.utc) - timedelta(minutes=5),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
            submitted_at=datetime.now(timezone.utc),
            status="submitted",
            question_order=[1, 2, 3],
            total_questions=3,
            attempted_questions=3,
            correct_answers=2,
            score_percent=66.67,
            passed=True,
            proficiency_classification="developing",
            auto_submitted=False,
        )
        db.add(attempt)
        db.commit()
        attempt_id = attempt.id

    course = feedback_client.post(
        "/feedback/course/python-foundations",
        headers=csrf,
        json={
            "overall_rating": 4,
            "content_quality": 5,
            "learning_experience": 4,
            "difficulty_level": 3,
            "suggestions": "More examples.",
            "comments": "Useful course.",
        },
    )
    assert course.status_code == 201

    assessment = feedback_client.post(
        f"/feedback/assessment/{attempt_id}",
        headers=csrf,
        json={
            "difficulty_rating": 3,
            "question_clarity": 4,
            "time_limit_suitability": 5,
            "experience_rating": 4,
            "comments": "Fair timing.",
        },
    )
    assert assessment.status_code == 201

    platform = feedback_client.post(
        "/feedback/platform",
        headers=csrf,
        json={
            "overall_satisfaction": 5,
            "interface_usability": 4,
            "chat_experience": 5,
            "personalized_learning": 5,
            "gamification_experience": 4,
            "suggestions": "Keep the mobile layout.",
        },
    )
    assert platform.status_code == 201

    history = feedback_client.get("/feedback/history")
    assert history.status_code == 200
    assert {item["category"] for item in history.json()} == {"course", "assessment", "platform"}

    aggregates = feedback_client.get("/feedback/aggregates")
    assert aggregates.status_code == 200
    assert aggregates.json()["total_submissions"] == 3

    logout_csrf = feedback_client.get("/auth/csrf").json()["csrf_token"]
    feedback_client.post("/auth/logout", headers={"X-CSRF-Token": logout_csrf})
    second_csrf = register_and_login(feedback_client, "course-feedback-other@example.com")
    assert feedback_client.get("/feedback/history").json() == []
    assert feedback_client.delete(
        f"/feedback/assessment/{assessment.json()['id']}",
        headers=second_csrf,
    ).status_code == 404
