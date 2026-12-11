from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import User, UserProfile
from app.core.security import hash_password


@pytest.fixture
def test_database() -> Generator[sessionmaker, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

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


def registration_payload(email: str = "learner@example.com") -> dict[str, object]:
    return {
        "full_name": "Test Learner",
        "email": email,
        "password": "SecurePass123",
        "confirm_password": "SecurePass123",
        "educational_qualification": "Undergraduate",
        "learning_interests": ["Python", "Data science"],
        "learning_goals": "Build confidence in Python programming.",
    }


def register(client: TestClient, email: str = "learner@example.com"):
    return client.post(
        "/auth/register",
        json=registration_payload(email),
        headers=csrf_headers(client),
    )


def test_register_validation_duplicate_and_password_hashing(
    client: TestClient,
    test_database: sessionmaker,
) -> None:
    headers = csrf_headers(client)
    assert client.post("/auth/register", json=registration_payload()).status_code == 403

    invalid_email = registration_payload("not-an-email")
    assert client.post("/auth/register", json=invalid_email, headers=headers).status_code == 422

    mismatched = registration_payload()
    mismatched["confirm_password"] = "DifferentPass123"
    assert client.post("/auth/register", json=mismatched, headers=headers).status_code == 422

    created = register(client)
    assert created.status_code == 201
    assert created.json()["role"] == "student"
    assert created.json()["profile"]["learning_interests"] == ["Python", "Data science"]
    assert register(client).status_code == 409

    with test_database() as db:
        stored_user = db.scalar(select(User).where(User.email == "learner@example.com"))
        assert stored_user is not None
        assert stored_user.hashed_password != "SecurePass123"
        assert stored_user.hashed_password.startswith("$argon2")
        assert db.scalar(select(UserProfile).where(UserProfile.user_id == stored_user.id)) is not None


def test_login_profile_password_logout_and_student_authorization(
    client: TestClient,
    test_database: sessionmaker,
) -> None:
    assert client.get("/auth/me").status_code == 401
    register(client)

    headers = csrf_headers(client)
    invalid_login = client.post(
        "/auth/login",
        json={"email": "learner@example.com", "password": "wrong", "remember_me": False},
        headers=headers,
    )
    assert invalid_login.status_code == 401

    login = client.post(
        "/auth/login",
        json={"email": "learner@example.com", "password": "SecurePass123", "remember_me": True},
        headers=headers,
    )
    assert login.status_code == 200
    assert client.cookies.get("access_token")
    assert "httponly" in login.headers.get("set-cookie", "").lower()
    assert client.get("/auth/me").json()["email"] == "learner@example.com"
    assert client.get("/auth/profile").status_code == 200
    assert client.get("/auth/admin/summary").status_code == 403

    updated = client.patch(
        "/auth/profile",
        json={
            "full_name": "Updated Learner",
            "learning_interests": ["Python", "Machine learning"],
        },
        headers=csrf_headers(client),
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Updated Learner"
    assert updated.json()["profile"]["learning_interests"] == ["Python", "Machine learning"]

    changed = client.post(
        "/auth/password",
        json={"current_password": "SecurePass123", "new_password": "NewSecure456"},
        headers=csrf_headers(client),
    )
    assert changed.status_code == 204
    assert client.get("/auth/me").status_code == 401

    new_login = client.post(
        "/auth/login",
        json={"email": "learner@example.com", "password": "NewSecure456", "remember_me": False},
        headers=csrf_headers(client),
    )
    assert new_login.status_code == 200
    assert client.get("/auth/me").status_code == 200

    logged_out = client.post("/auth/logout", headers=csrf_headers(client))
    assert logged_out.status_code == 204
    assert client.get("/auth/me").status_code == 401
    with test_database() as db:
        stored_user = db.scalar(select(User).where(User.email == "learner@example.com"))
        assert stored_user is not None
        assert stored_user.hashed_password != "NewSecure456"


def test_admin_role_can_access_admin_endpoint_but_students_cannot(
    client: TestClient,
    test_database: sessionmaker,
) -> None:
    register(client)
    student_login = client.post(
        "/auth/login",
        json={"email": "learner@example.com", "password": "SecurePass123", "remember_me": False},
        headers=csrf_headers(client),
    )
    assert student_login.status_code == 200
    assert client.get("/auth/admin/summary").status_code == 403
    client.post("/auth/logout", headers=csrf_headers(client))

    with test_database() as db:
        admin = User(
            full_name="Test Admin",
            email="admin@example.com",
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

    login = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "AdminSecure123", "remember_me": False},
        headers=csrf_headers(client),
    )
    assert login.status_code == 200
    assert login.json()["role"] == "admin"
    summary = client.get("/auth/admin/summary")
    assert summary.status_code == 200
    assert summary.json()["registered_students"] == 1
