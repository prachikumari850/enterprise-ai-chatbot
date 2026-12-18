from typing import Literal
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        min_length=1,
        max_length=10000
    )


class ChatRequest(BaseModel):
    conversation_id: str = Field(
        min_length=1,
        max_length=100
    )

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    history: list[ChatMessage] = Field(
        default_factory=list,
        max_length=50
    )


class ChatResponse(BaseModel):
    answer: str
