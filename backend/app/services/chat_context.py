from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Course,
    LearnerProficiency,
    Lesson,
    LessonProgress,
    LearningTopic,
)
from app.models.learning import LessonSection
from app.models.user import User
from app.services.adaptive import get_current_learning_path


def get_student_chat_context(
    db: Session,
    user: User,
    lesson_slug: str | None = None,
) -> dict[str, object]:
    overall_level = "Not assessed"
    path_items: list[object] = []
    try:
        path = get_current_learning_path(db, user)
        overall_level = path.overall_proficiency_level
        path_items = [
            {
                "lesson": item.title,
                "topic": item.topic_name,
                "status": item.status,
                "reason": item.recommendation_reason,
            }
            for item in path.items
        ]
    except HTTPException:
        path = None

    topic_rows = db.scalars(
        select(LearnerProficiency).where(LearnerProficiency.user_id == user.id)
    ).all()
    topic_by_slug = {row.topic_slug: row for row in topic_rows}
    topic_names = {
        topic.slug: topic.name
        for topic in db.scalars(select(LearningTopic).where(LearningTopic.is_active.is_(True))).all()
    }
    topics = [
        {
            "topic": topic_names.get(slug, slug),
            "score_percent": str(row.score_percent) if row.score_percent is not None else None,
            "classification": row.classification,
            "recommended_difficulty": row.recommended_difficulty,
            "needs_revision": row.needs_revision,
            "ready_for_advancement": row.ready_for_advancement,
        }
        for slug, row in topic_by_slug.items()
    ]
    strong_topics = [item["topic"] for item in topics if item["classification"] == "strong"]
    weak_topics = [
        item["topic"]
        for item in topics
        if item["classification"] in ("needs_improvement", "developing")
    ]

    course = db.scalar(select(Course).where(Course.is_active.is_(True)).order_by(Course.id))
    recent_progress = [
        {
            "lesson": lesson.title,
            "topic": lesson.topic.name,
            "status": progress.status,
        }
        for progress, lesson in db.execute(
            select(LessonProgress, Lesson)
            .join(Lesson, Lesson.id == LessonProgress.lesson_id)
            .where(LessonProgress.user_id == user.id)
            .order_by(LessonProgress.updated_at.desc())
            .limit(8)
        ).all()
    ]

    lesson_context: dict[str, object] | None = None
    if lesson_slug:
        lesson = db.scalar(select(Lesson).where(Lesson.slug == lesson_slug, Lesson.is_active.is_(True)))
        if lesson is not None:
            lesson_context = {
                "lesson_slug": lesson.slug,
                "lesson_title": lesson.title,
                "topic_slug": lesson.topic_slug,
                "topic_name": lesson.topic.name,
                "summary": lesson.summary,
                "learning_objectives": lesson.learning_objectives,
                "practice_exercises": lesson.practice_exercises,
                "assessment_recommendation": lesson.assessment_recommendation,
                "sections": [],
            }
            lesson_context["sections"] = [
                {
                    "title": section.title,
                    "body": section.body,
                    "code": section.code,
                }
                for section in db.scalars(
                    select(LessonSection)
                    .where(LessonSection.lesson_id == lesson.id)
                    .order_by(LessonSection.sort_order)
                ).all()
            ]

    return {
        "student_overall_level": overall_level,
        "course": (
            {
                "slug": course.slug,
                "title": course.title,
                "summary": course.summary,
            }
            if course is not None
            else None
        ),
        "topic_proficiency": topics,
        "strong_topics": strong_topics,
        "weak_topics": weak_topics,
        "learning_path": path_items,
        "recent_lesson_progress": recent_progress,
        "lesson": lesson_context,
    }
