from backend.app.agent.tools import get_application_details_tool

result = get_application_details_tool.invoke({
    "application_number": "APP-1001"
})

print("\nApplication details:")
print(result)