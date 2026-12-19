import re

from fastapi import APIRouter, HTTPException
from langchain_core.messages import AIMessage, HumanMessage
from sqlalchemy import select, func

from backend.app.agent.agent_graph import agent_graph
from backend.app.schemas.chat import ChatRequest, ChatResponse
from backend.app.core.database import SessionLocal
from backend.app.models.conversation import Conversation
from backend.app.services.conversation_service import (
    get_conversation,
    create_conversation,
    save_message,
    get_conversation_history,
)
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

def handle_previous_user_questions(question: str, history):
    normalized = question.lower().strip()

    # Detect requests for a single previous question.
    asks_previous_one = bool(
        re.search(
            r"\b(previous|last|immediately previous|immediately preceding)\s+question\b"
            r"|\bwhat\s+(?:was|is)\s+my\s+(?:previous|last)\s+question\b",
            normalized
        )
    )

    # Detect requests for multiple previous questions.
    match = re.search(
        r"\blast\s+(two|three|four|five|2|3|4|5)\s+questions?\b",
        normalized
    )

    if asks_previous_one:
        requested_count = 1

    elif match and re.search(r"\b(i|my)\b", normalized):
        number_words = {
            "two": 2,
            "three": 3,
            "four": 4,
            "five": 5,
        }

        requested_count = number_words.get(
            match.group(1),
            int(match.group(1)) if match.group(1).isdigit() else 2
        )

    else:
        return None

    user_questions = [
        message["content"]
        for message in history
        if message["role"] == "user"
    ]

    recent_questions = user_questions[-requested_count:]

    if not recent_questions:
        return "You have not asked any previous questions in this conversation."

    if requested_count == 1:
        return (
            f"Your immediately previous question was: "
            f"{recent_questions[-1]}"
        )

    question_list = "\n".join(
        f"{index}. {previous_question}"
        for index, previous_question in enumerate(
            recent_questions,
            start=1
        )
    )

    return (
        f"Your last {len(recent_questions)} questions were:\n"
        f"{question_list}"
    )

def resolve_contextual_document_question(question: str, history):
    normalized = question.lower().strip()

    refers_to_previous_person = bool(
        re.search(
            r"\b(he|him|his|she|her|hers|they|them)\b"
            r"|\btheir\b(?!\s+names?\b)",
            normalized
        )
    )

    if not refers_to_previous_person:
        return question

    # Find the most recently named applicant from USER messages only.
    applicant_name = None

    for message in reversed(history):
        if message["role"] != "user":
            continue

        previous_question = message["content"]

        # Extract a two- or three-part applicant name.
        name_match = re.search(
            r"\b(?:for|about|of)\s+"
            r"([a-z][a-z'-]*(?:\s+[a-z][a-z'-]*){1,2})",
            previous_question,
            re.IGNORECASE
        )

        if not name_match:
            continue

        candidate = name_match.group(1).strip(" .,?!")

        # Avoid treating multiple applicants as one name.
        if re.search(r"\b(and|or)\b", candidate, re.IGNORECASE):
            continue

        db = SessionLocal()

        try:
            applications = search_applications(
                db=db,
                tenant_id=1,
                search=candidate,
                status=""
            )

            exact_matches = [
                app for app in applications
                if app["applicant_name"].strip().lower()
                == candidate.lower()
            ]

            if len(exact_matches) == 1:
                applicant_name = exact_matches[0]["application_number"]
                break

        finally:
            db.close()

    if not applicant_name:
        return question

    # Resolve document-related follow-ups.
    if re.search(r"\b(documents?|files?)\b", normalized):

        if re.search(
            r"\b(list|show|display|names?|name)\b",
            normalized
        ):
            return (
                f"List the documents attached to "
                f"{applicant_name}."
            )

        return (
            f"How many documents are attached to "
            f"{applicant_name}?"
        )

    # Resolve status and application-number follow-ups.
    if re.search(
        r"\b(status|state|application number|app number)\b",
        normalized
    ):
        return (
            f"Show the application details for "
            f"{applicant_name}."
        )

    # Resolve general application-detail follow-ups.
    if re.search(
        r"\b(application|details?|information|description)\b",
        normalized
    ):
        return (
            f"Show the application details for "
            f"{applicant_name}."
        )

    return question

def handle_contextual_application_question(
    question: str,
    resolved_question: str
):
    normalized = question.lower().strip()

    # Only handle pronoun-based follow-up questions.
    if not re.search(
        r"\b(he|him|his|she|her|hers|they|them|their)\b",
        normalized
    ):
        return None

    # Identify the resolved application number.
    match = re.search(
        r"\bAPP[-_]?\d+\b",
        resolved_question,
        re.IGNORECASE
    )

    if not match:
        return None

    application_number = match.group(0).upper()

    if "-" not in application_number:
        application_number = application_number.replace(
            "APP", "APP-", 1
        )

    asks_status = bool(
        re.search(r"\b(status|state)\b", normalized)
    )

    asks_application_number = bool(
        re.search(
            r"\b(application number|app number)\b",
            normalized
        )
    )

    if not asks_status and not asks_application_number:
        return None

    db = SessionLocal()

    try:
        application = get_application_by_number(
            db=db,
            tenant_id=1,
            application_number=application_number
        )

        if not application:
            return f"No application found with number {application_number}."

        applicant_name = application["applicant_name"]
        status = application["status"]
        number = application["application_number"]

        if asks_status and asks_application_number:
            return (
                f"{applicant_name}'s application status is {status} "
                f"and application number is {number}."
            )

        if asks_status:
            return (
                f"{applicant_name}'s application status is {status}."
            )

        return (
            f"{applicant_name}'s application number is {number}."
        )

    finally:
        db.close()

def handle_application_document_question(question: str):
    normalized = question.lower().strip()

    match = re.search(
        r"\b(APP[-_]?\d+|\d{4})\b",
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

    if application_number.isdigit():
        application_number = f"APP-{application_number}"
    elif application_number.startswith("APP") and "-" not in application_number:
        application_number = application_number.replace("APP", "APP-", 1)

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

        # Return only the count when the user asks a count-only question.
        asks_document_count = bool(
            re.search(r"\b(how many|count|number of)\b", normalized)
        )

        asks_application_details = bool(
            re.search(r"\b(details?|information|description|status)\b", normalized)
        )

        asks_document_list = bool(
            re.search(r"\b(list|show|display|names?|name)\b", normalized)
        )

        if asks_document_count and not asks_application_details and not asks_document_list:
            total = len(documents)
            return f"{total} document{'s' if total != 1 else ''}."

        
        if asks_document_list:
            if documents:
                document_list = "\n".join(
                    f"{index}. {document['file_name']}"
                    for index, document in enumerate(documents, start=1)
                )
            else:
                document_list = "No documents are available."

            return (
                f"Documents attached to {application.get('applicant_name', 'the applicant')}'s application:\n"
                f"Application Number: {application_number}\n"
                f"Total Documents: {len(documents)}\n"
                f"Documents:\n{document_list}"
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

def handle_all_documents_question(question: str):
    normalized = question.lower().strip()

    asks_documents = bool(
        re.search(r"\b(documents?|files?)\b", normalized)
    )

    asks_global_list = bool(
        re.search(
            r"\b(all|every|uploaded|available|total)\b",
            normalized
        )
    )

    asks_list = bool(
        re.search(
            r"\b(list|show|display|names?|name)\b",
            normalized
        )
    )

    if not (asks_documents and asks_global_list and asks_list):
        return None

    db = SessionLocal()

    try:
        documents = db.scalars(
            select(Document.file_name)
            .where(Document.tenant_id == 1)
            .order_by(Document.id)
        ).all()

        if not documents:
            return "No uploaded documents found."

        document_list = "\n".join(
            f"{index}. {file_name}"
            for index, file_name in enumerate(documents, start=1)
        )

        return (
            f"Total uploaded documents: {len(documents)}\n"
            f"Uploaded documents:\n{document_list}"
        )

    finally:
        db.close()

def handle_application_documents_by_name(question: str):
    normalized = question.lower().strip()

    if not re.search(r"\b(documents?|files?)\b", normalized):
        return None

    patterns = [
        r"\bhow\s+many\s+documents?\s+does\s+(.+?)\s+have[?.!]*$",
        r"\b(?:tell|show|give)\s+me\s+the\s+(?:number|count)\s+of\s+documents?\s+and\s+their\s+names\s+for\s+(.+?)(?:'s\s+application)?[?.!]*$",
        r"\b(?:show|list|get|find)\s+(?:me\s+)?(?:all\s+)?(?:documents?|files?)\s+(?:for|of)\s+(.+?)[?.!]*$",
        r"\bbelonging\s+to\s+(.+?)(?:'s\s+application)?[?.!]*$",
        r"\battached\s+to\s+(.+?)(?:'s\s+application)?[?.!]*$",
        r"\bwhat\s+(?:documents?|files?)\s+belong\s+to\s+(.+?)'s\s+application\b",
        r"\b(?:documents?|files?)\s+(?:for|of)\s+(.+?)'s\s+application\b",
        r"\bsubmitted\s+by\s+(.+?)[?.!]*$",
        r"\buploaded\s+for\s+(.+?)[?.!]*$",
        r"\b(?:documents?|files?)\s+associated\s+with\s+(.+?)[?.!]*$",
        r"\bhas\s+(.+?)\s+submitted[?.!]*$",
        r"\bhas\s+(.+?)\s+uploaded[?.!]*$",
    ]

    applicant_name = None

    for pattern in patterns:
        match = re.search(pattern, normalized)

        if match:
            applicant_name = match.group(1).strip()
            break

    if not applicant_name:
        return None

    # Remove trailing punctuation and possessive wording.
    applicant_name = re.sub(r"['’]s$", "", applicant_name).strip()
    applicant_name = applicant_name.strip(" ?.!,")

    db = SessionLocal()

    try:
        applications = search_applications(
            db=db,
            tenant_id=1,
            search=applicant_name,
            status=""
        )

        if not applications:
            return f"No application found for {applicant_name.title()}."

        if len(applications) > 1:
            matches = "\n".join(
                f"- {app['application_number']} — {app['applicant_name']}"
                for app in applications
            )
            return (
                f"Found multiple applications for {applicant_name.title()}:\n"
                f"{matches}\nPlease specify the application number."
            )

        application = applications[0]
        application_number = application["application_number"]

        result = get_application_documents(
            db=db,
            tenant_id=1,
            application_number=application_number
        )

        if not result:
            return f"No application found with number {application_number}."

        documents = result.get("documents", [])

        asks_document_count = bool(
            re.search(r"\b(how many|count|number of)\b", normalized)
        )

        asks_document_list = bool(
            re.search(r"\b(list|show|display|names?|name)\b", normalized)
        )

        if asks_document_count and not asks_document_list:
            total = len(documents)
            return f"{total} document{'s' if total != 1 else ''}."

        if documents:
            document_list = "\n".join(
                f"{index}. {document['file_name']}"
                for index, document in enumerate(documents, start=1)
            )
        else:
            document_list = "No documents are available."

        return (
            f"Documents attached to {result['applicant_name']}'s application:\n"
            f"Application Number: {application_number}\n"
            f"Total Documents: {len(documents)}\n"
            f"Documents:\n{document_list}"
        )

    finally:
        db.close()


def handle_application_details_and_documents_by_name(question: str):
    normalized = question.lower().strip()

    asks_details = bool(
        re.search(r"\b(details?|information)\b", normalized)
    )
    asks_documents = bool(
        re.search(r"\b(documents?|files?)\b", normalized)
    )

    if not asks_details or not asks_documents:
        return None

    patterns = [
        r"\bfor\s+(.+?)[?.!]*$",
        r"\babout\s+(.+?)[?.!]*$",
    ]

    applicant_name = None

    for pattern in patterns:
        match = re.search(pattern, normalized)

        if match:
            applicant_name = match.group(1).strip()
            break

    if not applicant_name:
        return None

    db = SessionLocal()

    try:
        applications = search_applications(
            db=db,
            tenant_id=1,
            search=applicant_name,
            status=""
        )

        if not applications:
            return f"No application found for {applicant_name.title()}."

        if len(applications) > 1:
            matches = "\n".join(
                f"- {app['application_number']} — {app['applicant_name']}"
                for app in applications
            )
            return (
                f"Multiple applications found for {applicant_name.title()}:\n"
                f"{matches}\nPlease specify an application number."
            )

        application = applications[0]
        application_number = application["application_number"]

        details = get_application_by_number(
            db=db,
            tenant_id=1,
            application_number=application_number
        )

        document_result = get_application_documents(
            db=db,
            tenant_id=1,
            application_number=application_number
        )

        if not details:
            return f"No application found with number {application_number}."

        documents = (
            document_result.get("documents", [])
            if document_result else []
        )

        document_list = (
            "\n".join(
                f"{index}. {document['file_name']}"
                for index, document in enumerate(documents, start=1)
            )
            if documents
            else "No documents are available."
        )

        return (
            f"Application Details\n"
            f"Application Number: {application_number}\n"
            f"Applicant Name: {details['applicant_name']}\n"
            f"Status: {details['status']}\n"
            f"Description: {details.get('description') or 'N/A'}\n\n"
            f"Total Documents: {len(documents)}\n"
            f"Documents:\n{document_list}"
        )

    finally:
        db.close()


def handle_all_applications_question(question: str):
    normalized = question.lower().strip()

    asks_all = bool(
        re.search(
            r"\b(all|every)\s+applications?\b",
            normalized
        )
    )

    asks_details = bool(
        re.search(
            r"\b(details?|information|records)\b",
            normalized
        )
    )

    if not asks_all or not asks_details:
        return None

    # Let the status handler process exclusion requests.
    if re.search(
        r"\b(?:excluding|exclude|except|but\s+not|leaving\s+out|leave\s+out)\b",
        normalized
    ):
        return None

    # Let existing handlers process applicant-specific requests.
    if re.search(
        r"\b(for|belonging to|submitted by)\s+[a-z]",
        normalized
    ):
        return None

    db = SessionLocal()

    try:
        applications = search_applications(
            db=db,
            tenant_id=1,
            search="",
            status=""
        )

        if not applications:
            return "No applications found."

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
            f"Total applications: {len(applications)}\n\n"
            f"{application_list}"
        )

    finally:
        db.close()

def handle_applicant_name_contains_question(question: str):
    normalized = question.lower().strip()

    patterns = [
        r"\bapplicants?\s+(?:whose\s+)?names?\s+"
        r"(?:contain|contains|include|includes)\s+['\"]?([a-z'-]+)",

        r"\bapplicants?\s+containing\s+"
        r"([a-z'-]+)\s+in\s+their\s+names?\b",

        r"\bapplications?\s+containing\s+"
        r"([a-z'-]+)\s+in\s+their\s+applicant\s+names?\b",

        r"\bapplicants?\s+with\s+names?\s+"
        r"(?:containing|including)\s+['\"]?([a-z'-]+)",
    ]

    search_term = None

    for pattern in patterns:
        match = re.search(pattern, normalized)

        if match:
            search_term = match.group(1).strip(" '\".,?!")
            break

    if not search_term:
        return None

    db = SessionLocal()

    try:
        applications = search_applications(
            db=db,
            tenant_id=1,
            search=search_term,
            status=""
        )

        if not applications:
            return (
                f"No applications found for applicants "
                f"whose names contain '{search_term}'."
            )

        application_list = "\n".join(
            (
                f"{index}. Application Number: {app['application_number']}\n"
                f"   Applicant Name: {app['applicant_name']}\n"
                f"   Status: {app['status']}\n"
                f"   Description: {app.get('description') or 'N/A'}"
            )
            for index, app in enumerate(applications, start=1)
        )

        return (
            f"Total matching applications: {len(applications)}\n"
            f"{application_list}"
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
            r"|\bstatus\s+breakdown\b"
            r"|\bstatus[- ]wise\s+breakdown\b"
            r"|\bin\s+each\s+status\b"
            r"|\bfor\s+each\s+status\b"
            r"|\bstatus[- ]wise\s+distribution\b",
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

    # Identify statuses that must be excluded.
    excluded_statuses = []

    exclusion_match = re.search(
        r"\b(?:excluding|exclude|except|but\s+not|leaving\s+out|leave\s+out)\b(.+)",
        normalized
    )

    if exclusion_match:
        exclusion_text = exclusion_match.group(1)

        excluded_statuses = [
            status
            for status in statuses
            if re.search(
                rf"\b{re.escape(status.lower())}\b",
                exclusion_text
            )
        ]

        matched_statuses = [
            status
            for status in matched_statuses
            if status not in excluded_statuses
        ]

    # Detect "neither X nor Y" exclusion requests.
    neither_nor_match = re.search(
        r"\bneither\b(.+?)\bnor\b(.+?)(?:[?.!]|$)",
        normalized
    )

    if neither_nor_match:
        excluded_statuses = [
            status
            for status in statuses
            if re.search(
                rf"\b{re.escape(status.lower())}\b",
                normalized
            )
        ]

        matched_statuses = [
            status
            for status in matched_statuses
            if status not in excluded_statuses
        ]

    if asks_all_statuses:
        matched_statuses = [
            status
            for status in statuses
            if status not in excluded_statuses
        ]

    # Extract applicant name.
    applicant_name = None

    name_patterns = [
        r"\bapplicants?\s+(?:whose\s+)?names?\s+(?:contain|contains|include|includes)\s+['\"]?([a-z'-]+)['\"]?",
        r"\bbelong(?:ing)?\s+to\s+(.+?)(?:\s+across\s+all\s+statuses\b|\s+grouped\b|[?.!]|$)",
        r"\bsubmitted\s+by\s+(.+?)(?:\s+across\s+all\s+statuses\b|\s+grouped\b|[?.!]|$)",
        r"\bapplications?\s+for\s+(.+?)(?:\s+across\s+all\s+statuses\b|\s+grouped\b|[?.!]|$)",
        r"\bassociated\s+with\s+(.+?)(?:\s+across\s+all\s+statuses\b|\s+grouped\b|[?.!]|$)",
        r"\brelated\s+to\s+(.+?)(?:\s+across\s+all\s+statuses\b|\s+grouped\b|[?.!]|$)",
    ]

    for pattern in name_patterns:
        name_match = re.search(pattern, normalized)

        if name_match:
            candidate = name_match.group(1).strip().strip(" ,")

            # Remove status words accidentally captured in the name.
            for status in statuses:
                candidate = re.sub(
                    rf"\b{re.escape(status.lower())}\b",
                    "",
                    candidate
                ).strip()

            candidate = re.sub(
                r"\beither\s+or\b",
                "",
                candidate,
                flags=re.IGNORECASE
            ).strip()

            candidate = re.sub(
                r"\b(?:that\s+are|that\s+is|which\s+are|which\s+is)\b",
                "",
                candidate,
                flags=re.IGNORECASE
            ).strip()

            candidate = re.sub(
                r"\bcurrently\b",
                "",
                candidate,
                flags=re.IGNORECASE
            ).strip()

            # Remove leftover trailing conjunctions and commas.
            candidate = re.sub(
                r"[\s,]+(?:and|or)?[\s,]*$",
                "",
                candidate,
                flags=re.IGNORECASE
            ).strip(" ,")

            if candidate:
                applicant_name = candidate
                break

    # Treat "all applicants" as an unrestricted applicant search.
    if re.search(r"\b(all|every)\s+applicants\b", normalized):
        applicant_name = None

    # Filter by application number when one is provided.
    app_number_match = re.search(
        r"\bAPP[-_]?\d+\b",
        normalized,
        re.IGNORECASE
    )

    if app_number_match:
        applicant_name = app_number_match.group(0).upper()

        if "-" not in applicant_name:
            applicant_name = applicant_name.replace("APP", "APP-", 1)

    asks_all_applications = bool(
        re.search(r"\b(all|every)\s+applications\b", normalized)
    )

    if (
        not matched_statuses
        and not excluded_statuses
        and not applicant_name
        and not asks_all_applications
    ):
        unknown_status_match = re.search(
            r"\bcurrently\s+([a-z]+)\b",
            normalized
        )

        if unknown_status_match:
            unknown_status = unknown_status_match.group(1).title()
            return f"No applications found with status: {unknown_status}."

        return None

    # Handle multiple applicant names in one question.
    if applicant_name and re.search(r"\s+(?:and|or)\s+", applicant_name):
        applicant_names = [
            " ".join(
                re.sub(r"^and\s+", "", name.strip(), flags=re.IGNORECASE).split()
            )
            for name in re.split(r"\s*[,;]\s*|\s+(?:and|or)\s+", applicant_name)
            if name.strip()
        ]

        db = SessionLocal()

        try:
            matched_applications = {}

            for name in applicant_names:
                applications = search_applications(
                    db=db,
                    tenant_id=1,
                    search=name,
                    status=""
                )

                for app in applications:
                    if matched_statuses and app["status"].lower() not in [
                        status.lower() for status in matched_statuses
                    ]:
                        continue

                    if app["status"].lower() in [
                        status.lower() for status in excluded_statuses
                    ]:
                        continue

                    matched_applications[app["application_number"]] = app

            if not matched_applications:
                return "No matching applications found."

            applications = list(matched_applications.values())

            if asks_count and not asks_search:
                return f"Total matching applications: {len(applications)}"

            # Return a status-wise breakdown when requested.
            asks_status_breakdown = bool(
                re.search(
                    r"\b(breakdown|grouped|group|by status|status-wise|status wise)\b",
                    normalized
                )
            )

            if asks_all_statuses or asks_status_breakdown:
                response_parts = []
                grand_total = 0

                for status in statuses:
                    status_applications = [
                        app for app in applications
                        if app["status"].lower() == status.lower()
                    ]

                    total = len(status_applications)
                    grand_total += total

                    response_parts.append(
                        f"Total {status.lower()} applications: {total}"
                    )

                    if asks_search and status_applications:
                        application_list = "\n".join(
                            (
                                f"{index}. Application Number: {app['application_number']}\n"
                                f"   Applicant Name: {app['applicant_name']}\n"
                                f"   Status: {app['status']}\n"
                                f"   Description: {app.get('description') or 'N/A'}"
                            )
                            for index, app in enumerate(status_applications, start=1)
                        )

                        response_parts.append(application_list)

                response_parts.append(
                    f"Grand total: {grand_total} applications."
                )

                return "\n\n".join(response_parts)

            application_list = "\n".join(
                (
                    f"{index}. Application Number: {app['application_number']}\n"
                    f"   Applicant Name: {app['applicant_name']}\n"
                    f"   Status: {app['status']}\n"
                    f"   Description: {app.get('description') or 'N/A'}"
                )
                for index, app in enumerate(applications, start=1)
            )

            return (
                f"Total matching applications: {len(applications)}\n\n"
                f"{application_list}"
            )

        finally:
            db.close()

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

            applications = [
                app for app in applications
                if app["status"].lower() not in [
                    status.lower() for status in excluded_statuses
                ]
            ]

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


def handle_application_details_by_name(question: str):
    normalized = question.lower().strip()

    patterns = [
        r"\bdetails?\s+(?:of|for)\s+(.+?)[?.!]*$",
        r"\binformation\s+(?:of|about|for)\s+(.+?)[?.!]*$",
    ]

    applicant_name = None

    for pattern in patterns:
        match = re.search(pattern, normalized)

        if match:
            applicant_name = match.group(1).strip()
            break

    if not applicant_name:
        return None

    # Handle application details using an application number.
    app_match = re.search(
        r"\b(APP[-_]?\d+|\d{4})\b",
        applicant_name,
        re.IGNORECASE
    )

    if app_match:
        application_number = app_match.group(0).upper()

        if application_number.isdigit():
            application_number = f"APP-{application_number}"
        elif application_number.startswith("APP") and "-" not in application_number:
            application_number = application_number.replace("APP", "APP-", 1)

        db = SessionLocal()

        try:
            application = get_application_by_number(
                db=db,
                tenant_id=1,
                application_number=application_number
            )

            if not application:
                return f"No application found with number {application_number}."

            return (
                "Complete Application Details\n\n"
                f"Application Number: {application['application_number']}\n"
                f"Applicant Name: {application['applicant_name']}\n"
                f"Status: {application['status']}\n"
                f"Description: {application.get('description') or 'N/A'}\n"
                f"Created At: {application.get('created_at', 'N/A')}\n"
                f"Updated At: {application.get('updated_at', 'N/A')}"
            )

        finally:
            db.close()

    db = SessionLocal()

    try:
        applications = search_applications(
            db=db,
            tenant_id=1,
            search=applicant_name,
            status=""
        )

        if not applications:
            return f"No applications found for {applicant_name.title()}."

        if len(applications) > 1:
            return (
                f"Found {len(applications)} applications for "
                f"{applicant_name.title()}:\n"
                + "\n".join(
                    f"- {app['application_number']} — "
                    f"{app['applicant_name']} — {app['status']}"
                    for app in applications
                )
            )

        app = applications[0]

        return (
            "Application Details\n\n"
            f"Application Number: {app['application_number']}\n"
            f"Applicant Name: {app['applicant_name']}\n"
            f"Status: {app['status']}\n"
            f"Description: {app.get('description') or 'N/A'}"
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

    # Detect whether the user also wants document names.
    asks_document_list = (
        asks_documents
        and bool(
            re.search(
                r"\b(list|show|display|names?|name)\b",
                normalized
            )
        )
    )

    db = SessionLocal()

    try:
        results = []

        if asks_documents:
            total_documents = db.scalar(
                select(func.count(Document.id)).where(
                    Document.tenant_id == 1
                )
            ) or 0

            results.append(
                f"Total documents: {total_documents}"
            )

            # Include filenames when requested.
            if asks_document_list:
                documents = db.scalars(
                    select(Document.file_name)
                    .where(Document.tenant_id == 1)
                    .order_by(Document.id)
                ).all()

                if documents:
                    document_list = "\n".join(
                        f"{index}. {file_name}"
                        for index, file_name in enumerate(
                            documents,
                            start=1
                        )
                    )

                    results.append(
                        f"Uploaded documents:\n{document_list}"
                    )
                else:
                    results.append("No documents found.")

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

            # Detect excluded statuses.
            excluded_statuses = []

            exclusion_match = re.search(
                r"\b(?:excluding|exclude|except|but\s+not|leaving\s+out|leave\s+out)\b(.+)",
                normalized
            )

            if exclusion_match:
                exclusion_text = exclusion_match.group(1)

                excluded_statuses = [
                    status
                    for status in statuses
                    if re.search(
                        rf"\b{re.escape(status.lower())}\b",
                        exclusion_text
                    )
                ]

                matched_statuses = [
                    status
                    for status in matched_statuses
                    if status not in excluded_statuses
                ]

            asks_status_breakdown = bool(
                re.search(
                    r"\b(breakdown|grouped|group|by status|status-wise|status wise)\b",
                    normalized
                )
            )

            if asks_status_breakdown:
                matched_statuses = statuses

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

            elif excluded_statuses:
                total_applications = count_applications(db, 1)

                excluded_count = sum(
                    count_applications(db, 1, status)
                    for status in excluded_statuses
                )

                remaining_count = total_applications - excluded_count

                results.append(
                    f"{remaining_count} total applications"
                )

            else:
                total_applications = count_applications(db, 1)

                results.append(
                    f"{total_applications} total applications"
                )

        return "There are " + "\n\n".join(results) + "."

    finally:
        db.close()

@router.post("/conversations/{conversation_id}")
def create_new_conversation(conversation_id: str):
    db = SessionLocal()

    try:
        tenant_id = 1

        existing = get_conversation(
            db=db,
            conversation_id=conversation_id,
            tenant_id=tenant_id,
        )

        if existing:
            return {
                "id": existing.id,
                "title": existing.title,
                "created_at": existing.created_at,
                "updated_at": existing.updated_at,
            }

        conversation = create_conversation(
            db=db,
            conversation_id=conversation_id,
            tenant_id=tenant_id,
            title="New chat",
        )

        return {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at,
        }

    except Exception as e:
        db.rollback()
        print(f"Conversation creation error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to create conversation"
        )

    finally:
        db.close()

@router.get("/conversations")
def list_conversations():
    db = SessionLocal()

    try:
        tenant_id = 1  # Demo tenant until authentication is implemented.

        conversations = db.scalars(
            select(Conversation)
            .where(Conversation.tenant_id == tenant_id)
            .order_by(Conversation.updated_at.desc())
        ).all()

        return {
            "conversations": [
                {
                    "id": conversation.id,
                    "title": conversation.title,
                    "created_at": conversation.created_at,
                    "updated_at": conversation.updated_at,
                }
                for conversation in conversations
            ]
        }

    except Exception as e:
        db.rollback()
        print(f"Conversation list error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve conversations"
        )

    finally:
        db.close()

@router.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    db = SessionLocal()

    try:
        tenant_id = 1  # Demo tenant until authentication is implemented.

        conversation = get_conversation(
            db=db,
            conversation_id=conversation_id,
            tenant_id=tenant_id,
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        db.delete(conversation)
        db.commit()

        return {
            "message": "Conversation deleted successfully",
            "id": conversation_id,
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print(f"Conversation deletion error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to delete conversation"
        )

    finally:
        db.close()


@router.patch("/conversations/{conversation_id}")
def rename_conversation(
    conversation_id: str,
    title: str,
):
    db = SessionLocal()

    try:
        tenant_id = 1  # Demo tenant until authentication is implemented.

        conversation = get_conversation(
            db=db,
            conversation_id=conversation_id,
            tenant_id=tenant_id,
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        new_title = title.strip()

        if not new_title:
            raise HTTPException(
                status_code=422,
                detail="Conversation title cannot be empty"
            )

        if len(new_title) > 200:
            raise HTTPException(
                status_code=422,
                detail="Conversation title cannot exceed 200 characters"
            )

        conversation.title = new_title
        db.commit()
        db.refresh(conversation)

        return {
            "message": "Conversation renamed successfully",
            "id": conversation.id,
            "title": conversation.title,
            "updated_at": conversation.updated_at,
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print(f"Conversation rename error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to rename conversation"
        )

    finally:
        db.close()


@router.get("/conversations/{conversation_id}")
def get_conversation_details(conversation_id: str):
    db = SessionLocal()

    try:
        tenant_id = 1  # Demo tenant until authentication is implemented.

        conversation = get_conversation(
            db=db,
            conversation_id=conversation_id,
            tenant_id=tenant_id,
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

        messages = get_conversation_history(
            db=db,
            conversation_id=conversation_id,
            limit=1000,
        )

        return {
            "id": conversation.id,
            "title": conversation.title,
            "created_at": conversation.created_at,
            "updated_at": conversation.updated_at,
            "messages": messages,
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        print(f"Conversation detail error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve conversation"
        )

    finally:
        db.close()

@router.post("/", response_model=ChatResponse)
def chat(request: ChatRequest):
    db = SessionLocal()

    try:

        tenant_id = 1  # Demo tenant until authentication is implemented.

        conversation = get_conversation(
            db=db,
            conversation_id=request.conversation_id,
            tenant_id=tenant_id,
        )

        if conversation is None:
            conversation = create_conversation(
                db=db,
                conversation_id=request.conversation_id,
                tenant_id=tenant_id,
                title=request.question[:200],
            )

        conversation_history = get_conversation_history(
            db=db,
            conversation_id=request.conversation_id,
        )

        # Save the latest user message.
        save_message(
            db=db,
            conversation_id=request.conversation_id,
            role="user",
            content=request.question,
        )

        def finish(answer):
            save_message(
                db=db,
                conversation_id=request.conversation_id,
                role="assistant",
                content=str(answer),
            )

            return ChatResponse(answer=str(answer))

        # Handle exact conversation-history retrieval.
        history_answer = handle_previous_user_questions(
            request.question,
            conversation_history,
        )

        if history_answer is not None:
            return finish(history_answer)

        # Handle global document listing before resolving applicant pronouns.
        global_document_answer = handle_all_documents_question(
            request.question
        )

        if global_document_answer is not None:
            return finish(global_document_answer)

        # Handle applicant-name substring searches before pronoun detection.
        substring_answer = handle_applicant_name_contains_question(
            request.question
        )

        if substring_answer is not None:
            return finish(substring_answer)

        # Resolve follow-up references using conversation history.
        resolved_question = resolve_contextual_document_question(
            request.question,
            conversation_history,
        )

        # Handle contextual status and application-number questions.
        contextual_answer = handle_contextual_application_question(
            request.question,
            resolved_question
        )

        if contextual_answer is not None:
            return finish(contextual_answer)

        # Prevent unresolved pronouns from triggering unrelated database searches.
        has_unresolved_pronoun = bool(
            re.search(
                r"\b(he|him|his|she|her|hers|they|them)\b"
                r"|\btheir\b(?!\s+names?\b)",
                request.question,
                re.IGNORECASE
            )
        )

        if (
            resolved_question == request.question
            and has_unresolved_pronoun
        ):
            return finish("Which applicant are you referring to?")

        # 1. Application-specific document retrieval.
        document_answer = handle_application_document_question(
            resolved_question
        )

        if document_answer is not None:
            return finish(document_answer)

        # Combined application details and document retrieval.
        combined_answer = handle_application_details_and_documents_by_name(
            request.question
        )

        if combined_answer is not None:
            return finish(combined_answer)

        name_document_answer = handle_application_documents_by_name(
            request.question
        )

        if name_document_answer is not None:
            return finish(name_document_answer)

        # 2. Application details by applicant name or resolved application number.
        details_answer = handle_application_details_by_name(
            resolved_question
        )

        # 3. List all applications with details.
        all_applications_answer = handle_all_applications_question(
            request.question
        )

        if all_applications_answer is not None:
            return finish(all_applications_answer)

        if details_answer is not None:
            return finish(details_answer)

        # 2. Application search by status.
        search_answer = handle_application_status_search(
            request.question
        )

        if search_answer is not None:
            return finish(search_answer)

        # 3. Database count questions.
        count_answer = handle_count_question(request.question)

        if count_answer is not None:
            return finish(count_answer)

        # 4. All other questions go through LangGraph with conversation history.
        conversation_messages = []

        for message in conversation_history:
            if message["role"] == "user":
                conversation_messages.append(
                    HumanMessage(content=message["content"])
                )
            elif message["role"] == "assistant":
                conversation_messages.append(
                    AIMessage(content=message["content"])
                )

        # Add the latest question.
        conversation_messages.append(
            HumanMessage(content=request.question)
        )

        result = agent_graph.invoke({
            "messages": conversation_messages
        })

        answer = result["messages"][-1].content

        return finish(answer)

    except Exception as e:
        db.rollback()
        print(f"Chat error: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to generate chatbot response"
        )

    finally:
        db.close()