from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from backend.app.models import Application, Document

def search_applications(
    db: Session,
    tenant_id: int,
    search: str | None = None,
    status: str | None = None
):
    query = select(Application).where(
        Application.tenant_id == tenant_id
    )

    if search:
        search_term = f"%{search}%"

        query = query.where(
            or_(
                Application.application_number.ilike(search_term),
                Application.applicant_name.ilike(search_term)
            )
        )

    if status:
        query = query.where(
            Application.status.ilike(status)
        )

    query = query.order_by(Application.id).limit(50)

    applications = db.scalars(query).all()

    return [
        {
            "application_number": app.application_number,
            "applicant_name": app.applicant_name,
            "status": app.status,
            "description": app.description
        }
        for app in applications
    ]

def count_applications(
    db: Session,
    tenant_id: int,
    status: str | None = None
):
    query = select(Application).where(
        Application.tenant_id == tenant_id
    )

    if status:
        query = query.where(
            Application.status.ilike(status)
        )

    total = db.scalar(
        select(func.count()).select_from(query.subquery())
    )

    return total

def get_application_by_number(
    db: Session,
    tenant_id: int,
    application_number: str
):
    query = select(Application).where(
        Application.tenant_id == tenant_id,
        Application.application_number.ilike(application_number)
    )

    application = db.scalar(query)

    if not application:
        return None

    return {
        "application_number": application.application_number,
        "applicant_name": application.applicant_name,
        "status": application.status,
        "description": application.description,
        "created_at": application.created_at.isoformat(),
        "updated_at": application.updated_at.isoformat()
    }

def get_application_documents(
    db: Session,
    tenant_id: int,
    application_number: str
):
    application = db.scalar(
        select(Application).where(
            Application.tenant_id == tenant_id,
            Application.application_number.ilike(application_number)
        )
    )

    if not application:
        return None

    documents = db.scalars(
        select(Document).where(
            Document.application_id == application.id,
            Document.tenant_id == tenant_id
        ).order_by(Document.id)
    ).all()

    return {
        "application_number": application.application_number,
        "applicant_name": application.applicant_name,
        "total_documents": len(documents),
        "documents": [
            {
                "file_name": document.file_name,
                "file_type": document.file_type,
                "file_path": document.file_path,
                "file_size": document.file_size,
                "uploaded_at": (
                    document.uploaded_at.isoformat()
                    if document.uploaded_at else None
                )
            }
            for document in documents
        ]
    }