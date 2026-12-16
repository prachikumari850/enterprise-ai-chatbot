import re

from fastapi import APIRouter, HTTPException
from langchain_core.messages import HumanMessage
from sqlalchemy import select, func

from backend.app.agent.agent_graph import agent_graph
from backend.app.schemas.chat import ChatRequest, ChatResponse
from backend.app.core.database import SessionLocal
from backend.app.services.application_service import (
    count_applications,
    get_application_documents,
    search_applications,
)
from backend.app.models.document import Document


router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"]
)


def handle_application_document_question(question: str):
    normalized = question.lower().strip()

    match = re.search(
        r"\b(APP[-_]?\d+)\b",
        question,
        re.IGNORECASE
    )

    if not match:
        return None

    asks_documents = bool(
        re.search(r"\b(documents?|files?)\b", normalized)
    )

    if not asks_documents:
        return None

    application_number = match.group(1).upper()

    db = SessionLocal()

    try:
        result = get_application_documents(
            db=db,
            tenant_id=1,
            application_number=application_number,
        )

        if not result:
            return f"No application found with number {application_number}."

        documents = result.get("documents", [])

        if not documents:
            return (
                f"No documents are available for application "
                f"{application_number}."
            )

        document_list = "\n".join(
            f"{index}. {document['file_name']}"
            for index, document in enumerate(documents, start=1)
        )

        return (
            f"Application: {application_number}\n"
            f"Applicant: {result.get('applicant_name', 'N/A')}\n"
            f"Total documents: {len(documents)}\n\n"
            f"Documents:\n{document_list}"
        )

    finally:
        db.close()


def handle_application_status_search(question: str):
    normalized = question.lower().strip()

    search_keywords = [
        "list",
        "show",
        "find",
        "search",
        "display"
    ]

    if not any(keyword in normalized for keyword in search_keywords):
        return None

    if not re.search(r"\bapplications?\b", normalized):
        return None

    statuses = [
        "Under Review",
        "Pending",
        "Approved",
        "Rejected"
    ]

    matched_status = next(
        (
            status for status in statuses
            if re.search(
                rf"\b{re.escape(status.lower())}\b",
                normalized
            )
        ),
        None
    )

    if not matched_status:
        return None

    # Extract applicant name when the question specifies one.
    name_match = re.search(
        r"\b(?:belonging to|for)\s+(.+?)(?:\s*[?.!]|$)",
        normalized
    )

    applicant_name = None

    if name_match:
        applicant_name = name_match.group(1).strip()

        # Remove status words if they appear in the captured phrase.
        for status in statuses:
            applicant_name = re.sub(
                rf"\b{re.escape(status.lower())}\b",
                "",
                applicant_name
            ).strip()

        applicant_name = applicant_name or None

    db = SessionLocal()

    try:
        applications = search_applications(
            db=db,
            tenant_id=1,
            search=applicant_name,
            status=matched_status
        )

        if not applications:
            return (
                f"No {matched_status.lower()} applications found"
                + (
                    f" for {applicant_name}."
                    if applicant_name else "."
                )
            )

        application_list = "\n\n".join(
            (
                f"{index}. Application Number: {app['application_number']}\n"
                f"   Applicant Name: {app['applicant_name']}\n"
                f"   Status: {app['status']}\n"
                f"   Description: {app.get('description') or 'N/A'}"
            )
            for index, app in enumerate(applications, start=1)
        )

        return (
            f"Found {len(applications)} "
            f"{matched_status.lower()} applications:\n\n"
            f"{application_list}"
        )

    finally:
        db.close()


def handle_count_question(question: str):
    normalized = question.lower().strip()

    count_keywords = [
        "how many",
        "count",
        "total",
        "number of"
    ]

    if not any(keyword in normalized for keyword in count_keywords):
        return None

    if re.search(r"\b(app[-_]?\d+|application number)\b", normalized):
        return None

    asks_applications = bool(
        re.search(r"\bapplications?\b", normalized)
    )

    asks_documents = bool(
        re.search(r"\bdocuments?\b", normalized)
    )

    if not asks_applications and not asks_documents:
        return None

    db = SessionLocal()

    try:
        results = []

        if asks_documents:
            total_documents = db.scalar(
                select(func.count(Document.id)).where(
                    Document.tenant_id == 1
                )
            )

            results.append(
                f"{total_documents or 0} total documents"
            )

        if asks_applications:
            statuses = [
                "Under Review",
                "Pending",
                "Approved",
                "Rejected"
            ]

            matched_statuses = [
                status
                for status in statuses
                if re.search(
                    rf"\b{re.escape(status.lower())}\b",
                    normalized
                )
            ]

            if matched_statuses:
                for status in matched_statuses:
                    count = count_applications(db, 1, status)

                    results.append(
                        f"{count} {status.lower()} applications"
                    )

                asks_total = bool(
                    re.search(r"\b(total|overall|all)\b", normalized)
                )

                if asks_total:
                    total_applications = count_applications(db, 1)

                    results.append(
                        f"{total_applications} total applications"
                    )

            else:
                total_applications = count_applications(db, 1)

                results.append(
                    f"{total_applications} total applications"
                )

        return "There are " + " and ".join(results) + "."

    finally:
        db.close()


@router.post("/", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:
        # 1. Application-specific document retrieval.
        document_answer = handle_application_document_question(
            request.question
        )

        if document_answer is not None:
            return ChatResponse(answer=document_answer)

        # 2. Application search by status.
        search_answer = handle_application_status_search(
            request.question
        )

        if search_answer is not None:
            return ChatResponse(answer=search_answer)

        # 3. Database count questions.
        count_answer = handle_count_question(request.question)

        if count_answer is not None:
            return ChatResponse(answer=count_answer)

        # 4. All other questions go through LangGraph.
        result = agent_graph.invoke({
            "messages": [
                HumanMessage(content=request.question)
            ]
        })

        answer = result["messages"][-1].content

        return ChatResponse(answer=answer)

    except Exception as e:
        print(f"Chat error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to generate chatbot response"
        )
