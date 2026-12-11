from collections.abc import Generator
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import create_engine

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.data.learning_catalog import TOPICS
from app.main import app
from app.models import (
    AdaptiveLearningHistory,
    AdaptivePolicy,
    Assessment,
    AssessmentResult,
    AssessmentSession,
    LearnerProficiency,
    Lesson,
    LessonProgress,
    TopicPerformance,
    User,
    UserProfile,
)
from app.services.adaptive import (
    classify_topic_score,
    generate_learning_path,
    get_adaptive_history,
    get_current_learning_path,
    update_lesson_progress,
)
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog


@pytest.fixture
def adaptive_database() -> Generator[sessionmaker, None, None]:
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
def adaptive_client(adaptive_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, email: str) -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    registration = client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "full_name": "Adaptive Learner",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Build programming confidence.",
        },
    )
    assert registration.status_code == 201
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    login = client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    )
    assert login.status_code == 200
    return {"X-CSRF-Token": csrf}


def create_assessment_result(
    db,
    user: User,
    topic_scores: dict[str, int],
    submitted_at: datetime | None = None,
) -> AssessmentResult:
    submitted_at = submitted_at or datetime.now(timezone.utc)
    assessment = Assessment(
        slug=f"adaptive-test-{uuid4().hex}",
        title="Adaptive engine test assessment",
        instructions="Test fixture.",
    )
    db.add(assessment)
    db.flush()
    session = AssessmentSession(
        id=str(uuid4()),
        user_id=user.id,
        assessment_id=assessment.id,
        started_at=submitted_at - timedelta(minutes=5),
        expires_at=submitted_at + timedelta(minutes=25),
        submitted_at=submitted_at,
        status="submitted",
        question_order=[],
    )
    db.add(session)
    db.flush()
    scores = [Decimal(topic_scores[topic["slug"]]) for topic in TOPICS]
    overall_score = sum(scores) / Decimal(len(scores))
    overall_level = (
        "Beginner"
        if overall_score <= Decimal("40")
        else "Moderate"
        if overall_score <= Decimal("70")
        else "Advanced"
    )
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
        proficiency_level=overall_level,
        recommendation="Test result.",
        auto_submitted=False,
        submitted_at=submitted_at,
    )
    db.add(result)
    db.flush()
    for topic in TOPICS:
        score = Decimal(topic_scores[topic["slug"]])
        performance = "needs_practice" if score <= 60 else "strong" if score >= 80 else "developing"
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
                performance=performance,
            )
        )
    db.commit()
    db.refresh(result)
    return result


def create_user(db, email: str) -> User:
    user = User(
        full_name="Adaptive Learner",
        email=email,
        hashed_password=hash_password("SecurePass123"),
        role="student",
        profile=UserProfile(
            educational_qualification="Undergraduate",
            learning_interests=["Python"],
            learning_goals="Build programming confidence.",
        ),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def profile_scores(**overrides: int) -> dict[str, int]:
    scores = {topic["slug"]: 90 for topic in TOPICS}
    scores.update(overrides)
    return scores


def test_topic_classification_boundaries_and_difficulty() -> None:
    policy = AdaptivePolicy(
        id=1,
        needs_improvement_max=Decimal("40"),
        developing_max=Decimal("70"),
        proficient_max=Decimal("85"),
        repeated_poor_attempts=2,
        history_window=3,
    )
    cases = [
        (0, "needs_improvement", "beginner"),
        (40, "needs_improvement", "beginner"),
        (40.01, "developing", "intermediate"),
        (70, "developing", "intermediate"),
        (70.01, "proficient", "advanced"),
        (85, "proficient", "advanced"),
        (85.01, "strong", "advanced"),
        (100, "strong", "advanced"),
    ]
    for score, expected_classification, expected_difficulty in cases:
        classification, difficulty, _, _ = classify_topic_score(score, policy)
        assert classification == expected_classification
        assert difficulty == expected_difficulty

    with pytest.raises(ValueError, match="between 0 and 100"):
        classify_topic_score(Decimal("100.01"), policy)


def test_four_performance_profiles_receive_distinct_prerequisite_aware_paths(
    adaptive_database: sessionmaker,
) -> None:
    function_slug = "functions"
    oop_slug = "object-oriented-programming"
    profiles = {
        "strong@example.com": profile_scores(),
        "weak-functions-oop@example.com": profile_scores(**{function_slug: 35, oop_slug: 30}),
        "weak-all@example.com": {topic["slug"]: 25 for topic in TOPICS},
        "strong-foundations-weak-oop@example.com": profile_scores(**{oop_slug: 35}),
    }
    generated: dict[str, object] = {}
    with adaptive_database() as db:
        for email, scores in profiles.items():
            user = create_user(db, email)
            create_assessment_result(db, user, scores)
            generated[email] = generate_learning_path(db, user)

        strong_path = generated["strong@example.com"]
        strong_items = strong_path.items
        assert len(strong_items) == 7
        assert all(item.difficulty == "advanced" for item in strong_items)
        assert all(item.status == "recommended" if index == 0 else item.status == "upcoming"
                   for index, item in enumerate(strong_items))

        weak_path = generated["weak-functions-oop@example.com"]
        weak_titles = [item.title for item in weak_path.items]
        function_fundamentals = weak_titles.index("Write your first functions")
        function_parameters = weak_titles.index("Use parameters and return values")
        oop_fundamentals = weak_titles.index("Meet classes and objects")
        assert function_fundamentals < function_parameters < oop_fundamentals
        assert weak_path.items[oop_fundamentals].status == "locked"
        assert weak_path.items[oop_fundamentals].lock_reason

        weak_all_path = generated["weak-all@example.com"]
        assert weak_all_path.items[0].lesson_slug == "algorithmic-thinking"
        assert weak_all_path.items[0].status == "recommended"
        assert weak_all_path.weak_topics == [topic["name"] for topic in TOPICS]

        foundations_path = generated["strong-foundations-weak-oop@example.com"]
        oop_item = next(item for item in foundations_path.items if item.lesson_slug == "classes-and-objects")
        assert oop_item.status == "recommended"
        assert not oop_item.is_locked

        profile_signatures = {
            email: tuple(item.lesson_slug for item in path.items)
            for email, path in generated.items()
        }
        assert len(set(profile_signatures.values())) == 4


def test_repeated_low_scores_increase_topic_priority(
    adaptive_database: sessionmaker,
) -> None:
    now = datetime.now(timezone.utc)
    with adaptive_database() as db:
        user = create_user(db, "repeat-poor@example.com")
        create_assessment_result(
            db,
            user,
            profile_scores(**{"functions": 20}),
            now - timedelta(days=2),
        )
        create_assessment_result(
            db,
            user,
            profile_scores(**{"functions": 20}),
            now - timedelta(days=1),
        )
        latest = create_assessment_result(
            db,
            user,
            profile_scores(**{"functions": 80, "variables-and-data-types": 50}),
            now,
        )

        path = generate_learning_path(db, user)
        functions = next(
            item for item in path.topic_recommendations if item.topic_slug == "functions"
        )
        assert path.source_result_id == latest.id
        assert functions.repeated_poor_attempts == 2
        assert functions.priority == 1
        assert "2 of your last 3 assessments" in functions.reason


def test_recommendation_explanations_format_boundary_scores_as_percentages(
    adaptive_database: sessionmaker,
) -> None:
    with adaptive_database() as db:
        user = create_user(db, "score-explanation@example.com")
        create_assessment_result(
            db,
            user,
            {topic["slug"]: 40 for topic in TOPICS},
        )

        path = generate_learning_path(db, user)
        programming_topic = next(
            item
            for item in path.topic_recommendations
            if item.topic_slug == "programming-fundamentals"
        )
        assert "score was 40%" in programming_topic.reason
        assert "4E+1%" not in programming_topic.reason


def test_new_assessment_rebuilds_path_and_proficiency(
    adaptive_database: sessionmaker,
) -> None:
    with adaptive_database() as db:
        user = create_user(db, "updated-result@example.com")
        first_result = create_assessment_result(
            db,
            user,
            {topic["slug"]: 25 for topic in TOPICS},
            datetime.now(timezone.utc) - timedelta(minutes=1),
        )
        first_path = generate_learning_path(db, user)
        assert first_path.source_result_id == first_result.id
        assert first_path.items[0].difficulty == "beginner"

        new_result = create_assessment_result(
            db,
            user,
            profile_scores(),
            datetime.now(timezone.utc) + timedelta(seconds=1),
        )
        refreshed = get_current_learning_path(db, user)
        assert refreshed.id != first_path.id
        assert refreshed.version == first_path.version + 1
        assert refreshed.source_result_id == new_result.id
        assert all(item.difficulty == "advanced" for item in refreshed.items)
        assert db.scalar(
            select(LearnerProficiency).where(
                LearnerProficiency.user_id == user.id,
                LearnerProficiency.topic_slug == "functions",
            )
        ).classification == "strong"


def test_lesson_completion_refreshes_path_and_preserves_history(
    adaptive_database: sessionmaker,
) -> None:
    with adaptive_database() as db:
        user = create_user(db, "lesson-completion@example.com")
        create_assessment_result(db, user, {topic["slug"]: 25 for topic in TOPICS})
        initial = get_current_learning_path(db, user)
        assert initial.items[0].lesson_slug == "algorithmic-thinking"

        started = update_lesson_progress(db, user, "algorithmic-thinking", "in_progress")
        assert next(item for item in started.items if item.lesson_slug == "algorithmic-thinking").status == "in_progress"

        completed = update_lesson_progress(db, user, "algorithmic-thinking", "completed")
        assert completed.id != initial.id
        assert completed.version == initial.version + 1
        assert completed.completed_lessons == 1
        completed_lesson = next(
            item for item in completed.items if item.lesson_slug == "algorithmic-thinking"
        )
        assert completed_lesson.status == "completed"
        assert not completed_lesson.is_locked
        assert completed.overall_progress_percent > 0

        current_again = get_current_learning_path(db, user)
        assert current_again.id == completed.id
        lesson_id = db.scalar(
            select(Lesson.id).where(Lesson.slug == "algorithmic-thinking")
        )
        assert db.scalar(
            select(LessonProgress).where(
                LessonProgress.user_id == user.id,
                LessonProgress.lesson_id == lesson_id,
            )
        ).status == "completed"
        paths, events = get_adaptive_history(db, user)
        assert len(paths) == 2
        assert len(events) == 4
        assert paths[0].is_current
        assert not paths[1].is_current
        assert db.scalar(
            select(AdaptiveLearningHistory.id).where(
                AdaptiveLearningHistory.user_id == user.id,
                AdaptiveLearningHistory.event_type == "lesson_progress_updated",
            )
        ) is not None


def test_authenticated_api_handles_missing_assessment_and_isolates_learners(
    adaptive_client: TestClient,
    adaptive_database: sessionmaker,
) -> None:
    assert adaptive_client.get("/adaptive/paths/current").status_code == 401
    register_and_login(adaptive_client, "adaptive-first@example.com")
    assert adaptive_client.get("/adaptive/paths/current").status_code == 409

    with adaptive_database() as db:
        first_user = db.scalar(
            select(User).where(User.email == "adaptive-first@example.com")
        )
        assert first_user is not None
        first_result = create_assessment_result(
            db,
            first_user,
            {topic["slug"]: 25 for topic in TOPICS},
        )
    first_path = adaptive_client.get("/adaptive/paths/current").json()
    assert first_path["source_result_id"] == first_result.id
    assert len(first_path["items"]) > 0

    second_csrf = register_and_login(adaptive_client, "adaptive-second@example.com")
    with adaptive_database() as db:
        second_user = db.scalar(
            select(User).where(User.email == "adaptive-second@example.com")
        )
        assert second_user is not None
        second_result = create_assessment_result(db, second_user, profile_scores())
    second_path_response = adaptive_client.get("/adaptive/paths/current")
    assert second_path_response.status_code == 200
    second_path = second_path_response.json()
    assert second_path["source_result_id"] == second_result.id
    assert second_path["id"] != first_path["id"]
    assert adaptive_client.get("/adaptive/history").json()["paths"][0]["id"] == second_path["id"]

    cross_user_progress = adaptive_client.patch(
        "/adaptive/lessons/algorithmic-thinking/progress",
        headers=second_csrf,
        json={"status": "completed"},
    )
    assert cross_user_progress.status_code == 404
    assert adaptive_client.get("/adaptive/proficiency").json()["latest_result_id"] == second_result.id


def test_admin_policy_is_validated_and_policy_changes_rebuild_paths(
    adaptive_client: TestClient,
    adaptive_database: sessionmaker,
) -> None:
    student_csrf = register_and_login(adaptive_client, "adaptive-policy-student@example.com")
    with adaptive_database() as db:
        student = db.scalar(
            select(User).where(User.email == "adaptive-policy-student@example.com")
        )
        assert student is not None
        create_assessment_result(db, student, profile_scores())
    student_path = adaptive_client.get("/adaptive/paths/current").json()
    assert adaptive_client.patch(
        "/adaptive/policy",
        headers=student_csrf,
        json={
            "needs_improvement_max": 35,
            "developing_max": 65,
            "proficient_max": 85,
            "repeated_poor_attempts": 2,
            "history_window": 3,
        },
    ).status_code == 403

    adaptive_client.post("/auth/logout", headers=student_csrf)
    with adaptive_database() as db:
        admin = User(
            full_name="Adaptive Admin",
            email="adaptive-admin@example.com",
            hashed_password=hash_password("SecurePass123"),
            role="admin",
            profile=UserProfile(
                educational_qualification="Administrator",
                learning_interests=["Platform settings"],
                learning_goals="Manage adaptive learning policy.",
            ),
        )
        db.add(admin)
        db.commit()
    admin_csrf = adaptive_client.get("/auth/csrf").json()["csrf_token"]
    assert adaptive_client.post(
        "/auth/login",
        headers={"X-CSRF-Token": admin_csrf},
        json={"email": "adaptive-admin@example.com", "password": "SecurePass123"},
    ).status_code == 200
    admin_csrf = adaptive_client.get("/auth/csrf").json()["csrf_token"]

    invalid = adaptive_client.patch(
        "/adaptive/policy",
        headers={"X-CSRF-Token": admin_csrf},
        json={
            "needs_improvement_max": 70,
            "developing_max": 40,
            "proficient_max": 85,
            "repeated_poor_attempts": 2,
            "history_window": 3,
        },
    )
    assert invalid.status_code == 422
    updated = adaptive_client.patch(
        "/adaptive/policy",
        headers={"X-CSRF-Token": admin_csrf},
        json={
            "needs_improvement_max": 35,
            "developing_max": 65,
            "proficient_max": 85,
            "repeated_poor_attempts": 2,
            "history_window": 3,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["revision"] == 2
    adaptive_client.post("/auth/logout", headers={"X-CSRF-Token": admin_csrf})

    student_csrf = adaptive_client.get("/auth/csrf").json()["csrf_token"]
    assert adaptive_client.post(
        "/auth/login",
        headers={"X-CSRF-Token": student_csrf},
        json={"email": "adaptive-policy-student@example.com", "password": "SecurePass123"},
    ).status_code == 200
    refreshed_path = adaptive_client.get("/adaptive/paths/current").json()
    assert refreshed_path["id"] != student_path["id"]
    assert refreshed_path["version"] == student_path["version"] + 1
