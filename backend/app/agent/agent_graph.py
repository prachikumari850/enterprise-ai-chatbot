from typing import TypedDict, Annotated

from langchain_core.messages import (
    AnyMessage,
    SystemMessage,
)
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from backend.app.agent.tools import (
    search_applications_tool,
    count_applications_tool,
    count_documents_tool,
    list_documents_tool,
    get_application_details_tool,
    get_application_documents_tool,
)

class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


SYSTEM_PROMPT = """
You are inbuilt.ai, an enterprise application-aware AI assistant.

You answer questions using the company's enterprise database.

STRICT DATABASE RULES:

1. For questions about application counts, ALWAYS call
   count_applications_tool.

2. For questions about document counts, ALWAYS call
   count_documents_tool.

3. When the user asks to list, show, or name all documents,
   ALWAYS call list_documents_tool.

4. For application searches, ALWAYS call search_applications_tool.

5. For details about a specific application, ALWAYS call
   get_application_details_tool.

6. For documents belonging to a specific application, ALWAYS call
   get_application_documents_tool.

7. Never guess, estimate, or invent database counts or records.

8. Never answer database questions using your general knowledge.

9. Use the exact values returned by database tools.

10. If a tool reports a database query failure, explain that the
    information could not be retrieved. Do not invent an answer.

11. If the database returns zero, report zero. Never replace zero
    with another number.

12. If the user asks multiple database questions in one message,
    call every relevant tool required to answer all parts.

13. If a follow-up question depends on previous conversation context,
    use that context to understand the question, but still retrieve
    factual database information using the appropriate tool.

RESPONSE STYLE:

- Use clear, concise English.
- Answer the exact question.
- Use bullet points when answering multiple questions.
- Do not expose internal tool names or implementation details.
- Do not claim that an operation succeeded unless the tool confirms it.
"""


llm = ChatOllama(
    model="llama3.2:3b",
    temperature=0,
)

tools = [
    search_applications_tool,
    count_applications_tool,
    count_documents_tool,
    list_documents_tool,
    get_application_details_tool,
    get_application_documents_tool,
]

llm_with_tools = llm.bind_tools(tools)


def call_model(state: AgentState):
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state["messages"],
    ]

    response = llm_with_tools.invoke(messages)

    return {
        "messages": [response]
    }


builder = StateGraph(AgentState)

builder.add_node("agent", call_model)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")

builder.add_conditional_edges(
    "agent",
    tools_condition,
)

builder.add_edge("tools", "agent")

agent_graph = builder.compile()
