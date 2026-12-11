from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatStatusRead(BaseModel):
    configured: bool
    provider: str
    model: str
    message: str


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=160)
    lesson_slug: str | None = Field(default=None, max_length=120)


class ChatMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: Literal["user", "assistant"]
    content: str
    lesson_context_slug: str | None
    provider: str | None
    model: str | None
    created_at: datetime


class ChatConversationRead(BaseModel):
    id: str
    title: str
    lesson_slug: str | None
    topic_slug: str | None
    created_at: datetime
    updated_at: datetime
    messages: list[ChatMessageRead] = Field(default_factory=list)


class ChatConversationSummaryRead(BaseModel):
    id: str
    title: str
    lesson_slug: str | None
    topic_slug: str | None
    created_at: datetime
    updated_at: datetime
    message_count: int
    last_message: str | None


class ChatMessageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=4000)
    lesson_slug: str | None = Field(default=None, max_length=120)


class ChatSendRead(BaseModel):
    conversation: ChatConversationRead
    user_message: ChatMessageRead
    assistant_message: ChatMessageRead


class ChatFeedbackCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: Literal[-1, 1]
    comment: str | None = Field(default=None, max_length=1000)

