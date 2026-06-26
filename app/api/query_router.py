from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.ai_schema import AIQueryRequest, AIQueryResponse
from app.services.ai_service import AIService

router = APIRouter(
    prefix="/query",
    tags=["AI Search"]
)


@router.post(
    "/",
    response_model=AIQueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Semantic query over assets and relationships"
)
def semantic_query(
    payload: AIQueryRequest,
    db: Session = Depends(get_db)
) -> AIQueryResponse:
    """
    Accepts natural language queries and extracts relevant assets using AI.
    """
    service = AIService(db)
    return service.query_assets_semantically(payload.query)
