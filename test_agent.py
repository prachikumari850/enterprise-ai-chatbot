from backend.app.agent.chat_graph import chat_graph

result = chat_graph.invoke({
    "question": "What is an enterprise application?",
    "answer": ""
})

print("\nQuestion:", result["question"])
print("\nAnswer:", result["answer"])