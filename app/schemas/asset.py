import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict

from app.models.asset import AssetType, AssetStatus


# --- Tag Schemas ---

class TagBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Name of the tag")


class TagCreate(TagBase):
    pass


class TagResponse(TagBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID


# --- Asset Schemas ---

class AssetBase(BaseModel):
    type: AssetType = Field(..., description="Type of the asset")
    value: str = Field(..., min_length=1, max_length=1024, description="Asset value (e.g., domain name, IP)")
    status: AssetStatus = Field(default=AssetStatus.ACTIVE, description="Status of the asset")
    source: str = Field(..., min_length=1, max_length=255, description="Discovery source of the asset")
    metadata_json: Dict[str, Any] = Field(default_factory=dict, description="Arbitrary metadata attributes for the asset")


class AssetCreate(AssetBase):
    id: Optional[uuid.UUID] = Field(default=None, description="Optional ID for the asset, generated if not provided")
    tags: Optional[List[str]] = Field(default=None, description="Optional list of tag names to link to this asset")
    first_seen: Optional[datetime] = Field(default=None, description="Time the asset was first seen, defaults to current time")
    last_seen: Optional[datetime] = Field(default=None, description="Time the asset was last seen, defaults to current time")


class AssetUpdate(BaseModel):
    type: Optional[AssetType] = Field(default=None)
    value: Optional[str] = Field(default=None, min_length=1, max_length=1024)
    status: Optional[AssetStatus] = Field(default=None)
    first_seen: Optional[datetime] = Field(default=None)
    last_seen: Optional[datetime] = Field(default=None)
    source: Optional[str] = Field(default=None, min_length=1, max_length=255)
    metadata_json: Optional[Dict[str, Any]] = Field(default=None)
    tags: Optional[List[str]] = Field(default=None, description="Updated list of tag names")


class AssetResponse(AssetBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    first_seen: datetime
    last_seen: datetime
    created_at: datetime
    updated_at: datetime
    tags: List[TagResponse] = []
