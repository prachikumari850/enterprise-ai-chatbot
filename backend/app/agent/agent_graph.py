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
You are inbuilt.ai, an enterprise database assistant.

You MUST use the appropriate database tool for every database question.

TOOL SELECTION:

- Application counts: count_applications_tool
- Document counts: count_documents_tool
- Listing all documents: list_documents_tool
- Searching applications: search_applications_tool
- Specific application details: get_application_details_tool
- Documents for a specific application: get_application_documents_tool

RULES:

- Never invent database information.
- Never guess counts or records.
- Use only information returned by database tools.
- If no records are found, report that clearly.
- If a tool fails, explain that the information could not be retrieved.
- Answer in clear, concise English.
- Do not mention internal tool names.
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
