from langchain_core.messages import HumanMessage

from backend.app.agent.agent_graph import agent_graph


result = agent_graph.invoke({
    "messages": [
        HumanMessage(
            content="Show me all documents uploaded for APP-1001"
        )
    ]
})

print("\nAI Agent Response:")

for message in result["messages"]:
    if message.type == "ai" and message.content:
        print(message.content)