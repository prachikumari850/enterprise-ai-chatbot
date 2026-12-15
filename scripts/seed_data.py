from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.database import SessionLocal
from backend.app.models import Tenant, User, Application, Document


def seed_data():
    db: Session = SessionLocal()

    try:
        # 1. Create or get demo tenant
        tenant = db.scalar(
            select(Tenant).where(
                Tenant.name == "Acme Technologies"
            )
        )

        if not tenant:
            tenant = Tenant(name="Acme Technologies")
            db.add(tenant)
            db.flush()

        tenant_id = tenant.id

        # 2. Create demo employees
        employees = [
            ("John Smith", "john@acme.demo"),
            ("Sarah Johnson", "sarah@acme.demo"),
            ("David Wilson", "david@acme.demo"),
        ]

        for name, email in employees:
            existing_user = db.scalar(
                select(User).where(
                    User.tenant_id == tenant_id,
                    User.email == email
                )
            )

            if not existing_user:
                db.add(
                    User(
                        tenant_id=tenant_id,
                        full_name=name,
                        email=email,
                        password_hash="DEMO_ONLY_NOT_A_REAL_PASSWORD_HASH"
                    )
                )

        # 3. Create demo applications
        applications = [
            ("APP-1001", "Michael Brown", "Pending"),
            ("APP-1002", "Emily Davis", "Approved"),
            ("APP-1003", "Robert Miller", "Rejected"),
            ("APP-1004", "Jessica Wilson", "Under Review"),
            ("APP-1005", "Daniel Moore", "Pending"),
            ("APP-1006", "Olivia Taylor", "Approved"),
            ("APP-1007", "William Anderson", "Pending"),
            ("APP-1008", "Sophia Thomas", "Under Review"),
            ("APP-1009", "James Jackson", "Rejected"),
            ("APP-1010", "Isabella White", "Approved"),
        ]

        application_map = {}

        for number, applicant, status in applications:
            application = db.scalar(
                select(Application).where(
                    Application.tenant_id == tenant_id,
                    Application.application_number == number
                )
            )

            if not application:
                application = Application(
                    tenant_id=tenant_id,
                    application_number=number,
                    applicant_name=applicant,
                    status=status,
                    description=f"Demo application for {applicant}"
                )
                db.add(application)
                db.flush()

            application_map[number] = application

        # 4. Create demo document records
        documents = [
            ("APP-1001", "identity_proof.pdf", "application/pdf"),
            ("APP-1002", "address_proof.pdf", "application/pdf"),
            ("APP-1003", "application_form.pdf", "application/pdf"),
            ("APP-1004", "supporting_document.pdf", "application/pdf"),
            ("APP-1005", "financial_report.pdf", "application/pdf"),
        ]

        for number, file_name, file_type in documents:
            application = application_map[number]

            existing_document = db.scalar(
                select(Document).where(
                    Document.tenant_id == tenant_id,
                    Document.application_id == application.id,
                    Document.file_name == file_name
                )
            )

            if not existing_document:
                db.add(
                    Document(
                        tenant_id=tenant_id,
                        application_id=application.id,
                        file_name=file_name,
                        file_type=file_type,
                        file_path=f"demo-files/{file_name}"
                    )
                )

        db.commit()

        print("Sample data created successfully!")
        print(f"Tenant: {tenant.name}")
        print(f"Tenant ID: {tenant_id}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_data()
