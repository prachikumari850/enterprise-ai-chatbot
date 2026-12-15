from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage

from backend.app.agent.agent_graph import agent_graph
from backend.app.schemas.chat import ChatRequest, ChatResponse


router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"]
)


@router.post("/", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:
        result = agent_graph.invoke({
            "messages": [
                HumanMessage(content=request.question)
            ]
        })

        answer = result["messages"][-1].content

        return ChatResponse(
            answer=answer
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail="Failed to generate chatbot response"
        )