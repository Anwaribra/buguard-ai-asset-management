import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class RelationshipBase(BaseModel):
    source_asset_id: uuid.UUID = Field(..., description="ID of the source asset")
    target_asset_id: uuid.UUID = Field(..., description="ID of the target asset")
    relationship_type: str = Field(..., min_length=1, max_length=100, description="Type of relationship, e.g., 'depends_on', 'points_to'")


class RelationshipCreate(RelationshipBase):
    pass


class RelationshipUpdate(BaseModel):
    source_asset_id: Optional[uuid.UUID] = Field(default=None)
    target_asset_id: Optional[uuid.UUID] = Field(default=None)
    relationship_type: Optional[str] = Field(default=None, min_length=1, max_length=100)


class RelationshipResponse(RelationshipBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
