from typing import List, Optional
from pydantic import BaseModel, Field
from app.schemas.asset import AssetCreate
from app.schemas.relationship import RelationshipCreate


class BulkImportRequest(BaseModel):
    """
    Payload containing list of assets and relationships to import.
    """
    assets: List[AssetCreate] = Field(default_factory=list, description="List of assets to create/update")
    relationships: List[RelationshipCreate] = Field(default_factory=list, description="List of relationships to define between assets")


class BulkImportResponse(BaseModel):
    """
    Result of a bulk import execution.
    """
    total_records: int
    imported: int
    updated: int
    skipped: int
    validation_errors: List[str] = Field(default_factory=list, description="List of validation/ingestion error messages")
