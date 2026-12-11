from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.data.industry_catalog import CATALOG_CATEGORIES, LEARNING_PATHS
from app.models import Course, LearningTopic
from app.models.learning import course_topics


def seed_industry_catalog(db: Session) -> None:
    try:
        active_topics = {
            topic.slug: topic
            for topic in db.scalars(select(LearningTopic).where(LearningTopic.is_active.is_(True))).all()
        }
        fallback_topic = next(iter(active_topics.keys()), None)
        if fallback_topic is None:
            return

        for category, courses in CATALOG_CATEGORIES.items():
            for slug, title, level_range, topic_slugs, estimated_minutes in courses:
                valid_topics = [t for t in dict.fromkeys(topic_slugs) if t in active_topics]
                if not valid_topics:
                    valid_topics = [fallback_topic]

                summary = (
                    f"{title} ({category}) — Practical, beginner-friendly lessons covering core concepts, "
                    "working examples, common pitfalls, and hands-on exercises."
                )
                course = db.scalar(select(Course).where(Course.slug == slug))
                fields = {
                    "title": title,
                    "summary": summary,
                    "level_range": level_range,
                    "estimated_minutes": estimated_minutes,
                    "is_active": True,
                }
                if course is None:
                    course = Course(slug=slug, **fields)
                    db.add(course)
                    db.flush()
                else:
                    for key, value in fields.items():
                        setattr(course, key, value)

                existing_links = set(
                    db.execute(
                        select(course_topics.c.topic_slug).where(course_topics.c.course_id == course.id)
                    ).scalars()
                )
                for t_slug in valid_topics:
                    if t_slug not in existing_links:
                        db.execute(
                            course_topics.insert().values(course_id=course.id, topic_slug=t_slug)
                        )
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def get_industry_catalog_metadata(db: Session) -> dict[str, object]:
    active_courses = db.scalars(
        select(Course).where(Course.is_active.is_(True)).order_by(Course.title)
    ).all()
    course_by_slug = {course.slug: course for course in active_courses}

    categories: list[dict[str, object]] = []
    for category_name, entries in CATALOG_CATEGORIES.items():
        matched_slugs = [slug for slug, *_ in entries if slug in course_by_slug]
        categories.append({
            "name": category_name,
            "course_count": len(matched_slugs),
            "course_slugs": matched_slugs,
        })

    paths: list[dict[str, object]] = []
    for path_spec in LEARNING_PATHS:
        paths.append({
            "slug": path_spec["slug"],
            "title": path_spec["title"],
            "category": path_spec.get("category", "Learning Path"),
            "summary": path_spec["summary"],
            "course_slugs": list(path_spec["course_slugs"]),
            "projects": list(path_spec["projects"]),
            "outcomes": list(path_spec["outcomes"]),
        })

    return {
        "total_active_courses": len(active_courses),
        "categories": categories,
        "learning_paths": paths,
    }
