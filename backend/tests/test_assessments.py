from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.data.initial_questions import build_initial_questions
from app.main import app
from app.models import (
    Assessment,
    AssessmentQuestion,
    AssessmentResult,
    AssessmentSession,
    TopicPerformance,
    User,
    UserProfile,
)
from app.services.assessment import classify_proficiency, seed_initial_assessment


@pytest.fixture
def test_database() -> Generator[sessionmaker, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with test_session() as db:
        seed_initial_assessment(db)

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
def client(test_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def csrf_headers(client: TestClient) -> dict[str, str]:
    response = client.get("/auth/csrf")
    assert response.status_code == 200
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def register_and_login(client: TestClient, email: str) -> dict[str, str]:
    csrf = csrf_headers(client)
    registration = client.post(
        "/auth/register",
        headers=csrf,
        json={
            "full_name": "Assessment Learner",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Build confidence in programming.",
        },
    )
    assert registration.status_code == 201
    csrf = csrf_headers(client)
    login = client.post(
        "/auth/login",
        headers=csrf,
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    )
    assert login.status_code == 200
    return csrf


def test_classification_boundaries() -> None:
    assert classify_proficiency(0) == "Beginner"
    assert classify_proficiency(40) == "Beginner"
    assert classify_proficiency(Decimal("40.01")) == "Moderate"
    assert classify_proficiency(41) == "Moderate"
    assert classify_proficiency(70) == "Moderate"
    assert classify_proficiency(Decimal("70.01")) == "Advanced"
    assert classify_proficiency(100) == "Advanced"


def test_question_bank_is_unique_balanced_and_has_four_options() -> None:
    questions = build_initial_questions()

    assert len(questions) == 28
    assert len({question["question_key"] for question in questions}) == 28
    assert len({question["topic_slug"] for question in questions}) == 7
    assert all(len(question["options"]) == 4 for question in questions)
    assert all(question["correct_option_index"] in range(4) for question in questions)
    assert {question["difficulty"] for question in questions} == {"easy", "medium", "difficult"}


def test_assessment_scoring_persistence_duplicate_protection_and_isolation(
    client: TestClient,
    test_database: sessionmaker,
) -> None:
    assert client.get("/assessments/initial/status").status_code == 401
    csrf = register_and_login(client, "first-assessment@example.com")
    status_response = client.get("/assessments/initial/status")
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "not_started"
    assert status_response.json()["question_count"] == 28

    assert client.post("/assessments/initial/start").status_code == 403
    started = client.post("/assessments/initial/start", headers=csrf)
    assert started.status_code == 200
    session_id = started.json()["session_id"]
    assert started.json()["question_count"] == 28
    assert started.json()["expires_at"].endswith("Z") or started.json()["expires_at"].endswith("+00:00")

    state = client.get(f"/assessments/sessions/{session_id}")
    assert state.status_code == 200
    assert len(state.json()["questions"]) == 28
    assert all(len(question["options"]) == 4 for question in state.json()["questions"])
    assert all(
        "correct_option_index" not in question and "explanation" not in question
        for question in state.json()["questions"]
    )

    with test_database() as db:
        questions = {
            question.id: question
            for question in db.scalars(select(AssessmentQuestion)).all()
        }

    for question in state.json()["questions"]:
        stored_question = questions[question["id"]]
        selected_index = (
            stored_question.correct_option_index
            if stored_question.topic_slug == "variables-and-data-types"
            else (stored_question.correct_option_index + 1) % 4
        )
        saved = client.put(
            f"/assessments/sessions/{session_id}/answers/{question['id']}",
            headers=csrf,
            json={"selected_option_index": selected_index},
        )
        assert saved.status_code == 200

    refreshed_state = client.get(f"/assessments/sessions/{session_id}")
    assert len(refreshed_state.json()["saved_answers"]) == 28
    result_response = client.post(
        f"/assessments/sessions/{session_id}/submit",
        headers=csrf,
    )
    assert result_response.status_code == 200
    result = result_response.json()
    assert result["total_questions"] == 28
    assert result["attempted_questions"] == 28
    assert result["correct_answers"] == 4
    assert result["incorrect_answers"] == 24
    assert result["unanswered_questions"] == 0
    assert result["total_marks"] == 35
    assert result["proficiency_level"] == "Beginner"
    assert result["strong_topics"] == ["Variables and data types"]
    assert len(result["weak_topics"]) == 6
    assert "correct_option_index" not in result

    duplicate = client.post(f"/assessments/sessions/{session_id}/submit", headers=csrf)
    assert duplicate.status_code == 200
    assert duplicate.json()["id"] == result["id"]
    assert client.get("/assessments/initial/status").json()["status"] == "completed"
    assert client.post("/assessments/initial/start", headers=csrf).json()["result_id"] == result["id"]
    assert len(client.get("/assessments/history").json()["results"]) == 1
    assert len(client.get("/assessments/topics/performance").json()) == 7
    assert client.get("/assessments/results/latest").json()["id"] == result["id"]

    with test_database() as db:
        assert db.scalar(select(AssessmentResult).where(AssessmentResult.id == result["id"])) is not None
        assert len(
            db.scalars(select(TopicPerformance).where(TopicPerformance.result_id == result["id"])).all()
        ) == 7

    client.post("/auth/logout", headers=csrf_headers(client))
    with TestClient(app) as second_client:
        second_csrf = register_and_login(second_client, "second-assessment@example.com")
        assert second_client.get(f"/assessments/sessions/{session_id}").status_code == 404
        assert second_client.get(f"/assessments/results/{result['id']}").status_code == 404
        assert second_client.get("/assessments/history").json()["results"] == []
        assert second_client.post("/auth/logout", headers=second_csrf).status_code == 204


def test_expired_session_is_submitted_once_and_answers_close(
    client: TestClient,
    test_database: sessionmaker,
) -> None:
    csrf = register_and_login(client, "expired-assessment@example.com")
    started = client.post("/assessments/initial/start", headers=csrf)
    session_id = started.json()["session_id"]

    with test_database() as db:
        session = db.get(AssessmentSession, session_id)
        assert session is not None
        session.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()

    expired = client.get(f"/assessments/sessions/{session_id}")
    assert expired.status_code == 200
    assert expired.json()["status"] == "completed"
    assert expired.json()["questions"] == []
    result_id = expired.json()["result_id"]
    result = client.get(f"/assessments/results/{result_id}").json()
    assert result["auto_submitted"] is True
    assert result["unanswered_questions"] == 28
    assert result["earned_marks"] == 0

    with test_database() as db:
        question_id = db.scalar(select(AssessmentQuestion.id).limit(1))
    answer_after_expiry = client.put(
        f"/assessments/sessions/{session_id}/answers/{question_id}",
        headers=csrf,
        json={"selected_option_index": 0},
    )
    assert answer_after_expiry.status_code == 409
    submitted_again = client.post(f"/assessments/sessions/{session_id}/submit", headers=csrf)
    assert submitted_again.status_code == 200
    assert submitted_again.json()["id"] == result_id


def test_admin_cannot_start_student_assessment(
    client: TestClient,
    test_database: sessionmaker,
) -> None:
    with test_database() as db:
        admin = User(
            full_name="Assessment Admin",
            email="assessment-admin@example.com",
            hashed_password=hash_password("AdminSecure123"),
            role="admin",
            profile=UserProfile(
                educational_qualification="Administrator",
                learning_interests=["Platform administration"],
                learning_goals="Manage platform resources.",
            ),
        )
        db.add(admin)
        db.commit()

    csrf = csrf_headers(client)
    login = client.post(
        "/auth/login",
        headers=csrf,
        json={"email": "assessment-admin@example.com", "password": "AdminSecure123"},
    )
    assert login.status_code == 200
    assert client.get("/assessments/initial/status").status_code == 403
    assert client.post("/assessments/initial/start", headers=csrf).status_code == 403
