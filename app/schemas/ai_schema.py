import uuid
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from app.models.asset import AssetType, AssetStatus
from app.schemas.asset import AssetResponse


# --- Natural Language Query Schemas ---

class AIQueryRequest(BaseModel):
    query: str = Field(
        ..., 
        min_length=1, 
        description="Natural language search query",
        json_schema_extra={"example": "Show all active domains"}
    )


class AIQueryResponse(BaseModel):
    query: str
    result_summary: str = Field(..., description="AI-generated text summarizing the findings")
    matched_assets: List[AssetResponse] = Field(default_factory=list, description="Assets matching the query criteria")


# --- Asset Classification / Categorization Schemas ---

class AICategorizeRequest(BaseModel):
    asset_id: uuid.UUID = Field(
        ..., 
        description="ID of the asset to re-evaluate and categorize",
        json_schema_extra={"example": "11111111-1111-1111-1111-111111111111"}
    )


class AICategorizeResponse(BaseModel):
    asset_id: uuid.UUID
    environment: str = Field(..., description="Environment: Production, Staging, Development, or Unknown")
    category: str = Field(..., description="Functional category (e.g., Database, Web Server, DNS, API, Technology)")
    criticality: str = Field(..., description="Criticality level: Low, Medium, High, or Critical")
    suggested_metadata: Dict[str, Any] = Field(default_factory=dict, description="Inferred/suggested key-value metadata pairs")
    reasoning: str = Field(..., description="AI reasoning explaining the suggestion")


# Input parsing helper model for ChatOpenAI categorization structured output
class AICategorizationResult(BaseModel):
    environment: str = Field(..., description="Environment classification: Production, Staging, Development, or Unknown")
    category: str = Field(..., description="Functional category of the asset (e.g., Database, Web Server, DNS, API, Technology)")
    criticality: str = Field(..., description="Criticality level (Low, Medium, High, Critical)")
    suggested_metadata: Dict[str, Any] = Field(default_factory=dict, description="Key-value pairs of suggested additional metadata fields")
    reasoning: str = Field(..., description="Reasoning for this classification")


# --- Risk Assessment Schemas ---

class AIRiskRequest(BaseModel):
    asset_id: uuid.UUID = Field(
        ..., 
        description="ID of the asset to assess for risk",
        json_schema_extra={"example": "11111111-1111-1111-1111-111111111111"}
    )


class AIRiskAssessmentResponse(BaseModel):
    asset_id: uuid.UUID
    risk_level: str = Field(..., description="Risk level (Low, Medium, High, or Critical)")
    risk_score: float = Field(..., ge=0.0, le=10.0, description="Calculated risk score from 0.0 to 10.0")
    explanation: str = Field(..., description="Concise explanation of the risk factors")
    recommended_actions: List[str] = Field(default_factory=list, description="Actionable recommended mitigations")


# Input parsing helper model for ChatOpenAI risk assessment structured output
class AIRiskAssessmentResult(BaseModel):
    risk_level: str = Field(..., description="Risk level (Low, Medium, High, or Critical)")
    risk_score: float = Field(..., description="Risk score from 0.0 to 10.0")
    explanation: str = Field(..., description="A short, concise explanation of the security risks")
    recommended_actions: List[str] = Field(..., description="List of actionable recommendations to reduce the risk")


# --- Report Generation Schemas ---

class ReportRequest(BaseModel):
    type: Optional[AssetType] = Field(None, description="Filter report data by asset type")
    status: Optional[AssetStatus] = Field(None, description="Filter report data by asset status")
    tags: Optional[List[str]] = Field(None, description="Filter report data by tags")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "type": "domain",
                "status": "active",
                "tags": ["production"]
            }
        }
    }


class ReportResponse(BaseModel):
    markdown: str = Field(..., description="Executive summary report in Markdown format")
    json_data: Dict[str, Any] = Field(..., description="Structured inventory and vulnerability details")


# Input parsing helper model for ChatOpenAI report generation structured output
class AIReportResult(BaseModel):
    markdown: str = Field(..., description="Beautifully formatted executive summary Markdown report")
    recommendations: List[str] = Field(..., description="Actionable security recommendations")


# --- AI Structured Query Filters ---

class AssetFilter(BaseModel):
    is_supported: bool = Field(
        ...,
        description="True if the request is an asset search query that can be resolved. False if the query is unrelated, malicious, or unsupported."
    )
    reasoning: str = Field(
        ...,
        description="Explanation of how the query maps to the filters or why it is unsupported."
    )
    type: Optional[AssetType] = Field(None, description="Filter by asset type")
    status: Optional[AssetStatus] = Field(None, description="Filter by asset status")
    value_contains: Optional[str] = Field(None, description="Case-insensitive substring search for the asset value")
    tags: Optional[List[str]] = Field(None, description="Filter assets that have all of these tag names")
    source: Optional[str] = Field(None, description="Filter by asset discovery source")
    metadata_filters: Optional[Dict[str, Any]] = Field(
        None,
        description="Filter by metadata JSON fields, e.g. {'port': 80} or {'issuer': 'Let\'s Encrypt'}"
    )
