from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.ai_schema import AIRiskRequest, AIRiskAssessmentResponse
from app.services.ai_service import AIService

router = APIRouter(
    prefix="/risk",
    tags=["AI Risk Assessment"]
)


@router.post(
    "/",
    response_model=AIRiskAssessmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Get security risk assessment for an asset",
    responses={
        200: {
            "description": "Risk assessment completed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "asset_id": "11111111-1111-1111-1111-111111111111",
                        "risk_level": "High",
                        "risk_score": 8.5,
                        "explanation": "Asset points to an expired SSL certificate and runs an outdated PostgreSQL 12 database service.",
                        "recommended_actions": [
                            "Renew SSL certificate for domains immediately.",
                            "Upgrade database server to PostgreSQL 16."
                        ]
                    }
                }
            }
        },
        400: {"description": "Invalid asset ID or unsupported request format"},
        404: {"description": "Asset not found in the database"},
        502: {"description": "OpenAI service error"}
    }
)
def get_risk_assessment(
    payload: AIRiskRequest,
    db: Session = Depends(get_db)
) -> AIRiskAssessmentResponse:
    """
    Evaluates topological vulnerability risk scoring and returns recommendations.
    Accepts target asset_id in JSON payload, loads connections, and evaluates using LangChain.
    """
    service = AIService(db)
    return service.assess_asset_risk(payload.asset_id)
