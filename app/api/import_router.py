import json
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.import_schema import BulkImportResponse
from app.services.import_service import ImportService

router = APIRouter(
    prefix="/import",
    tags=["Import"]
)


@router.post(
    "/",
    response_model=BulkImportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest batch of assets and relationships"
)
async def import_data(
    request: Request,
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
) -> BulkImportResponse:
    """
    Accepts lists of assets and relationships to ingest.
    Supports either direct JSON body payloads (Content-Type: application/json)
    or JSON file uploads (Content-Type: multipart/form-data).
    
    Validates records, updates existing records idempotently, and reports skipped items.
    """
    import_service = ImportService(db)
    content_type = request.headers.get("content-type", "")

    # 1. Parse JSON content based on Content-Type
    if "multipart/form-data" in content_type or file is not None:
        if not file:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Multipart request missing file attachment."
            )
        try:
            file_content = await file.read()
            data = json.loads(file_content)
        except json.JSONDecodeError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid JSON format in uploaded file: {str(e)}"
            )
    else:
        try:
            data = await request.json()
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Request body is missing or contains invalid JSON."
            )

    if not isinstance(data, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="JSON payload must be a root object/dictionary containing 'assets' and/or 'relationships'."
        )

    # 2. Run the ingestion pipeline
    return import_service.import_bulk_data(data)
