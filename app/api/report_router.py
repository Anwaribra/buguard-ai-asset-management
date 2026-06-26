from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.ai_schema import ReportRequest, ReportResponse
from app.services.ai_service import AIService

router = APIRouter(
    prefix="/report",
    tags=["Reports"]
)


@router.post(
    "/",
    response_model=ReportResponse,
    status_code=status.HTTP_200_OK,
    summary="Get summarized report of asset vulnerabilities",
    responses={
        200: {
            "description": "Report generated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "markdown": "# Executive Asset Summary Report\n\n## Executive Summary\n...",
                        "json_data": {
                            "total_assets": 5,
                            "counts_by_type": {"domain": 2, "ip_address": 3},
                            "counts_by_status": {"active": 5},
                            "total_relationships": 1,
                            "relationships_by_type": {"resolves_to": 1},
                            "expired_certificates": [],
                            "exposed_services": [],
                            "outdated_technologies": [],
                            "high_risk_assets_under_review": []
                        }
                    }
                }
            }
        },
        502: {"description": "OpenAI service error"}
    }
)
def get_system_report(
    payload: ReportRequest,
    db: Session = Depends(get_db)
) -> ReportResponse:
    """
    Synthesizes overall configuration reporting metrics, database inventories,
    and runs a LangChain chain to compile Markdown executive summaries and security actions.
    """
    service = AIService(db)
    return service.generate_executive_report(payload)
