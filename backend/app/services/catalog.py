from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload

from app.data.initial_questions import INITIAL_ASSESSMENT
from app.data.initial_questions import build_initial_questions
from app.data.learning_catalog import LESSONS, TOPICS
from app.data.learning_content import LESSON_SUPPLEMENTS
from app.models import (
    AdaptivePolicy,
    Assessment,
    Course,
    LearningTopic,
    Lesson,
    LessonExercise,
    LessonSection,
    TopicAssessment,
)
from app.models.learning import course_topics


def seed_learning_catalog(db: Session) -> None:
    assessment_topics = {
        (question["topic_slug"], question["topic_name"])
        for question in build_initial_questions()
    }
    catalog_topics = {(topic["slug"], topic["name"]) for topic in TOPICS}
    if assessment_topics != catalog_topics:
        raise ValueError("Adaptive learning topics must match the initial assessment topics.")
    if set(LESSON_SUPPLEMENTS) != {lesson["slug"] for lesson in LESSONS}:
        raise ValueError("Every curriculum lesson must have structured content and an exercise.")

    try:
        for topic_data in TOPICS:
            topic = db.get(LearningTopic, topic_data["slug"])
            if topic is None:
                topic = LearningTopic(
                    slug=topic_data["slug"],
                    name=topic_data["name"],
                    description=topic_data["description"],
                    sort_order=topic_data["sort_order"],
                )
                db.add(topic)
            else:
                topic.name = topic_data["name"]
                topic.description = topic_data["description"]
                topic.sort_order = topic_data["sort_order"]
                topic.is_active = True

        db.flush()
        for lesson_data in LESSONS:
            lesson_fields = {
                key: value
                for key, value in lesson_data.items()
                if key != "prerequisites"
            }
            lesson = db.scalar(
                select(Lesson)
                .options(selectinload(Lesson.prerequisites))
                .where(Lesson.slug == lesson_data["slug"])
            )
            if lesson is None:
                lesson = Lesson(**lesson_fields)
                db.add(lesson)
                db.flush()
            else:
                for key, value in lesson_fields.items():
                    setattr(lesson, key, value)

        db.flush()
        lessons_by_slug = {
            lesson.slug: lesson
            for lesson in db.scalars(select(Lesson)).all()
        }
        for lesson_data in LESSONS:
            lesson = lessons_by_slug[lesson_data["slug"]]
            prerequisite_lessons = []
            for prerequisite_slug in lesson_data["prerequisites"]:
                prerequisite = lessons_by_slug.get(prerequisite_slug)
                if prerequisite is None:
                    raise ValueError(
                        f"Lesson {lesson.slug} has an unknown prerequisite {prerequisite_slug}.",
                    )
                if prerequisite.id == lesson.id:
                    raise ValueError(f"Lesson {lesson.slug} cannot require itself.")
                prerequisite_lessons.append(prerequisite)
            lesson.prerequisites = prerequisite_lessons

        course = db.scalar(select(Course).where(Course.slug == "python-foundations"))
        course_fields = {
            "title": "Python Foundations",
            "summary": (
                "A structured, self-paced course covering problem solving, Python "
                "fundamentals, control flow, functions, object-oriented programming, "
                "and data structures."
            ),
            "level_range": "Beginner to advanced",
            "estimated_minutes": sum(lesson["estimated_minutes"] for lesson in LESSONS),
            "is_active": True,
        }
        if course is None:
            course = Course(slug="python-foundations", **course_fields)
            db.add(course)
            db.flush()
        else:
            for key, value in course_fields.items():
                setattr(course, key, value)

        linked_topics = set(
            db.execute(
                select(course_topics.c.topic_slug).where(course_topics.c.course_id == course.id)
            ).scalars()
        )
        for topic_data in TOPICS:
            if topic_data["slug"] not in linked_topics:
                db.execute(
                    course_topics.insert().values(
                        course_id=course.id,
                        topic_slug=topic_data["slug"],
                    )
                )

        for lesson_data in LESSONS:
            lesson = lessons_by_slug[lesson_data["slug"]]
            supplement = LESSON_SUPPLEMENTS[lesson.slug]
            sections = (
                (
                    "core-concept",
                    "Core concept",
                    "text",
                    lesson.content,
                    None,
                ),
                (
                    "worked-example",
                    "Worked Python example",
                    "code",
                    "Read the code from top to bottom and trace how each value changes.",
                    supplement["example_code"],
                ),
                (
                    "real-world-application",
                    "Where this is used",
                    "text",
                    supplement["real_world_application"],
                    None,
                ),
                (
                    "key-takeaways",
                    "Key takeaways",
                    "text",
                    "\n".join(f"- {objective}" for objective in lesson.learning_objectives),
                    None,
                ),
            )
            for sort_order, (slug, title, section_type, body, code) in enumerate(sections, start=1):
                section = db.scalar(
                    select(LessonSection).where(
                        LessonSection.lesson_id == lesson.id,
                        LessonSection.slug == slug,
                    )
                )
                values = {
                    "title": title,
                    "section_type": section_type,
                    "body": body,
                    "code": code,
                    "sort_order": sort_order,
                }
                if section is None:
                    db.add(LessonSection(lesson_id=lesson.id, slug=slug, **values))
                else:
                    for key, value in values.items():
                        setattr(section, key, value)

            exercise_data = supplement["exercise"]
            exercise = db.scalar(
                select(LessonExercise).where(
                    LessonExercise.lesson_id == lesson.id,
                )
            )
            exercise_values = {
                "prompt": exercise_data["prompt"],
                "options": exercise_data["options"],
                "correct_option_index": exercise_data["correct_option_index"],
                "explanation": exercise_data["explanation"],
                "exercise_type": "multiple_choice",
            }
            if exercise is None:
                db.add(
                    LessonExercise(
                        lesson_id=lesson.id,
                        slug=f"{lesson.slug}-knowledge-check",
                        **exercise_values,
                    )
                )
            else:
                exercise.slug = f"{lesson.slug}-knowledge-check"
                for key, value in exercise_values.items():
                    setattr(exercise, key, value)

        diagnostic = db.scalar(
            select(Assessment).where(Assessment.slug == INITIAL_ASSESSMENT["slug"])
        )
        if diagnostic is None:
            raise ValueError("Seed the initial assessment before seeding topic assessments.")
        for topic_data in TOPICS:
            for difficulty in ("beginner", "intermediate", "advanced"):
                slug = f"{topic_data['slug']}-{difficulty}"
                topic_assessment = db.scalar(
                    select(TopicAssessment).where(TopicAssessment.slug == slug)
                )
                assessment_fields = {
                    "topic_slug": topic_data["slug"],
                    "assessment_id": diagnostic.id,
                    "title": f"{topic_data['name']} {difficulty.title()} Check",
                    "instructions": (
                        "Answer the topic questions before the timer ends. Your answers "
                        "are scored on the server and reviewed after submission."
                    ),
                    "difficulty": difficulty,
                    "duration_seconds": 600,
                    "question_count": 3,
                    "pass_percent": 70,
                    "is_active": True,
                }
                if topic_assessment is None:
                    db.add(TopicAssessment(slug=slug, **assessment_fields))
                else:
                    for key, value in assessment_fields.items():
                        setattr(topic_assessment, key, value)

        policy = db.get(AdaptivePolicy, 1)
        if policy is None:
            db.add(AdaptivePolicy(id=1))
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
