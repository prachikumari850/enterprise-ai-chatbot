from backend.app.core.database import SessionLocal
from backend.app.services.application_service import get_application_documents


db = SessionLocal()

try:
    result = get_application_documents(
        db=db,
        tenant_id=1,
        application_number="APP-1001"
    )

    print("\nApplication Documents:")
    print(result)

finally:
    db.close()