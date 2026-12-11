from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models import (
    AssessmentQuestion,
    AssessmentResult,
    Course,
    Lesson,
    User,
    UserProfile,
)
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog
from app.services.extra_courses import seed_additional_courses
@pytest.fixture
def admin_database() -> Generator[sessionmaker, None, None]:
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
        seed_additional_courses(db)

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
def admin_client(admin_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_student(client: TestClient, email: str) -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "full_name": "Admin Test Student",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Test administration.",
        },
    ).status_code == 201
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    ).status_code == 200
    return {"X-CSRF-Token": csrf}


def create_admin(db, email: str) -> User:
    admin = User(
        full_name="Platform Administrator",
        email=email,
        hashed_password=hash_password("SecurePass123"),
        role="admin",
        profile=UserProfile(
            educational_qualification="Administrator",
            learning_interests=[],
            learning_goals="Manage the platform.",
        ),
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin


def login_existing(client: TestClient, email: str) -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    assert client.post(
        "/auth/login",
        headers={"X-CSRF-Token": csrf},
        json={"email": email, "password": "SecurePass123", "remember_me": False},
    ).status_code == 200
    return {"X-CSRF-Token": csrf}
def test_student_cannot_access_admin_routes(
    admin_client: TestClient,
) -> None:
    student_csrf = register_student(admin_client, "admin-denied@example.com")
    assert admin_client.get("/admin/overview").status_code == 403
    assert admin_client.get("/admin/students").status_code == 403
    assert admin_client.post(
        "/admin/courses",
        headers=student_csrf,
        json={
            "slug": "blocked-course",
            "title": "Blocked Course",
            "summary": "Student should not be able to create courses.",
            "level_range": "Beginner",
            "estimated_minutes": 45,
            "topic_slugs": [],
        },
    ).status_code == 403
    assert admin_client.patch(
        "/admin/courses/1",
        headers=student_csrf,
        json={"is_active": False},
    ).status_code == 403
    assert admin_client.post(
        "/admin/lessons",
        headers=student_csrf,
        json={
            "slug": "blocked-lesson",
            "topic_slug": "programming-fundamentals",
            "title": "Blocked Lesson",
            "summary": "Student cannot create lessons.",
            "content": "Lesson content here for testing.",
            "difficulty": "beginner",
            "sequence": 99,
            "estimated_minutes": 10,
        },
    ).status_code == 403
    assert admin_client.post(
        "/admin/questions",
        headers=student_csrf,
        json={
            "topic_slug": "programming-fundamentals",
            "topic_name": "Programming fundamentals",
            "question_text": "Blocked question test?",
            "options": ["Option A", "Option B"],
            "correct_option_index": 0,
            "difficulty": "easy",
            "marks": 1,
            "explanation": "Explanation text.",
        },
    ).status_code == 403
    assert admin_client.get("/admin/audit").status_code == 403
def test_admin_course_lesson_and_question_crud_and_security(
    admin_client: TestClient,
    admin_database: sessionmaker,
) -> None:
    with admin_database() as db:
        create_admin(db, "admin-crud@example.com")
    admin_csrf = login_existing(admin_client, "admin-crud@example.com")

    created_course = admin_client.post(
        "/admin/courses",
        headers=admin_csrf,
        json={
            "slug": "java-foundations-test",
            "title": "Java Foundations Test",
            "summary": "Core Java classes, interfaces, and collections for testing.",
            "level_range": "Beginner to intermediate",
            "estimated_minutes": 90,
            "is_active": True,
            "topic_slugs": ["java-programming-core"],
        },
    )
    assert created_course.status_code == 201
    course_id = created_course.json()["id"]

    updated_course = admin_client.patch(
        f"/admin/courses/{course_id}",
        headers=admin_csrf,
        json={"title": "Java Foundations Updated", "is_active": False},
    )
    assert updated_course.status_code == 200
    assert updated_course.json()["title"] == "Java Foundations Updated"
    assert updated_course.json()["is_active"] is False

    created_lesson = admin_client.post(
        "/admin/lessons",
        headers=admin_csrf,
        json={
            "slug": "java-oop-intro-test",
            "topic_slug": "java-programming-core",
            "title": "Java OOP Intro",
            "summary": "Classes and objects in Java.",
            "content": "Classes define blueprints for objects in Java.",
            "difficulty": "beginner",
            "sequence": 50,
            "estimated_minutes": 20,
            "learning_objectives": ["Define a class", "Instantiate an object"],
            "practice_exercises": ["Create a Student class"],
            "assessment_recommendation": "Practice class design.",
            "is_active": True,
        },
    )
    assert created_lesson.status_code == 201
    lesson_id = created_lesson.json()["id"]

    updated_lesson = admin_client.patch(
        f"/admin/lessons/{lesson_id}",
        headers=admin_csrf,
        json={"title": "Java OOP Intro Edited", "estimated_minutes": 25},
    )
    assert updated_lesson.status_code == 200
    assert updated_lesson.json()["title"] == "Java OOP Intro Edited"
    assert updated_lesson.json()["estimated_minutes"] == 25

    created_q = admin_client.post(
        "/admin/questions",
        headers=admin_csrf,
        json={
            "topic_slug": "java-programming-core",
            "topic_name": "Java Programming Core",
            "question_text": "Which keyword defines a subclass in Java?",
            "options": ["extends", "implements", "inherits", "derives"],
            "correct_option_index": 0,
            "difficulty": "easy",
            "marks": 2,
            "explanation": "In Java, classes use extends to inherit from a superclass.",
            "is_active": True,
        },
    )
    assert created_q.status_code == 201
    q_id = created_q.json()["id"]

    bad_q_update = admin_client.patch(
        f"/admin/questions/{q_id}",
        headers=admin_csrf,
        json={"options": ["A", "B"], "correct_option_index": 3},
    )
    assert bad_q_update.status_code == 422

    good_q_update = admin_client.patch(
        f"/admin/questions/{q_id}",
        headers=admin_csrf,
        json={"difficulty": "medium", "marks": 3, "is_active": False},
    )
    assert good_q_update.status_code == 200
    assert good_q_update.json()["difficulty"] == "medium"
    assert good_q_update.json()["is_active"] is False

    # Verify student diagnostic session does not leak correct_option_index or explanation
    admin_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": admin_client.get("/auth/csrf").json()["csrf_token"]},
    )
    student_csrf = register_student(admin_client, "student-q-check@example.com")
    started = admin_client.post("/assessments/initial/start", headers=student_csrf)
    assert started.status_code == 200
    session_id = started.json()["session_id"]
    session_data = admin_client.get(f"/assessments/sessions/{session_id}").json()
    for q in session_data["questions"]:
        assert "correct_option_index" not in q
        assert "explanation" not in q
def test_admin_student_and_internship_drilldown_workflows(
    admin_client: TestClient,
    admin_database: sessionmaker,
) -> None:
    student_csrf = register_student(admin_client, "drilldown-student@example.com")
    # Create an internship opportunity and submit an application as student
    with admin_database() as db:
        from datetime import date, timedelta
        from app.models import InternshipOpportunity

        opp = InternshipOpportunity(
            title="Backend Python Intern",
            company_name="Pathwise Labs",
            description="Work on APIs and data models.",
            required_skills=["Python"],
            preferred_skills=["SQL"],
            eligibility_criteria="Students learning Python.",
            location="Remote",
            work_mode="Remote",
            duration="10 weeks",
            stipend="Paid",
            application_deadline=date.today() + timedelta(days=20),
            application_url="https://example.com/intern",
            status="active",
            is_sample=False,
        )
        db.add(opp)
        db.commit()
        db.refresh(opp)
        opp_id = opp.id

    app_resp = admin_client.post(
        "/career/applications",
        headers=student_csrf,
        json={"opportunity_id": opp_id, "status": "Applied", "notes": "Excited to apply."},
    )
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    # Student cannot access admin drill-downs
    assert admin_client.get("/admin/students/1").status_code == 403
    assert admin_client.get("/admin/students/1/assessments").status_code == 403
    assert admin_client.get("/admin/internships/applications").status_code == 403

    # Log out student and log in as admin
    logout_csrf = admin_client.get("/auth/csrf").json()["csrf_token"]
    admin_client.post("/auth/logout", headers={"X-CSRF-Token": logout_csrf})
    with admin_database() as db:
        create_admin(db, "admin-drilldown@example.com")
    admin_csrf = login_existing(admin_client, "admin-drilldown@example.com")

    students_page = admin_client.get("/admin/students", params={"search": "drilldown-student", "page": 1, "page_size": 10})
    assert students_page.status_code == 200
    assert students_page.json()["total"] == 1
    student_id = students_page.json()["items"][0]["id"]

    detail = admin_client.get(f"/admin/students/{student_id}")
    assert detail.status_code == 200
    assert detail.json()["student"]["email"] == "drilldown-student@example.com"
    assert "total_lessons" in detail.json()
    assert "hashed_password" not in detail.json()["student"]

    assessments = admin_client.get(f"/admin/students/{student_id}/assessments")
    assert assessments.status_code == 200
    assert assessments.json()["diagnostic_results"] == []

    missing_student = admin_client.get("/admin/students/999999")
    assert missing_student.status_code == 404

    apps_list = admin_client.get(
        "/admin/internships/applications",
        params={"search": "Pathwise", "status_filter": "Applied", "page": 1, "page_size": 10},
    )
    assert apps_list.status_code == 200
    assert apps_list.json()["total"] == 1
    assert apps_list.json()["items"][0]["student_email"] == "drilldown-student@example.com"

    invalid_status = admin_client.patch(
        f"/admin/internships/{opp_id}/applications/{app_id}",
        headers=admin_csrf,
        json={"status": "NotAValidStatus"},
    )
    assert invalid_status.status_code == 422

    updated_app = admin_client.patch(
        f"/admin/internships/{opp_id}/applications/{app_id}",
        headers=admin_csrf,
        json={"status": "Interview", "notes": "Shortlisted for technical screen."},
    )
    assert updated_app.status_code == 200
    assert updated_app.json()["status"] == "Interview"
