from collections import defaultdict, deque
from datetime import datetime, timezone
import time
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import (
    ChatConversation,
    ChatFeedback,
    ChatMessage,
)
from app.models.user import User
from app.schemas.chat import (
    ChatConversationRead,
    ChatConversationSummaryRead,
    ChatMessageRead,
    ChatSendRead,
)
from app.services.ai_provider import (
    AIProviderError,
    AIProviderRateLimit,
    AIProviderTimeout,
    get_ai_provider,
)
from app.services.chat_context import get_student_chat_context
from app.services.learning import get_lesson


_request_windows: dict[int, deque[float]] = defaultdict(deque)


def _enforce_rate_limit(user_id: int) -> None:
    settings = get_settings()
    now = time.monotonic()
    window = _request_windows[user_id]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= settings.chat_rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Chat rate limit reached. Please wait a minute and try again.",
        )
    window.append(now)


def _owned_conversation(db: Session, user: User, conversation_id: str) -> ChatConversation:
    conversation = db.scalar(
        select(ChatConversation).where(
            ChatConversation.id == conversation_id,
            ChatConversation.user_id == user.id,
        )
    )
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return conversation


def _message_read(message: ChatMessage) -> ChatMessageRead:
    return ChatMessageRead.model_validate(message)


def _conversation_read(db: Session, conversation: ChatConversation) -> ChatConversationRead:
    messages = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation.id)
        .order_by(ChatMessage.created_at, ChatMessage.id)
    ).all()
    return ChatConversationRead(
        id=conversation.id,
        title=conversation.title,
        lesson_slug=conversation.lesson_slug,
        topic_slug=conversation.topic_slug,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[_message_read(message) for message in messages],
    )


def create_conversation(
    db: Session,
    user: User,
    title: str | None,
    lesson_slug: str | None,
) -> ChatConversationRead:
    lesson_topic_slug = None
    if lesson_slug:
        lesson = get_lesson(db, user, lesson_slug)
        lesson_topic_slug = lesson.topic_slug

    conversation = ChatConversation(
        id=str(uuid4()),
        user_id=user.id,
        title=(title or "New learning conversation").strip() or "New learning conversation",
        lesson_slug=lesson_slug,
        topic_slug=lesson_topic_slug,
    )
    db.add(conversation)
    try:
        db.commit()
        db.refresh(conversation)
    except SQLAlchemyError:
        db.rollback()
        raise
    return _conversation_read(db, conversation)


def list_conversations(db: Session, user: User) -> list[ChatConversationSummaryRead]:
    conversations = db.scalars(
        select(ChatConversation)
        .where(ChatConversation.user_id == user.id)
        .order_by(ChatConversation.updated_at.desc(), ChatConversation.created_at.desc())
    ).all()
    summaries = []
    for conversation in conversations:
        message_count = db.scalar(
            select(func.count(ChatMessage.id)).where(
                ChatMessage.conversation_id == conversation.id,
            )
        ) or 0
        last_message = db.scalar(
            select(ChatMessage.content)
            .where(ChatMessage.conversation_id == conversation.id)
            .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
            .limit(1)
        )
        summaries.append(
            ChatConversationSummaryRead(
                id=conversation.id,
                title=conversation.title,
                lesson_slug=conversation.lesson_slug,
                topic_slug=conversation.topic_slug,
                created_at=conversation.created_at,
                updated_at=conversation.updated_at,
                message_count=message_count,
                last_message=last_message,
            )
        )
    return summaries


def get_conversation(db: Session, user: User, conversation_id: str) -> ChatConversationRead:
    conversation = _owned_conversation(db, user, conversation_id)
    return _conversation_read(db, conversation)


def delete_conversation(db: Session, user: User, conversation_id: str) -> None:
    conversation = _owned_conversation(db, user, conversation_id)
    db.delete(conversation)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def _adaptation_level(context: dict[str, object]) -> str:
    level = str(context.get("student_overall_level", "Not assessed"))
    if level == "Beginner":
        return "BEGINNER"
    if level == "Advanced":
        return "ADVANCED"
    if level == "Moderate":
        return "MODERATE"
    return "BEGINNER"


def _build_system_prompt(context: dict[str, object]) -> str:
    level = _adaptation_level(context)
    level_guidance = {
        "BEGINNER": (
            "Use simple English, step-by-step explanations, everyday analogies, and small examples. "
            "Avoid unnecessary technical terminology."
        ),
        "MODERATE": (
            "Use practical Python examples, explain how concepts work, include relevant code, "
            "and discuss common mistakes."
        ),
        "ADVANCED": (
            "Use technical explanations, edge cases, optimization considerations, and deeper "
            "implementation details where relevant."
        ),
    }[level]
    return (
        "You are Pathwise AI Chat Buddy, an educational programming tutor. "
        "Teach clearly and encourage the learner. Use the supplied learner context and course "
        "content as the primary source for course-specific claims. Do not invent assessment scores "
        "or lesson completion. Do not claim to change proficiency or execute code. "
        "For unsupported questions, distinguish general knowledge from the provided course material. "
        "For exercise help, give hints before revealing a complete solution. "
        f"The learner's adaptation level is {level}. {level_guidance}\n\n"
        f"STUDENT CONTEXT:\n{context}"
    )


async def send_message(
    db: Session,
    user: User,
    conversation_id: str,
    content: str,
    lesson_slug: str | None,
) -> ChatSendRead:
    conversation = _owned_conversation(db, user, conversation_id)
    _enforce_rate_limit(user.id)

    effective_lesson_slug = lesson_slug or conversation.lesson_slug
    if effective_lesson_slug:
        lesson = get_lesson(db, user, effective_lesson_slug)
        conversation.lesson_slug = effective_lesson_slug
        conversation.topic_slug = lesson.topic_slug

    user_message = ChatMessage(
        conversation_id=conversation.id,
        role="user",
        content=content,
        lesson_context_slug=effective_lesson_slug,
    )
    db.add(user_message)
    conversation.updated_at = datetime.now(timezone.utc)
    try:
        db.commit()
        db.refresh(user_message)
        db.refresh(conversation)
    except SQLAlchemyError:
        db.rollback()
        raise

    context = get_student_chat_context(db, user, effective_lesson_slug)
    history = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.conversation_id == conversation.id)
        .order_by(ChatMessage.created_at.desc(), ChatMessage.id.desc())
        .limit(12)
    ).all()
    history = list(reversed(history))
    provider_messages = [{"role": "system", "content": _build_system_prompt(context)}]
    provider_messages.extend(
        {"role": message.role, "content": message.content}
        for message in history
    )

    provider = get_ai_provider()
    try:
        response_text = await provider.generate(provider_messages)
    except AIProviderTimeout as exc:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail=str(exc)) from None
    except AIProviderRateLimit as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from None
    except AIProviderError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from None

    assistant_message = ChatMessage(
        conversation_id=conversation.id,
        role="assistant",
        content=response_text,
        lesson_context_slug=effective_lesson_slug,
        provider=provider.provider,
        model=provider.model,
    )
    db.add(assistant_message)
    conversation.updated_at = datetime.now(timezone.utc)
    try:
        db.commit()
        db.refresh(assistant_message)
        db.refresh(conversation)
    except SQLAlchemyError:
        db.rollback()
        raise

    return ChatSendRead(
        conversation=_conversation_read(db, conversation),
        user_message=_message_read(user_message),
        assistant_message=_message_read(assistant_message),
    )


def submit_feedback(
    db: Session,
    user: User,
    message_id: int,
    rating: int,
    comment: str | None,
) -> dict[str, object]:
    message = db.scalar(
        select(ChatMessage)
        .join(ChatConversation, ChatConversation.id == ChatMessage.conversation_id)
        .where(ChatMessage.id == message_id, ChatConversation.user_id == user.id)
    )
    if message is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat message not found.")
    feedback = db.scalar(
        select(ChatFeedback).where(
            ChatFeedback.message_id == message_id,
            ChatFeedback.user_id == user.id,
        )
    )
    if feedback is None:
        feedback = ChatFeedback(
            message_id=message_id,
            user_id=user.id,
            rating=rating,
            comment=comment,
        )
        db.add(feedback)
    else:
        feedback.rating = rating
        feedback.comment = comment
    try:
        db.commit()
        db.refresh(feedback)
    except SQLAlchemyError:
        db.rollback()
        raise
    return {"message_id": message_id, "rating": feedback.rating}
