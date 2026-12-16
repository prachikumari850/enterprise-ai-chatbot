from langchain_core.tools import tool

from backend.app.core.database import SessionLocal
from backend.app.services.application_service import (
    search_applications,
    count_applications,
    get_application_by_number,
    get_application_documents,
)
from backend.app.models import Document
from sqlalchemy import select, func


@tool
def search_applications_tool(
    search: str = "",
    status: str = ""
) -> str:
    """
    Search applications by application number, applicant name,
    or application status.

    Use this tool when the user asks to find or list applications.
    """

    db = SessionLocal()

    try:
        results = search_applications(
            db=db,
            tenant_id=1,
            search=search or None,
            status=status or None,
        )

        if not results:
            return "No matching applications found."

        return str(results)

    except Exception as error:
        return f"Database query failed: {str(error)}"

    finally:
        db.close()


@tool
def count_applications_tool(status: str = "") -> str:
    """
    Count enterprise applications from the database.

    Use this tool for total or status-based application counts.
    Leave status empty when the user asks for the total.
    """

    db = SessionLocal()

    try:
        total = count_applications(
            db=db,
            tenant_id=1,
            status=status.strip() or None,
        )

        if status:
            return f"Database result: {total} applications with status '{status}'."

        return f"Database result: {total} total applications."

    except Exception as error:
        return f"Database query failed: {str(error)}"

    finally:
        db.close()


@tool
def count_documents_tool() -> str:
    """
    Count ALL documents belonging to the current demo tenant.

    Use this tool when the user asks for the total number of documents.
    """

    db = SessionLocal()

    try:
        total = db.scalar(
            select(func.count(Document.id)).where(
                Document.tenant_id == 1
            )
        )

        return f"Database result: {total or 0} total documents."

    except Exception as error:
        return f"Database query failed: {str(error)}"

    finally:
        db.close()


@tool
def list_documents_tool() -> str:
    """
    List the names of ALL documents belonging to the current demo tenant.

    Use this tool when the user asks to:
    - List all document names.
    - Show all uploaded documents.
    - What documents are available?
    - Get the names of all documents.

    Do not use this tool to retrieve only the total document count.
    """

    db = SessionLocal()

    try:
        documents = db.scalars(
            select(Document.file_name)
            .where(Document.tenant_id == 1)
            .order_by(Document.id)
        ).all()

        if not documents:
            return "No documents found."

        document_list = "\n".join(
            f"{index}. {file_name}"
            for index, file_name in enumerate(documents, start=1)
        )

        return (
            f"Database result: Found {len(documents)} documents:\n"
            f"{document_list}"
        )

    except Exception as error:
        return f"Database query failed: {str(error)}"

    finally:
        db.close()


@tool
def get_application_details_tool(application_number: str) -> str:
    """
    Retrieve details for one specific application.

    Use this tool when the user mentions an application number,
    such as APP-1001.
    """

    db = SessionLocal()

    try:
        result = get_application_by_number(
            db=db,
            tenant_id=1,
            application_number=application_number.strip(),
        )

        if not result:
            return f"No application found with number {application_number}."

        return f"Database result: {result}"

    except Exception as error:
        return f"Database query failed: {str(error)}"

    finally:
        db.close()


@tool
def get_application_documents_tool(application_number: str) -> str:
    """
    Retrieve all documents associated with one specific application.

    Use this tool when the user asks for documents belonging to
    an application such as APP-1001.
    """

    db = SessionLocal()

    try:
        result = get_application_documents(
            db=db,
            tenant_id=1,
            application_number=application_number.strip(),
        )

        if not result:
            return f"Application {application_number} was not found."

        return f"Database result: {result}"

    except Exception as error:
        return f"Database query failed: {str(error)}"

    finally:
        db.close()
