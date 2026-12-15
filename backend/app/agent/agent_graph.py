from typing import TypedDict, Annotated

from langchain_core.messages import AnyMessage, HumanMessage
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from backend.app.agent.tools import count_applications_tool, search_applications_tool


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


llm = ChatOllama(
    model="llama3.2:3b",
    temperature=0
)

from backend.app.agent.tools import (
    search_applications_tool,
    count_applications_tool,
    get_application_details_tool,
    get_application_documents_tool
)

tools = [
    search_applications_tool,
    count_applications_tool,
    get_application_details_tool,
    get_application_documents_tool
]

llm_with_tools = llm.bind_tools(tools)


def call_model(state: AgentState):
    response = llm_with_tools.invoke(state["messages"])

    return {
        "messages": [response]
    }


builder = StateGraph(AgentState)

builder.add_node("agent", call_model)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "agent")

builder.add_conditional_edges(
    "agent",
    tools_condition
)

builder.add_edge("tools", "agent")

agent_graph = builder.compile()