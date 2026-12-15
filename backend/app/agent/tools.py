from langchain_core.tools import tool

from backend.app.core.database import SessionLocal
from backend.app.services.application_service import (
    search_applications,
    count_applications,
    get_application_by_number,
    get_application_documents
)

@tool
def search_applications_tool(
    search: str = "",
    status: str = ""
) -> str:
    """
    Search enterprise applications by applicant name,
    application number, or application status.

    Use this tool when the user asks about application records.
    """

    db = SessionLocal()

    try:
        results = search_applications(
            db=db,
            tenant_id=1,
            search=search or None,
            status=status or None
        )

        if not results:
            return "No matching applications found."

        return str(results)

    except Exception as error:
        return f"Unable to search applications: {str(error)}"

    finally:
        db.close()

@tool
def count_applications_tool(status: str = "") -> str:
    """
    Count enterprise applications.

    Use this tool when the user asks:
    - How many applications exist?
    - How many applications are pending?
    - How many applications are approved?
    - How many applications are rejected?
    """

    db = SessionLocal()

    try:
        total = count_applications(
            db=db,
            tenant_id=1,
            status=status or None
        )

        if status:
            return f"Total {status} applications: {total}"

        return f"Total applications: {total}"

    except Exception as error:
        return f"Unable to count applications: {str(error)}"

    finally:
        db.close()

@tool
def get_application_details_tool(application_number: str) -> str:
    """
    Get complete details of an enterprise application.

    Use this tool when the user asks about a specific
    application number, such as APP-1001.
    """

    db = SessionLocal()

    try:
        result = get_application_by_number(
            db=db,
            tenant_id=1,
            application_number=application_number
        )

        if not result:
            return f"No application found with number {application_number}."

        return str(result)

    except Exception as error:
        return f"Unable to retrieve application details: {str(error)}"

    finally:
        db.close()

@tool
def get_application_documents_tool(application_number: str) -> str:
    """
    Get all documents uploaded for an application using its application number.
    """

    db = SessionLocal()

    try:
        result = get_application_documents(
            db=db,
            tenant_id=1,
            application_number=application_number
        )

        if not result:
            return f"Application {application_number} was not found."

        return str(result)

    except Exception as e:
        return f"Error retrieving application documents: {str(e)}"

    finally:
        db.close()