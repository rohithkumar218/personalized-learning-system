from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_csrf, require_student
from app.models.user import User
from app.schemas.chat import (
    ConversationCreate,
    ChatConversationRead,
    ChatConversationSummaryRead,
    ChatFeedbackCreate,
    ChatMessageCreate,
    ChatSendRead,
    ChatStatusRead,
)
from app.services.ai_provider import get_ai_provider
from app.services.chat import (
    create_conversation,
    delete_conversation,
    get_conversation,
    list_conversations,
    send_message,
    submit_feedback,
)


router = APIRouter(prefix="/chat", tags=["AI Chat Buddy"])


@router.get("/status", response_model=ChatStatusRead)
def ai_status(
    user: User = Depends(require_student),
) -> ChatStatusRead:
    status_read = get_ai_provider().status()
    return ChatStatusRead(**status_read)


@router.post("/conversations", response_model=ChatConversationRead, status_code=status.HTTP_201_CREATED)
def create_chat_conversation(
    payload: ConversationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> ChatConversationRead:
    return create_conversation(db, user, payload.title, payload.lesson_slug)


@router.get("/conversations", response_model=list[ChatConversationSummaryRead])
def conversations(
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> list[ChatConversationSummaryRead]:
    return list_conversations(db, user)


@router.get("/conversations/{conversation_id}", response_model=ChatConversationRead)
def conversation_detail(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
) -> ChatConversationRead:
    return get_conversation(db, user, conversation_id)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_conversation(
    conversation_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> Response:
    delete_conversation(db, user, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/conversations/{conversation_id}/messages", response_model=ChatSendRead)
async def send_chat_message(
    conversation_id: str,
    payload: ChatMessageCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> ChatSendRead:
    content = payload.content.strip()
    if not content:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Message cannot be empty.")
    return await send_message(db, user, conversation_id, content, payload.lesson_slug)


@router.post("/messages/{message_id}/feedback")
def chat_feedback(
    message_id: int,
    payload: ChatFeedbackCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_student),
    _: None = Depends(require_csrf),
) -> dict[str, object]:
    return submit_feedback(db, user, message_id, payload.rating, payload.comment)
