from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    AchievementDefinition,
    ChallengeDefinition,
    ChallengeProgress,
    GamificationProfile,
    LearningActivityDate,
    LessonProgress,
    LearningTopic,
    StudentAchievement,
    StudentChallenge,
    TopicAssessmentAttempt,
    User,
    XPTransaction,
)
from app.schemas.gamification import (
    AchievementRead,
    ChallengeRead,
    GamificationProfileRead,
    GamificationSummaryRead,
    LeaderboardEntryRead,
    LeaderboardRead,
    XPActivityRead,
)
from app.core.config import get_settings


def _xp_rewards() -> dict[str, int]:
    settings = get_settings()
    return {
        "lesson_completed": settings.xp_lesson_completed,
        "assessment_completed": settings.xp_assessment_completed,
        "high_assessment_score": settings.xp_high_assessment_score,
        "perfect_assessment_score": settings.xp_perfect_assessment_score,
        "daily_challenge": 40,
        "weekly_challenge": 150,
        "streak": settings.xp_streak,
    }


XP_REWARDS = _xp_rewards()

ACHIEVEMENTS = [
    ("first_steps", "First Steps", "Complete your first lesson.", "footprints", 1),
    ("quick_learner", "Quick Learner", "Complete five lessons.", "zap", 2),
    ("assessment_starter", "Assessment Starter", "Complete your first topic assessment.", "clipboard", 3),
    ("perfect_score", "Perfect Score", "Earn 100% in a topic assessment.", "trophy", 4),
    ("consistent_learner", "Consistent Learner", "Maintain a 7-day learning streak.", "flame", 5),
    ("knowledge_seeker", "Knowledge Seeker", "Complete five topic assessments.", "book-open", 6),
    ("course_explorer", "Course Explorer", "Complete lessons across five topics.", "compass", 7),
]

CHALLENGES = [
    ("daily_lesson", "Complete a lesson", "Finish one lesson today.", "daily", "lesson_completed", 1, 40),
    ("daily_practice", "Answer three practice questions", "Answer three lesson exercises.", "daily", "practice_answered", 3, 40),
    ("daily_assessment", "Complete a topic assessment", "Pass one topic assessment today.", "daily", "assessment_completed", 1, 60),
    ("weekly_lessons", "Complete five lessons", "Finish five lessons this week.", "weekly", "lesson_completed", 5, 150),
    ("weekly_assessments", "Complete three assessments", "Pass three topic assessments this week.", "weekly", "assessment_completed", 3, 180),
    ("weekly_study_days", "Study on five different days", "Create learning activity on five days this week.", "weekly", "study_day", 5, 200),
]


def utc_activity_date() -> date:
    return datetime.now(timezone.utc).date()


def seed_gamification(db: Session) -> None:
    for slug, name, description, icon, sort_order in ACHIEVEMENTS:
        existing = db.get(AchievementDefinition, slug)
        if existing is None:
            db.add(AchievementDefinition(
                slug=slug,
                name=name,
                description=description,
                icon_name=icon,
                sort_order=sort_order,
                is_active=True,
            ))
    for slug, title, description, period, metric, target, xp in CHALLENGES:
        existing = db.get(ChallengeDefinition, slug)
        if existing is None:
            db.add(ChallengeDefinition(
                slug=slug,
                title=title,
                description=description,
                period=period,
                metric=metric,
                target_count=target,
                xp_reward=xp,
                is_active=True,
            ))
    db.commit()


def ensure_profile(db: Session, user: User) -> GamificationProfile:
    profile = db.get(GamificationProfile, user.id)
    if profile is None:
        profile = GamificationProfile(user_id=user.id)
        db.add(profile)
        db.flush()
    return profile


def award_xp(
    db: Session,
    user: User,
    source_type: str,
    source_key: str,
    xp: int,
    description: str,
) -> bool:
    if xp <= 0:
        raise ValueError("XP rewards must be positive.")
    db.flush()
    existing = db.scalar(
        select(XPTransaction).where(
            XPTransaction.user_id == user.id,
            XPTransaction.source_type == source_type,
            XPTransaction.source_key == source_key,
        )
    )
    if existing is not None:
        return False
    profile = ensure_profile(db, user)
    transaction = XPTransaction(
        user_id=user.id,
        xp_delta=xp,
        source_type=source_type,
        source_key=source_key,
        description=description,
    )
    db.add(transaction)
    profile.total_xp += xp
    return True


def record_learning_activity(
    db: Session,
    user: User,
    activity_type: str,
    source_key: str,
    activity_date: date | None = None,
) -> GamificationProfile:
    profile = ensure_profile(db, user)
    today = activity_date or utc_activity_date()

    existing = db.scalar(
        select(LearningActivityDate).where(
            LearningActivityDate.user_id == user.id,
            LearningActivityDate.activity_date == today,
        )
    )
    if existing is None:
        db.add(LearningActivityDate(user_id=user.id, activity_date=today))
        if profile.last_activity_date == today - timedelta(days=1):
            profile.current_streak += 1
        else:
            profile.current_streak = 1
        profile.longest_streak = max(profile.longest_streak, profile.current_streak)
        profile.last_activity_date = today
        if profile.current_streak > 1:
            award_xp(
                db,
                user,
                "streak",
                today.isoformat(),
                XP_REWARDS["streak"],
                f"Maintained a {profile.current_streak}-day learning streak.",
            )
    elif profile.last_activity_date is not None:
        missed_days = (today - profile.last_activity_date).days
        if missed_days > 1:
            profile.current_streak = 0
            profile.last_activity_date = today

    update_challenges(db, user, activity_type, source_key, today)
    update_challenges(db, user, "study_day", today.isoformat(), today)
    evaluate_achievements(db, user)
    return profile


def _period_bounds(period: str, today: date) -> tuple[date, date]:
    if period == "daily":
        return today, today
    monday = today - timedelta(days=today.weekday())
    return monday, monday + timedelta(days=6)


def ensure_challenges(db: Session, user: User, reference_date: date | None = None) -> None:
    today = reference_date or utc_activity_date()
    definitions = db.scalars(
        select(ChallengeDefinition).where(ChallengeDefinition.is_active.is_(True))
    ).all()
    for definition in definitions:
        start, end = _period_bounds(definition.period, today)
        challenge = db.scalar(
            select(StudentChallenge).where(
                StudentChallenge.user_id == user.id,
                StudentChallenge.challenge_slug == definition.slug,
                StudentChallenge.period_start == start,
            )
        )
        if challenge is None:
            db.add(StudentChallenge(
                user_id=user.id,
                challenge_slug=definition.slug,
                period=definition.period,
                period_start=start,
                period_end=end,
                status="active",
                progress_count=0,
                target_count=definition.target_count,
                xp_reward=definition.xp_reward,
                reward_awarded=False,
            ))
    expired = db.scalars(
        select(StudentChallenge).where(
            StudentChallenge.user_id == user.id,
            StudentChallenge.status == "active",
            StudentChallenge.period_end < today,
        )
    ).all()
    for challenge in expired:
        challenge.status = "expired"


def update_challenges(
    db: Session,
    user: User,
    activity_type: str,
    source_key: str,
    today: date,
) -> None:
    ensure_challenges(db, user, reference_date=today)
    db.flush()
    challenges = db.scalars(
        select(StudentChallenge).where(
            StudentChallenge.user_id == user.id,
            StudentChallenge.status == "active",
            StudentChallenge.period_start <= today,
            StudentChallenge.period_end >= today,
        )
    ).all()
    for challenge in challenges:
        definition = db.get(ChallengeDefinition, challenge.challenge_slug)
        if definition is None:
            continue
        qualifies = definition.metric == activity_type
        if activity_type == "study_day":
            qualifies = definition.metric == "study_day"
        if not qualifies:
            continue
        if definition.metric == "study_day":
            study_dates = db.scalars(
                select(LearningActivityDate.activity_date).where(
                    LearningActivityDate.user_id == user.id,
                    LearningActivityDate.activity_date >= challenge.period_start,
                    LearningActivityDate.activity_date <= challenge.period_end,
                )
            ).all()
            challenge.progress_count = len(set(study_dates))
        elif definition.metric in ("lesson_completed", "assessment_completed", "practice_answered"):
            existing_metric = db.scalar(
                select(ChallengeProgress.id).where(
                    ChallengeProgress.user_id == user.id,
                    ChallengeProgress.challenge_id == challenge.id,
                    ChallengeProgress.source_type == activity_type,
                    ChallengeProgress.source_key == source_key,
                )
            )
            if existing_metric is None:
                db.add(ChallengeProgress(
                    user_id=user.id,
                    challenge_id=challenge.id,
                    source_type=activity_type,
                    source_key=source_key,
                ))
                db.flush()
                challenge.progress_count = min(
                    challenge.target_count,
                    challenge.progress_count + 1,
                )
        if challenge.progress_count >= challenge.target_count:
            challenge.status = "completed"
            challenge.completed_at = datetime.now(timezone.utc)
            if not challenge.reward_awarded:
                award_xp(
                    db,
                    user,
                    "challenge",
                    f"{challenge.period}:{challenge.period_start}:{challenge.challenge_slug}",
                    challenge.xp_reward,
                    f"Completed challenge: {challenge.challenge_slug}",
                )
                challenge.reward_awarded = True


def evaluate_achievements(db: Session, user: User) -> list[str]:
    unlocked: list[str] = []
    profile = ensure_profile(db, user)
    completed_lessons = db.scalar(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == user.id,
            LessonProgress.status == "completed",
        )
    ) or 0
    completed_assessments = db.scalar(
        select(func.count(TopicAssessmentAttempt.id)).where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status == "submitted",
            TopicAssessmentAttempt.passed.is_(True),
        )
    ) or 0
    perfect_attempt = db.scalar(
        select(TopicAssessmentAttempt.id).where(
            TopicAssessmentAttempt.user_id == user.id,
            TopicAssessmentAttempt.status == "submitted",
            TopicAssessmentAttempt.score_percent == 100,
        )
    )
    from app.models.adaptive import Lesson
    topic_count = len(set(
        row.topic_slug
        for row in db.execute(
            select(Lesson.topic_slug)
            .join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
            .where(
                LessonProgress.user_id == user.id,
                LessonProgress.status == "completed",
            )
        ).all()
    ))

    conditions = {
        "first_steps": completed_lessons >= 1,
        "quick_learner": completed_lessons >= 5,
        "assessment_starter": completed_assessments >= 1,
        "perfect_score": perfect_attempt is not None,
        "consistent_learner": profile.current_streak >= 7,
        "knowledge_seeker": completed_assessments >= 5,
        "course_explorer": topic_count >= 5,
    }
    for slug, qualifies in conditions.items():
        if not qualifies:
            continue
        existing = db.scalar(
            select(StudentAchievement).where(
                StudentAchievement.user_id == user.id,
                StudentAchievement.achievement_slug == slug,
            )
        )
        if existing is None:
            db.add(StudentAchievement(user_id=user.id, achievement_slug=slug))
            unlocked.append(slug)
    return unlocked


def get_gamification_summary(db: Session, user: User) -> GamificationSummaryRead:
    ensure_profile(db, user)
    ensure_challenges(db, user)
    db.flush()
    profile = db.get(GamificationProfile, user.id)
    assert profile is not None

    achievement_unlocks = {
        row.achievement_slug: row.unlocked_at
        for row in db.scalars(
            select(StudentAchievement).where(StudentAchievement.user_id == user.id)
        ).all()
    }
    achievements = [
        AchievementRead(
            slug=item.slug,
            name=item.name,
            description=item.description,
            icon_name=item.icon_name,
            unlocked=item.slug in achievement_unlocks,
            unlocked_at=achievement_unlocks.get(item.slug),
        )
        for item in db.scalars(
            select(AchievementDefinition)
            .where(AchievementDefinition.is_active.is_(True))
            .order_by(AchievementDefinition.sort_order)
        ).all()
    ]

    today = utc_activity_date()
    challenges = []
    for challenge in db.scalars(
        select(StudentChallenge)
        .where(
            StudentChallenge.user_id == user.id,
            StudentChallenge.period_end >= today,
        )
        .order_by(StudentChallenge.period, StudentChallenge.period_start)
    ).all():
        definition = db.get(ChallengeDefinition, challenge.challenge_slug)
        if definition is None:
            continue
        challenges.append(ChallengeRead(
            slug=challenge.challenge_slug,
            title=definition.title,
            description=definition.description,
            period=challenge.period,
            metric=definition.metric,
            target_count=challenge.target_count,
            progress_count=challenge.progress_count,
            xp_reward=challenge.xp_reward,
            status=challenge.status,
            period_start=challenge.period_start,
            period_end=challenge.period_end,
            completed_at=challenge.completed_at,
        ))

    recent = db.scalars(
        select(XPTransaction)
        .where(XPTransaction.user_id == user.id)
        .order_by(XPTransaction.created_at.desc(), XPTransaction.id.desc())
        .limit(10)
    ).all()
    level = 1 + (profile.total_xp // 500)
    return GamificationSummaryRead(
        profile=GamificationProfileRead(
            total_xp=profile.total_xp,
            current_streak=profile.current_streak,
            longest_streak=profile.longest_streak,
            last_activity_date=profile.last_activity_date,
            level=level,
        ),
        achievements=achievements,
        challenges=challenges,
        recent_xp=[
            XPActivityRead(
                id=item.id,
                xp_delta=item.xp_delta,
                source_type=item.source_type,
                source_key=item.source_key,
                description=item.description,
                created_at=item.created_at,
            )
            for item in recent
        ],
    )


def get_leaderboard(db: Session, user: User, period: str) -> LeaderboardRead:
    if period not in ("weekly", "all_time"):
        raise ValueError("Period must be weekly or all_time.")
    rows = db.execute(
        select(User.id, User.full_name, GamificationProfile.total_xp)
        .join(GamificationProfile, GamificationProfile.user_id == User.id)
        .where(User.role == "student", User.is_active.is_(True))
    ).all()

    if period == "weekly":
        today = utc_activity_date()
        week_start = today - timedelta(days=today.weekday())
        scores: dict[int, int] = {}
        for user_id, _, _ in rows:
            score = db.scalar(
                select(func.coalesce(func.sum(XPTransaction.xp_delta), 0)).where(
                    XPTransaction.user_id == user_id,
                    XPTransaction.created_at >= datetime.combine(
                        week_start,
                        datetime.min.time(),
                        tzinfo=timezone.utc,
                    ),
                )
            ) or 0
            scores[user_id] = int(score)
    else:
        scores = {user_id: int(total_xp) for user_id, _, total_xp in rows}

    ordered = sorted(
        ((user_id, full_name, scores.get(user_id, 0)) for user_id, full_name, _ in rows),
        key=lambda item: (-item[2], item[1].lower(), item[0]),
    )
    entries = []
    previous_score: int | None = None
    rank = 0
    for index, (user_id, full_name, score) in enumerate(ordered, start=1):
        if score != previous_score:
            rank = index
            previous_score = score
        entries.append(LeaderboardEntryRead(
            rank=rank,
            user_id=user_id,
            display_name=full_name,
            total_xp=score,
            is_current_user=user_id == user.id,
        ))
    own = next((entry for entry in entries if entry.user_id == user.id), None)
    return LeaderboardRead(
        period=period,
        entries=entries,
        own_rank=own.rank if own else None,
        own_xp=own.total_xp if own else scores.get(user.id, 0),
    )
