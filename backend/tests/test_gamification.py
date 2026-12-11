from collections.abc import Generator
from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.core.security import hash_password
from app.models import (
    GamificationProfile,
    Lesson,
    LessonProgress,
    LearningTopic,
    User,
    XPTransaction,
)
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog
from app.services.gamification import (
    award_xp,
    evaluate_achievements,
    get_leaderboard,
    record_learning_activity,
    seed_gamification,
)


@pytest.fixture
def gamification_database() -> Generator[sessionmaker, None, None]:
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
    yield test_session
    engine.dispose()


def add_user(db, email: str) -> User:
    user = User(
        full_name=email.split("@")[0].replace("-", " ").title(),
        email=email,
        hashed_password=hash_password("SecurePass123"),
        role="student",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_xp_duplicate_prevention_and_streak_boundaries(gamification_database: sessionmaker) -> None:
    with gamification_database() as db:
        user = add_user(db, "gamification-streak@example.com")
        assert award_xp(db, user, "lesson_completed", "lesson-a", 50, "Lesson")
        assert not award_xp(db, user, "lesson_completed", "lesson-a", 50, "Lesson")
        db.commit()
        profile = db.get(GamificationProfile, user.id)
        assert profile is not None
        assert profile.total_xp == 50

        record_learning_activity(db, user, "lesson_completed", "lesson-a", date(2026, 12, 1))
        record_learning_activity(db, user, "lesson_completed", "lesson-b", date(2026, 12, 2))
        record_learning_activity(db, user, "lesson_completed", "lesson-c", date(2026, 12, 4))
        db.commit()
        db.refresh(profile)
        assert profile.current_streak == 1
        assert profile.longest_streak == 2


def test_daily_practice_challenge_completion_is_unique(gamification_database: sessionmaker) -> None:
    with gamification_database() as db:
        user = add_user(db, "gamification-challenge@example.com")
        for index in range(3):
            record_learning_activity(
                db,
                user,
                "practice_answered",
                f"exercise-{index}",
                date(2026, 12, 8),
            )
        db.commit()
        from sqlalchemy import select
        from app.models import StudentChallenge

        challenge = db.scalar(
            select(StudentChallenge).where(
                StudentChallenge.user_id == user.id,
                StudentChallenge.challenge_slug == "daily_practice",
            )
        )
        assert challenge is not None
        assert challenge.progress_count == 3
        assert challenge.status == "completed"
        profile = db.get(GamificationProfile, user.id)
        assert profile is not None
        assert profile.total_xp == 40


def test_achievements_unlock_from_real_lesson_counts(gamification_database: sessionmaker) -> None:
    with gamification_database() as db:
        user = add_user(db, "gamification-achievement@example.com")
        topic = db.get(LearningTopic, "programming-fundamentals")
        assert topic is not None
        lesson = db.get(Lesson, 1)
        assert lesson is not None
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, status="completed"))
        db.commit()
        unlocked = evaluate_achievements(db, user)
        db.commit()
        assert "first_steps" in unlocked


def test_leaderboard_equal_scores_and_student_isolation(gamification_database: sessionmaker) -> None:
    with gamification_database() as db:
        first = add_user(db, "gamification-first@example.com")
        second = add_user(db, "gamification-second@example.com")
        award_xp(db, first, "lesson_completed", "first", 50, "First lesson")
        award_xp(db, second, "lesson_completed", "second", 50, "First lesson")
        db.commit()

        board = get_leaderboard(db, first, "all_time")
        assert board.entries[0].rank == 1
        assert board.entries[1].rank == 1
        assert board.own_rank == 1
        assert board.own_xp == 50
        assert all("@" not in entry.display_name for entry in board.entries)
