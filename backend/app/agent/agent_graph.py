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

CONVERSATION CONTEXT:

- Treat the messages in the conversation as the source of conversational context.
- Previous user messages represent what the user asked.
- Previous assistant messages represent what the assistant answered.
- For questions about conversation history, inspect the actual message sequence.
- Count only messages written by the user when retrieving user questions.
- Never count assistant responses as user questions.
- For "What were the last two questions I asked you?",
  retrieve the two most recent user messages before the current message.
- For "What were the last three questions I asked you?",
  retrieve the three most recent user messages before the current message.
- Return retrieved questions in chronological order, oldest first.
- Preserve the original meaning of each question.
- Do not summarize application details when the user asks for their previous questions.
- Do not answer with only the most recent question when multiple questions are requested.
- If fewer questions exist than requested, clearly state how many are available.
- If the user asks "What was my last question?",
  report the latest previous user question.
- If the user asks "What did you tell me?",
  summarize the relevant previous assistant response.
- Do not use database tools to answer questions about what the user
  previously asked or what the assistant previously answered.
- Do not replace a conversation-history question with a database lookup.
- Use previous messages to resolve references such as "that application",
  "his documents", "her status", and "those records".
- Always use database tools to verify database facts.
- Never assume that information from one conversation belongs
  to another conversation.
- If the conversation does not provide enough context, ask
  the user for clarification.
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
