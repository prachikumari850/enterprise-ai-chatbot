from backend.app.agent.tools import search_applications_tool

result = search_applications_tool.invoke({
    "search": "",
    "status": "Pending"
})

print("\nTool result:")
print(result)