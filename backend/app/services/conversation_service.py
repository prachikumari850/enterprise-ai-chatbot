from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models.conversation import (
    Conversation,
    ConversationMessage,
)

def get_conversation(
    db: Session,
    conversation_id: str,
    tenant_id: int,
):
    return (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.tenant_id == tenant_id,
        )
        .first()
    )


def create_conversation(
    db: Session,
    conversation_id: str,
    tenant_id: int,
    title: str = "New chat",
):
    conversation = Conversation(
        id=conversation_id,
        tenant_id=tenant_id,
        title=title[:200],
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


def save_message(
    db: Session,
    conversation_id: str,
    role: str,
    content: str,
):
    conversation = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id)
        .first()
    )

    if conversation is None:
        raise ValueError("Conversation not found")

    message = ConversationMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
    )

    db.add(message)

    # Automatically title a new conversation using its first user message.
    if role == "user" and conversation.title == "New chat":
        clean_title = " ".join(content.split())

        conversation.title = (
            clean_title[:38].rstrip() + "…"
            if len(clean_title) > 38
            else clean_title or "New chat"
        )

    # Update conversation activity whenever a message is saved.
    conversation.updated_at = func.now()

    db.commit()
    db.refresh(message)
    db.refresh(conversation)

    return message


def get_conversation_history(
    db: Session,
    conversation_id: str,
    limit: int = 50,
):
    messages = (
        db.query(ConversationMessage)
        .filter(
            ConversationMessage.conversation_id == conversation_id
        )
        .order_by(ConversationMessage.created_at.asc(),
                  ConversationMessage.id.asc())
        .limit(limit)
        .all()
    )

    return [
        {
            "role": message.role,
            "content": message.content,
        }
        for message in messages
    ]