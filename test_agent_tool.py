from langchain_core.messages import HumanMessage

from backend.app.agent.agent_graph import agent_graph


questions = [
    "How many applications are pending?",
    "Show me all approved applications."
]


for question in questions:

    print("\n" + "=" * 60)
    print("QUESTION:", question)

    result = agent_graph.invoke({
        "messages": [
            HumanMessage(content=question)
        ]
    })

    print("\nTOOLS USED:")

    for message in result["messages"]:
        if message.type == "ai" and message.tool_calls:
            for tool_call in message.tool_calls:
                print(tool_call["name"], tool_call["args"])

    print("\nFINAL ANSWER:")

    print(result["messages"][-1].content)