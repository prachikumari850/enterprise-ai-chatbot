from backend.app.agent.tools import count_applications_tool

print("Pending:", count_applications_tool.invoke({
    "status": "pending"
}))

print("Approved:", count_applications_tool.invoke({
    "status": "approved"
}))

print("All:", count_applications_tool.invoke({
    "status": ""
}))