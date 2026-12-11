from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.data.initial_questions import INITIAL_ASSESSMENT
from app.data.learning_catalog import TOPICS
from app.main import app
from app.models import (
    Assessment,
    AssessmentQuestion,
    AssessmentResult,
    AssessmentSession,
    LessonExercise,
    TopicAssessmentAttempt,
    TopicPerformance,
    User,
    UserProfile,
)
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog


@pytest.fixture
def learning_database() -> Generator[sessionmaker, None, None]:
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
def learning_client(learning_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, email: str) -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    response = client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "full_name": "Learning Student",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Build confidence with Python.",
        },
    )
    assert response.status_code == 201
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    login = client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    )
    assert login.status_code == 200
    return {"X-CSRF-Token": csrf}


def create_diagnostic_result(
    db,
    user: User,
    topic_scores: dict[str, int],
) -> AssessmentResult:
    assessment = db.scalar(
        select(Assessment).where(Assessment.slug == INITIAL_ASSESSMENT["slug"])
    )
    assert assessment is not None
    submitted_at = datetime.now(timezone.utc)
    session = AssessmentSession(
        id=str(uuid4()),
        user_id=user.id,
        assessment_id=assessment.id,
        started_at=submitted_at - timedelta(minutes=10),
        expires_at=submitted_at + timedelta(minutes=20),
        submitted_at=submitted_at,
        status="submitted",
        question_order=[],
    )
    db.add(session)
    db.flush()
    scores = [Decimal(topic_scores[topic["slug"]]) for topic in TOPICS]
    overall_score = sum(scores) / Decimal(len(scores))
    result = AssessmentResult(
        session_id=session.id,
        assessment_id=assessment.id,
        user_id=user.id,
        total_questions=28,
        attempted_questions=28,
        correct_answers=14,
        incorrect_answers=14,
        unanswered_questions=0,
        total_marks=100,
        earned_marks=int(overall_score),
        score_percent=overall_score,
        proficiency_level=(
            "Beginner"
            if overall_score <= 40
            else "Moderate"
            if overall_score <= 70
            else "Advanced"
        ),
        recommendation="Initial diagnostic result.",
        auto_submitted=False,
        submitted_at=submitted_at,
    )
    db.add(result)
    db.flush()
    for topic in TOPICS:
        score = Decimal(topic_scores[topic["slug"]])
        db.add(
            TopicPerformance(
                result_id=result.id,
                user_id=user.id,
                topic_slug=topic["slug"],
                topic_name=topic["name"],
                total_questions=4,
                attempted_questions=4,
                correct_answers=2,
                total_marks=100,
                earned_marks=int(score),
                score_percent=score,
                performance=(
                    "needs_practice"
                    if score <= 40
                    else "developing"
                    if score <= 70
                    else "strong"
                ),
            )
        )
    db.commit()
    db.refresh(result)
    return result


def add_user(db, email: str) -> User:
    user = User(
        full_name="Learning Student",
        email=email,
        hashed_password=hash_password("SecurePass123"),
        role="student",
        profile=UserProfile(
            educational_qualification="Undergraduate",
            learning_interests=["Python"],
            learning_goals="Build confidence with Python.",
        ),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_catalog_is_seeded_and_lesson_access_is_prerequisite_aware(
    learning_client: TestClient,
    learning_database: sessionmaker,
) -> None:
    catalog = learning_client.get("/learning/catalog")
    assert catalog.status_code == 200
    assert len(catalog.json()) == 1
    assert len(catalog.json()[0]["topics"]) == 7
    assert sum(len(topic["lessons"]) for topic in catalog.json()[0]["topics"]) == 21
    assert learning_client.get("/learning/lessons/algorithmic-thinking").status_code == 401

    csrf = register_and_login(learning_client, "learning-content@example.com")
    assert learning_client.get("/learning/courses/python-foundations").status_code == 409
    with learning_database() as db:
        user = db.scalar(select(User).where(User.email == "learning-content@example.com"))
        assert user is not None
        create_diagnostic_result(db, user, {topic["slug"]: 25 for topic in TOPICS})

    course = learning_client.get("/learning/courses/python-foundations")
    assert course.status_code == 200
    assert course.json()["total_lessons"] == 21
    assert Decimal(course.json()["progress_percent"]) == 0
    parameters = learning_client.get("/learning/lessons/parameters-and-return-values")
    assert parameters.status_code == 409

    lesson = learning_client.get("/learning/lessons/algorithmic-thinking")
    assert lesson.status_code == 200
    assert len(lesson.json()["sections"]) == 4
    assert lesson.json()["sections"][1]["section_type"] == "code"
    assert lesson.json()["exercise"]["options"]
    assert "correct_option_index" not in lesson.json()["exercise"]

    read_progress = learning_client.patch(
        "/learning/lessons/algorithmic-thinking/reading-progress",
        headers=csrf,
        json={"last_section_slug": "worked-example", "progress_percent": 50},
    )
    assert read_progress.status_code == 200
    restored = learning_client.get("/learning/lessons/algorithmic-thinking").json()
    assert restored["reading_progress_percent"] == 50
    assert restored["last_section_slug"] == "worked-example"

    assert learning_client.put(
        "/learning/lessons/algorithmic-thinking/bookmark",
        headers=csrf,
    ).status_code == 204
    assert learning_client.put(
        "/learning/lessons/algorithmic-thinking/bookmark",
        headers=csrf,
    ).status_code == 204
    assert len(learning_client.get("/learning/bookmarks").json()) == 1

    with learning_database() as db:
        exercise = db.scalar(
            select(LessonExercise).where(
                LessonExercise.slug == "algorithmic-thinking-knowledge-check"
            )
        )
        assert exercise is not None
        correct_option = exercise.correct_option_index
    attempt = learning_client.post(
        "/learning/exercises/algorithmic-thinking-knowledge-check/attempts",
        headers=csrf,
        json={"selected_option_index": correct_option},
    )
    assert attempt.status_code == 201
    assert attempt.json()["is_correct"] is True
    assert "correct_option_index" not in attempt.json()


def test_topic_assessment_updates_only_its_topic_and_is_user_isolated(
    learning_client: TestClient,
    learning_database: sessionmaker,
) -> None:
    assert learning_client.get("/learning/topics/functions/assessment").status_code == 401
    csrf = register_and_login(learning_client, "topic-quiz-owner@example.com")
    assert learning_client.post(
        "/learning/topics/functions/assessment/start",
        headers=csrf,
    ).status_code == 409

    scores = {topic["slug"]: 55 for topic in TOPICS}
    scores["functions"] = 25
    with learning_database() as db:
        owner = db.scalar(select(User).where(User.email == "topic-quiz-owner@example.com"))
        assert owner is not None
        initial_result = create_diagnostic_result(db, owner, scores)

    recommendation = learning_client.get("/learning/topics/functions/assessment")
    assert recommendation.status_code == 200
    assert recommendation.json()["difficulty"] == "beginner"
    started = learning_client.post(
        "/learning/topics/functions/assessment/start",
        headers=csrf,
    )
    assert started.status_code == 201
    attempt_id = started.json()["attempt_id"]
    questions = started.json()["questions"]
    assert len(questions) == 3
    assert all(
        "correct_option_index" not in question and "explanation" not in question
        for question in questions
    )

    duplicate_start = learning_client.post(
        "/learning/topics/functions/assessment/start",
        headers=csrf,
    )
    assert duplicate_start.status_code == 201
    assert duplicate_start.json()["attempt_id"] == attempt_id
    assert duplicate_start.json()["attempt_number"] == started.json()["attempt_number"]

    with learning_database() as db:
        questions_by_id = {
            question.id: question
            for question in db.scalars(select(AssessmentQuestion)).all()
        }
    for question in questions:
        saved = learning_client.put(
            f"/learning/assessment-attempts/{attempt_id}/answers/{question['id']}",
            headers=csrf,
            json={
                "selected_option_index": questions_by_id[
                    question["id"]
                ].correct_option_index
            },
        )
        assert saved.status_code == 204

    result_response = learning_client.post(
        f"/learning/assessment-attempts/{attempt_id}/submit",
        headers=csrf,
    )
    assert result_response.status_code == 200
    result = result_response.json()
    assert result["total_questions"] == 3
    assert result["correct_answers"] == 3
    assert Decimal(result["score_percent"]) == 100
    assert result["adaptive_path_version"] > 0
    assert all("explanation" in question for question in result["questions"])

    duplicate_submit = learning_client.post(
        f"/learning/assessment-attempts/{attempt_id}/submit",
        headers=csrf,
    )
    assert duplicate_submit.status_code == 200
    assert duplicate_submit.json()["attempt_id"] == attempt_id
    assert Decimal(duplicate_submit.json()["score_percent"]) == 100

    path = learning_client.get("/adaptive/paths/current").json()
    topic_scores = {topic["topic_slug"]: topic["score_percent"] for topic in path["topic_recommendations"]}
    assert Decimal(topic_scores["functions"]) == 100
    assert Decimal(topic_scores["variables-and-data-types"]) == 55
    assert learning_client.get("/learning/topics/functions/assessment/history").json()["results"][0]["attempt_id"] == attempt_id
    assert learning_client.get("/learning/progress").json()["summary"]["completed_topic_assessments"] == 1
    assert path["source_result_id"] == initial_result.id

    retake = learning_client.post(
        "/learning/topics/functions/assessment/start",
        headers=csrf,
    )
    assert retake.status_code == 201
    assert retake.json()["attempt_id"] != attempt_id
    assert retake.json()["difficulty"] == "advanced"

    logout_csrf = learning_client.get("/auth/csrf").json()["csrf_token"]
    learning_client.post("/auth/logout", headers={"X-CSRF-Token": logout_csrf})
    second_csrf = register_and_login(learning_client, "topic-quiz-other@example.com")
    assert learning_client.get(
        f"/learning/assessment-attempts/{attempt_id}",
    ).status_code == 404
    assert learning_client.get("/learning/progress").json()["recent_topic_assessments"] == []
    assert learning_client.post("/auth/logout", headers=second_csrf).status_code == 204


def test_expired_topic_assessment_is_auto_submitted(
    learning_client: TestClient,
    learning_database: sessionmaker,
) -> None:
    csrf = register_and_login(learning_client, "topic-quiz-timeout@example.com")
    with learning_database() as db:
        user = db.scalar(select(User).where(User.email == "topic-quiz-timeout@example.com"))
        assert user is not None
        create_diagnostic_result(db, user, {topic["slug"]: 25 for topic in TOPICS})

    started = learning_client.post(
        "/learning/topics/functions/assessment/start",
        headers=csrf,
    )
    assert started.status_code == 201
    attempt_id = started.json()["attempt_id"]
    with learning_database() as db:
        attempt = db.get(TopicAssessmentAttempt, attempt_id)
        assert attempt is not None
        attempt.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

    restored = learning_client.get(f"/learning/assessment-attempts/{attempt_id}")
    assert restored.status_code == 200
    assert restored.json()["status"] == "expired"
    assert restored.json()["result"]["auto_submitted"] is True
    assert Decimal(restored.json()["result"]["score_percent"]) == 0


def test_unplanned_lesson_progress_requires_unlocked_prerequisites(
    learning_client: TestClient,
    learning_database: sessionmaker,
) -> None:
    csrf = register_and_login(learning_client, "unplanned-lesson@example.com")
    with learning_database() as db:
        user = db.scalar(select(User).where(User.email == "unplanned-lesson@example.com"))
        assert user is not None
        create_diagnostic_result(db, user, {topic["slug"]: 25 for topic in TOPICS})

    prerequisite_progress = learning_client.patch(
        "/learning/lessons/algorithmic-thinking/progress",
        headers=csrf,
        json={"status": "completed"},
    )
    assert prerequisite_progress.status_code == 200

    unplanned_progress = {
        "status": "in_progress",
    }
    assert learning_client.patch(
        "/adaptive/lessons/decompose-problems/progress",
        headers=csrf,
        json=unplanned_progress,
    ).status_code == 404
    accepted = learning_client.patch(
        "/learning/lessons/decompose-problems/progress",
        headers=csrf,
        json=unplanned_progress,
    )
    assert accepted.status_code == 200

    blocked = learning_client.patch(
        "/learning/lessons/algorithm-efficiency/progress",
        headers=csrf,
        json=unplanned_progress,
    )
    assert blocked.status_code == 409

