from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import Course, LearningTopic, Lesson
from app.models.learning import course_topics


def _ensure_extra_topics(db: Session) -> None:
    extra_topics = [
        (
            "html-and-semantic-markup",
            "HTML & Semantic Markup",
            "Document structure, semantic elements, forms, tables, and accessibility fundamentals.",
            101,
        ),
        (
            "css-layouts-and-styling",
            "CSS Layouts & Styling",
            "Selectors, specificity, box model, Flexbox, CSS Grid, and responsive design.",
            102,
        ),
        (
            "javascript-essentials",
            "JavaScript Essentials",
            "Variables, functions, DOM events, arrays/objects, and asynchronous programming.",
            103,
        ),
        (
            "java-programming-core",
            "Java Programming Core",
            "Strong typing, classes, interfaces, collections, streams, and exception handling.",
            104,
        ),
        (
            "c-and-cpp-systems",
            "C & C++ Systems",
            "Pointers, memory management, structs/classes, and standard library containers.",
            105,
        ),
        (
            "databases-and-sql",
            "Databases & SQL",
            "Relational modeling, queries, joins, indexing, and transactions.",
            106,
        ),
        (
            "developer-tools-and-cloud",
            "Developer Tools & Cloud",
            "Git workflows, Linux shell, containers, REST APIs, and testing practices.",
            107,
        ),
    ]
    for slug, name, description, sort_order in extra_topics:
        topic = db.get(LearningTopic, slug)
        if topic is None:
            db.add(
                LearningTopic(
                    slug=slug,
                    name=name,
                    description=description,
                    sort_order=sort_order,
                    is_active=True,
                )
            )
        else:
            topic.name = name
            topic.description = description
            topic.sort_order = sort_order
            topic.is_active = True
    db.flush()


EXTRA_COURSES: list[dict[str, object]] = [
    {
        "slug": "html5-and-accessible-web",
        "title": "HTML5 & Accessible Web",
        "summary": "Build clean, semantic HTML5 pages with accessible forms, tables, media elements, and SEO-friendly structure.",
        "level_range": "Beginner",
        "estimated_minutes": 90,
        "topic_slugs": ["html-and-semantic-markup"],
    },
    {
        "slug": "css3-flexbox-and-grid",
        "title": "CSS3, Flexbox & Grid",
        "summary": "Style modern responsive interfaces using CSS selectors, cascade rules, Flexbox, Grid, and fluid typography.",
        "level_range": "Beginner to intermediate",
        "estimated_minutes": 110,
        "topic_slugs": ["css-layouts-and-styling", "html-and-semantic-markup"],
    },
    {
        "slug": "modern-javascript-es6-plus",
        "title": "Modern JavaScript (ES6+)",
        "summary": "Write clean JavaScript using closures, array methods, modules, promises, async/await, and DOM interactivity.",
        "level_range": "Beginner to intermediate",
        "estimated_minutes": 130,
        "topic_slugs": ["javascript-essentials", "html-and-semantic-markup", "css-layouts-and-styling"],
    },
    {
        "slug": "java-fundamentals-and-oop",
        "title": "Java Fundamentals & OOP",
        "summary": "Learn Java syntax, JVM basics, classes, inheritance, interfaces, packages, and exception handling.",
        "level_range": "Beginner to intermediate",
        "estimated_minutes": 140,
        "topic_slugs": ["java-programming-core"],
    },
    {
        "slug": "java-collections-and-streams",
        "title": "Java Collections & Streams",
        "summary": "Work effectively with Lists, Sets, Maps, generics, lambdas, Optional, and the Stream API in Java.",
        "level_range": "Intermediate",
        "estimated_minutes": 115,
        "topic_slugs": ["java-programming-core"],
    },
    {
        "slug": "typescript-for-web-apps",
        "title": "TypeScript for Web Apps",
        "summary": "Add static types, interfaces, union types, and generics to JavaScript codebases for safer refactoring.",
        "level_range": "Intermediate",
        "estimated_minutes": 105,
        "topic_slugs": ["javascript-essentials"],
    },
    {
        "slug": "react-and-component-ui",
        "title": "React & Component UI",
        "summary": "Build interactive user interfaces with components, props, state, hooks, effects, and client routing.",
        "level_range": "Intermediate",
        "estimated_minutes": 135,
        "topic_slugs": ["javascript-essentials", "html-and-semantic-markup", "css-layouts-and-styling"],
    },
    {
        "slug": "c-programming-foundations",
        "title": "C Programming Foundations",
        "summary": "Understand variables, control flow, arrays, pointers, structs, and file I/O in C.",
        "level_range": "Beginner to intermediate",
        "estimated_minutes": 120,
        "topic_slugs": ["c-and-cpp-systems"],
    },
    {
        "slug": "cpp-and-stl-essentials",
        "title": "C++ & STL Essentials",
        "summary": "Use RAII, references, classes, templates, vectors, maps, and algorithms in modern C++.",
        "level_range": "Intermediate",
        "estimated_minutes": 130,
        "topic_slugs": ["c-and-cpp-systems"],
    },
    {
        "slug": "sql-and-relational-databases",
        "title": "SQL & Relational Databases",
        "summary": "Design normalized schemas and write SELECT, JOIN, GROUP BY, subquery, and index queries in SQL.",
        "level_range": "Beginner to intermediate",
        "estimated_minutes": 105,
        "topic_slugs": ["databases-and-sql"],
    },
    {
        "slug": "git-and-github-workflows",
        "title": "Git & GitHub Workflows",
        "summary": "Track changes with commits, branches, merges, rebases, pull requests, and clean collaboration habits.",
        "level_range": "Beginner",
        "estimated_minutes": 75,
        "topic_slugs": ["developer-tools-and-cloud"],
    },
    {
        "slug": "linux-command-line-basics",
        "title": "Linux Command Line Basics",
        "summary": "Navigate filesystems, manage permissions, pipe text streams, and automate tasks in the shell.",
        "level_range": "Beginner",
        "estimated_minutes": 85,
        "topic_slugs": ["developer-tools-and-cloud"],
    },
    {
        "slug": "docker-and-container-basics",
        "title": "Docker & Container Basics",
        "summary": "Package applications with Dockerfiles, manage images and volumes, and run multi-service stacks locally.",
        "level_range": "Intermediate",
        "estimated_minutes": 100,
        "topic_slugs": ["developer-tools-and-cloud"],
    },
    {
        "slug": "restful-apis-and-http",
        "title": "RESTful APIs & HTTP",
        "summary": "Design resource endpoints, status codes, JSON contracts, authentication headers, and error responses.",
        "level_range": "Intermediate",
        "estimated_minutes": 100,
        "topic_slugs": ["developer-tools-and-cloud", "databases-and-sql"],
    },
    {
        "slug": "data-structures-in-practice",
        "title": "Data Structures in Practice",
        "summary": "Apply stacks, queues, hash maps, trees, and graphs to solve everyday algorithmic problems.",
        "level_range": "Intermediate",
        "estimated_minutes": 130,
        "topic_slugs": ["basic-data-structures", "java-programming-core", "javascript-essentials"],
    },
    {
        "slug": "algorithms-and-complexity",
        "title": "Algorithms & Complexity",
        "summary": "Analyze Big-O runtime and memory while practicing recursion, searching, sorting, and dynamic ideas.",
        "level_range": "Intermediate to advanced",
        "estimated_minutes": 125,
        "topic_slugs": ["programming-fundamentals", "loops", "functions"],
    },
    {
        "slug": "software-testing-and-qa",
        "title": "Software Testing & QA",
        "summary": "Write unit, integration, and API tests, verify edge cases, and catch regressions before release.",
        "level_range": "Beginner to intermediate",
        "estimated_minutes": 90,
        "topic_slugs": ["developer-tools-and-cloud", "functions"],
    },
    {
        "slug": "responsive-ui-design-systems",
        "title": "Responsive UI & Design Systems",
        "summary": "Build consistent spacing, color tokens, accessible components, and mobile-first layouts across screens.",
        "level_range": "Intermediate",
        "estimated_minutes": 95,
        "topic_slugs": ["css-layouts-and-styling", "html-and-semantic-markup"],
    },
    {
        "slug": "nodejs-and-backend-basics",
        "title": "Node.js & Backend Basics",
        "summary": "Build server-side routes, middleware, environment configuration, and database access with JavaScript.",
        "level_range": "Intermediate",
        "estimated_minutes": 115,
        "topic_slugs": ["javascript-essentials", "databases-and-sql", "developer-tools-and-cloud"],
    },
    {
        "slug": "spring-boot-and-java-apis",
        "title": "Spring Boot & Java APIs",
        "summary": "Structure layered Java web services, dependency injection, validation, and REST controllers.",
        "level_range": "Intermediate to advanced",
        "estimated_minutes": 135,
        "topic_slugs": ["java-programming-core", "databases-and-sql", "developer-tools-and-cloud"],
    },
    {
        "slug": "web-security-fundamentals",
        "title": "Web Security Fundamentals",
        "summary": "Protect web apps against XSS, CSRF, injection, broken auth, and unsafe configuration defaults.",
        "level_range": "Intermediate",
        "estimated_minutes": 100,
        "topic_slugs": ["html-and-semantic-markup", "javascript-essentials", "developer-tools-and-cloud"],
    },
    {
        "slug": "object-oriented-design-patterns",
        "title": "Object-Oriented Design Patterns",
        "summary": "Apply factory, strategy, observer, and repository patterns to keep multi-module code adaptable.",
        "level_range": "Intermediate to advanced",
        "estimated_minutes": 120,
        "topic_slugs": ["object-oriented-programming", "java-programming-core", "cpp-and-stl-essentials"],
    },
]


def seed_additional_courses(db: Session) -> None:
    try:
        _ensure_extra_topics(db)
        lessons_by_topic: dict[str, list[Lesson]] = {}
        for lesson in db.scalars(
            select(Lesson).where(Lesson.is_active.is_(True)).order_by(Lesson.topic_slug, Lesson.sequence)
        ).all():
            lessons_by_topic.setdefault(lesson.topic_slug, []).append(lesson)

        for item in EXTRA_COURSES:
            slug = str(item["slug"])
            topic_slugs = [str(t) for t in item["topic_slugs"] if db.get(LearningTopic, str(t)) is not None]
            linked_lesson_minutes = sum(
                lesson.estimated_minutes
                for t_slug in dict.fromkeys(topic_slugs)
                for lesson in lessons_by_topic.get(t_slug, [])
            )
            estimated_minutes = linked_lesson_minutes if linked_lesson_minutes > 0 else int(item["estimated_minutes"])

            course = db.scalar(select(Course).where(Course.slug == slug))
            fields = {
                "title": str(item["title"]),
                "summary": str(item["summary"]),
                "level_range": str(item["level_range"]),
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
                db.execute(select(course_topics.c.topic_slug).where(course_topics.c.course_id == course.id)).scalars()
            )
            for t_slug in dict.fromkeys(topic_slugs):
                if t_slug not in existing_links:
                    db.execute(course_topics.insert().values(course_id=course.id, topic_slug=t_slug))
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
