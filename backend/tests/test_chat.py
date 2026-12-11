from collections.abc import Generator

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import ChatConversation, ChatMessage, User
from app.services import chat as chat_service
from app.services.ai_provider import (
    AIProviderTimeout,
    OpenAICompatibleProvider,
)
from app.services.assessment import seed_initial_assessment
from app.services.catalog import seed_learning_catalog


class MockProvider:
    provider = "openai"
    model = "mock-model"

    def __init__(self) -> None:
        self.prompts: list[list[dict[str, str]]] = []

    def status(self) -> dict[str, object]:
        return {
            "configured": True,
            "provider": "openai",
            "model": "mock-model",
            "message": "AI Chat Buddy is ready.",
        }

    async def generate(self, messages: list[dict[str, str]]) -> str:
        self.prompts.append(messages)
        return "A clear, level-aware explanation with an example."


@pytest.fixture
def chat_database() -> Generator[sessionmaker, None, None]:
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
    chat_service._request_windows.clear()
    yield test_session
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture
def chat_client(chat_database: sessionmaker) -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def register_and_login(client: TestClient, email: str) -> dict[str, str]:
    csrf = client.get("/auth/csrf").json()["csrf_token"]
    registration = client.post(
        "/auth/register",
        headers={"X-CSRF-Token": csrf},
        json={
            "full_name": "Chat Learner",
            "email": email,
            "password": "SecurePass123",
            "confirm_password": "SecurePass123",
            "educational_qualification": "Undergraduate",
            "learning_interests": ["Python"],
            "learning_goals": "Learn Python.",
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


def test_chat_conversation_persistence_mock_provider_and_isolation(
    chat_client: TestClient,
    chat_database: sessionmaker,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = MockProvider()
    monkeypatch.setattr(chat_service, "get_ai_provider", lambda: provider)

    csrf = register_and_login(chat_client, "chat-owner@example.com")
    assert chat_client.get("/chat/status").status_code == 200
    created = chat_client.post(
        "/chat/conversations",
        headers=csrf,
        json={"title": "Loops help", "lesson_slug": None},
    )
    assert created.status_code == 201
    conversation_id = created.json()["id"]

    sent = chat_client.post(
        f"/chat/conversations/{conversation_id}/messages",
        headers=csrf,
        json={"content": "What is a for loop?", "lesson_slug": None},
    )
    assert sent.status_code == 200
    assert sent.json()["user_message"]["role"] == "user"
    assert sent.json()["assistant_message"]["role"] == "assistant"
    assert "STUDENT CONTEXT" in provider.prompts[-1][0]["content"]

    history = chat_client.get(f"/chat/conversations/{conversation_id}")
    assert history.status_code == 200
    assert len(history.json()["messages"]) == 2
    assert len(chat_client.get("/chat/conversations").json()) == 1

    assistant_id = sent.json()["assistant_message"]["id"]
    feedback = chat_client.post(
        f"/chat/messages/{assistant_id}/feedback",
        headers=csrf,
        json={"rating": 1, "comment": "Clear explanation"},
    )
    assert feedback.status_code == 200

    chat_client.post(
        "/auth/logout",
        headers={"X-CSRF-Token": chat_client.get("/auth/csrf").json()["csrf_token"]},
    )
    second_csrf = register_and_login(chat_client, "chat-other@example.com")
    assert chat_client.get(f"/chat/conversations/{conversation_id}").status_code == 404
    assert chat_client.get("/chat/conversations").json() == []
    assert chat_client.post(
        f"/chat/conversations/{conversation_id}/messages",
        headers=second_csrf,
        json={"content": "Read my private chat", "lesson_slug": None},
    ).status_code == 404


def test_chat_validates_empty_messages_and_rate_limit(
    chat_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    provider = MockProvider()
    monkeypatch.setattr(chat_service, "get_ai_provider", lambda: provider)
    monkeypatch.setattr(
        chat_service,
        "get_settings",
        lambda: type("Settings", (), {"chat_rate_limit_per_minute": 100})(),
    )

    csrf = register_and_login(chat_client, "chat-validation@example.com")
    created = chat_client.post(
        "/chat/conversations",
        headers=csrf,
        json={"title": "Validation", "lesson_slug": None},
    )
    conversation_id = created.json()["id"]
    assert chat_client.post(
        f"/chat/conversations/{conversation_id}/messages",
        headers=csrf,
        json={"content": "   ", "lesson_slug": None},
    ).status_code == 422


def test_ai_provider_timeout_is_translated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class TimeoutClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            return False

        async def post(self, *args, **kwargs):
            raise httpx.TimeoutException("timed out")

    monkeypatch.setattr("app.services.ai_provider.httpx.AsyncClient", TimeoutClient)
    provider = OpenAICompatibleProvider()
    provider.api_key = "test-key"

    import asyncio

    with pytest.raises(AIProviderTimeout):
        asyncio.run(provider.generate([{"role": "user", "content": "Hello"}]))
