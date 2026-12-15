from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from backend.app.services.ollama_service import generate_response

# 1. Define the data that flows through the graph
class ChatState(TypedDict):
    question: str
    answer: str

# 2. Create a node that generates the answer
def generate_answer(state: ChatState):
    answer = generate_response(state["question"])

    return {
        "answer": answer
    }

# 3. Build the LangGraph workflow
builder = StateGraph(ChatState)

builder.add_node("generate_answer", generate_answer)

builder.add_edge(START, "generate_answer")
builder.add_edge("generate_answer", END)


# 4. Compile the graph
chat_graph = builder.compile()