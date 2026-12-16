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
    get_application_by_number,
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
        # Retrieve complete application details.
        application = get_application_by_number(
            db=db,
            tenant_id=1,
            application_number=application_number,
        )

        if not application:
            return f"No application found with number {application_number}."

        # Retrieve documents belonging to this application.
        document_result = get_application_documents(
            db=db,
            tenant_id=1,
            application_number=application_number,
        )

        documents = (
            document_result.get("documents", [])
            if document_result else []
        )

        # Application details.
        application_details = (
            f"Application Number: {application_number}\n"
            f"Applicant Name: {application.get('applicant_name', 'N/A')}\n"
            f"Status: {application.get('status', 'N/A')}\n"
            f"Description: {application.get('description') or 'N/A'}\n"
            f"Created At: {application.get('created_at', 'N/A')}\n"
            f"Updated At: {application.get('updated_at', 'N/A')}"
        )

        # Application-specific document list.
        if documents:
            document_list = "\n".join(
                f"{index}. {document['file_name']}"
                for index, document in enumerate(documents, start=1)
            )
        else:
            document_list = "No documents are available."

        return (
            f"Complete Application Details\n\n"
            f"{application_details}\n\n"
            f"Total Documents: {len(documents)}\n"
            f"Documents:\n{document_list}"
        )

    finally:
        db.close()


def handle_application_status_search(question: str):
    normalized = question.lower().strip()

    search_keywords = [
        "list", "show", "find", "search",
        "display", "group", "breakdown"
    ]

    count_keywords = ["how many", "count", "number of"]

    asks_search = any(keyword in normalized for keyword in search_keywords)
    asks_count = any(keyword in normalized for keyword in count_keywords)

    if not asks_search and not asks_count:
        return None

    if not re.search(r"\bapplications?\b", normalized):
        return None

    statuses = [
        "Under Review",
        "Pending",
        "Approved",
        "Rejected"
    ]

    # Detect requests covering every application status.
    asks_all_statuses = bool(
        re.search(
            r"\b(all|each|every)\s+statuses\b"
            r"|\bacross\s+all\s+statuses\b"
            r"|\b(grouped|group)\s+by\s+status\b"
            r"|\bstatus\s+breakdown\b",
            normalized
        )
    )

    # Identify explicitly requested statuses.
    matched_statuses = [
        status
        for status in statuses
        if re.search(
            rf"\b{re.escape(status.lower())}\b",
            normalized
        )
    ]

    if asks_all_statuses:
        matched_statuses = statuses

    # Extract applicant name.
    applicant_name = None

    name_patterns = [
        r"\bbelong(?:ing)?\s+to\s+(.+?)(?:\s+across\s+all\s+statuses\b|,|\bgrouped\b|[?.!]|$)",
        r"\bsubmitted\s+by\s+(.+?)(?:\s+across\s+all\s+statuses\b|,|\bgrouped\b|[?.!]|$)",
        r"\bapplications?\s+for\s+(.+?)(?:\s+across\s+all\s+statuses\b|,|\bgrouped\b|[?.!]|$)",
    ]

    for pattern in name_patterns:
        name_match = re.search(pattern, normalized)

        if name_match:
            candidate = name_match.group(1).strip()

            # Remove status words accidentally captured in the name.
            for status in statuses:
                candidate = re.sub(
                    rf"\b{re.escape(status.lower())}\b",
                    "",
                    candidate
                ).strip()

            if candidate:
                applicant_name = candidate
                break

    # Do not intercept unrelated questions.
    if not matched_statuses and not applicant_name:
        return None

    db = SessionLocal()

    try:
        response_parts = []
        grand_total = 0

        statuses_to_search = (
            statuses
            if asks_all_statuses
            else matched_statuses
            if matched_statuses
            else [None]
        )

        for status in statuses_to_search:

            applications = search_applications(
                db=db,
                tenant_id=1,
                search=applicant_name or "",
                status=status or ""
            )

            total = len(applications)
            grand_total += total

            if status:
                section = [
                    f"Total {status.lower()} applications: {total}"
                ]
            else:
                section = [
                    f"Total matching applications: {total}"
                ]

            # Include application records only for listing/search requests.
            if asks_search and applications:
                application_list = "\n".join(
                    (
                        f"{index}. Application Number: {app['application_number']}\n"
                        f"   Applicant Name: {app['applicant_name']}\n"
                        f"   Status: {app['status']}\n"
                        f"   Description: {app.get('description') or 'N/A'}"
                    )
                    for index, app in enumerate(applications, start=1)
                )

                section.append(application_list)

            response_parts.append("\n".join(section))

        if asks_all_statuses:
            response_parts.append(
                f"Grand total: {grand_total} applications."
            )

        return "\n\n".join(response_parts)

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
