from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.ai_schema import AICategorizeRequest, AICategorizeResponse
from app.services.ai_service import AIService

router = APIRouter(
    prefix="/categorize",
    tags=["AI Categorization"]
)


@router.post(
    "/",
    response_model=AICategorizeResponse,
    status_code=status.HTTP_200_OK,
    summary="Suggest appropriate category and enrich an asset",
    responses={
        200: {
            "description": "Asset categorized and enriched in database successfully",
            "content": {
                "application/json": {
                    "example": {
                        "asset_id": "11111111-1111-1111-1111-111111111111",
                        "environment": "Production",
                        "category": "DNS / Domain Registry",
                        "criticality": "High",
                        "suggested_metadata": {
                            "domain_registrar": "Amazon Registrar",
                            "dnssec_enabled": "true"
                        },
                        "reasoning": "Asset value ends in '.com' representing a primary public domain without development labels."
                    }
                }
            }
        },
        400: {"description": "Invalid asset ID or unsupported request format"},
        404: {"description": "Asset not found in database"},
        502: {"description": "OpenAI service error"}
    }
)
def suggest_categorization(
    payload: AICategorizeRequest,
    db: Session = Depends(get_db)
) -> AICategorizeResponse:
    """
    Triggers an LLM review of a given asset.
    Classifies its environment, criticality, and category, and suggests metadata.
    Enriches the database record by saving categorization outcomes.
    """
    service = AIService(db)
    return service.categorize_asset_type(payload.asset_id)
