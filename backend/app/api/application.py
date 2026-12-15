from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models import Application, Document


router = APIRouter(
    prefix="/api/applications",
    tags=["Applications"]
)


@router.get("/")
def get_applications(
    tenant_id: int = 1,
    search: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db)
):
    query = select(Application).where(
        Application.tenant_id == tenant_id
    )

    # Search by application number or applicant name
    if search:
        search_term = f"%{search}%"

        query = query.where(
            or_(
                Application.application_number.ilike(search_term),
                Application.applicant_name.ilike(search_term)
            )
        )

    # Filter by application status
    if status:
        query = query.where(
            Application.status.ilike(status)
        )

    query = query.order_by(Application.id)

    applications = db.scalars(query).all()

    return [
        {
            "id": application.id,
            "application_number": application.application_number,
            "applicant_name": application.applicant_name,
            "status": application.status,
            "description": application.description,
            "tenant_id": application.tenant_id
        }
        for application in applications
    ]


@router.get("/stats")
def get_application_stats(
    tenant_id: int = 1,
    db: Session = Depends(get_db)
):
    results = db.execute(
        select(
            Application.status,
            func.count(Application.id).label("total")
        )
        .where(Application.tenant_id == tenant_id)
        .group_by(Application.status)
        .order_by(Application.status)
    ).all()

    return {
        "tenant_id": tenant_id,
        "total_applications": sum(row.total for row in results),
        "status_breakdown": [
            {
                "status": row.status,
                "count": row.total
            }
            for row in results
        ]
    }


@router.get("/{application_id}")
def get_application_details(
    application_id: int,
    tenant_id: int = 1,
    db: Session = Depends(get_db)
):
    application = db.scalar(
        select(Application).where(
            Application.id == application_id,
            Application.tenant_id == tenant_id
        )
    )

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    return {
        "id": application.id,
        "application_number": application.application_number,
        "applicant_name": application.applicant_name,
        "status": application.status,
        "description": application.description,
        "tenant_id": application.tenant_id,
        "created_at": application.created_at,
        "updated_at": application.updated_at
    }


@router.get("/{application_id}/documents")
def get_application_documents(
    application_id: int,
    tenant_id: int = 1,
    db: Session = Depends(get_db)
):
    # Verify that the application belongs to this tenant
    application = db.scalar(
        select(Application).where(
            Application.id == application_id,
            Application.tenant_id == tenant_id
        )
    )

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    documents = db.scalars(
        select(Document).where(
            Document.application_id == application_id,
            Document.tenant_id == tenant_id
        ).order_by(Document.id)
    ).all()

    return {
        "application_number": application.application_number,
        "total_documents": len(documents),
        "documents": [
            {
                "id": document.id,
                "file_name": document.file_name,
                "file_type": document.file_type,
                "file_path": document.file_path,
                "file_size": document.file_size,
                "uploaded_at": document.uploaded_at
            }
            for document in documents
        ]
    }
