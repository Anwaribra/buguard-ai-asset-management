import uuid
import json
import time
from datetime import datetime
from typing import List, Dict, Any
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from langchain_core.output_parsers import PydanticOutputParser

from app.models.asset import Asset, AssetType, AssetStatus
from app.models.relationship import Relationship
from app.core.logging import logger
from app.schemas.ai_schema import (
    AIQueryResponse,
    AICategorizeRequest,
    AICategorizeResponse,
    AICategorizationResult,
    AIRiskRequest,
    AIRiskAssessmentResponse,
    AIRiskAssessmentResult,
    ReportRequest,
    ReportResponse,
    AIReportResult,
    AssetFilter
)
from app.schemas.asset import AssetResponse
from app.services.asset_service import AssetService
from app.services.relationship_service import RelationshipService
from app.ai.chains import (
    get_query_chain,
    get_risk_assessment_chain,
    get_categorization_chain,
    get_report_chain
)


class AIService:
    """
    AI business service layer.
    Coordinates database information with LangChain components to perform
    cognitive analysis (risk assessment, natural language querying, classification).
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.asset_service = AssetService(db)
        self.relationship_service = RelationshipService(db)

    def query_assets_semantically(self, query: str) -> AIQueryResponse:
        """
        Execute a semantic query over assets and relationships using LangChain.
        """
        logger.info(f"API Request: Semantic Query - Prompt: '{query}'")
        
        # 1. Gracefully handle empty database
        db_start = time.perf_counter()
        total_assets = self.db.query(Asset).count()
        db_time = time.perf_counter() - db_start
        logger.info(f"Database Execution: Counted assets in {db_time:.3f}s. Total = {total_assets}")
        
        if total_assets == 0:
            return AIQueryResponse(
                query=query,
                result_summary="The asset database is currently empty. Please import data before querying.",
                matched_assets=[]
            )

        # 2. Setup LangChain query translation sequence
        try:
            chain = get_query_chain()
            parser = PydanticOutputParser(pydantic_object=AssetFilter)
            format_instructions = parser.get_format_instructions()
        except Exception as e:
            logger.error(f"Error initializing AI search chain: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize AI search chain: {str(e)}"
            )

        # 3. Call OpenAI / LangChain interpreter
        logger.info(f"Prompt Execution: Translating query '{query}'")
        ai_start = time.perf_counter()
        try:
            structured_filter: AssetFilter = chain.invoke({
                "user_query": query,
                "format_instructions": format_instructions
            })
        except Exception as e:
            logger.error(f"OpenAI service error: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"OpenAI service error: {str(e)}"
            )
        ai_time = time.perf_counter() - ai_start
        logger.info(f"AI Execution Time: Query parsed in {ai_time:.3f}s")

        # 4. Handle invalid prompt or unsupported request
        if not structured_filter.is_supported:
            logger.warning(f"Unsupported request: {structured_filter.reasoning}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported request: {structured_filter.reasoning}"
            )

        # 5. Execute DB query using SQLAlchemy through repositories
        db_query_start = time.perf_counter()
        try:
            assets_db = self.asset_service.asset_repo.list_assets(filters=structured_filter)
        except Exception as e:
            logger.error(f"Database execution error: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Database query execution error: {str(e)}"
            )
        db_query_time = time.perf_counter() - db_query_start
        logger.info(f"Database Execution: Fetched {len(assets_db)} assets in {db_query_time:.3f}s")

        # 6. Format and return response
        matched_assets = [AssetResponse.model_validate(asset) for asset in assets_db]
        
        result_summary = (
            f"Found {len(matched_assets)} asset(s). "
            f"Applied filters: {structured_filter.reasoning}"
        )
        if not matched_assets:
            result_summary = f"No assets found matching your request. Applied filters: {structured_filter.reasoning}"

        return AIQueryResponse(
            query=query,
            result_summary=result_summary,
            matched_assets=matched_assets
        )

    def assess_asset_risk(self, asset_id: uuid.UUID) -> AIRiskAssessmentResponse:
        """
        Assess risk of an asset considering its criticality and relationships to other assets.
        """
        logger.info(f"API Request: Risk Assessment - Asset ID: {asset_id}")

        # 1. Load asset from database
        db_start = time.perf_counter()
        asset = self.asset_service.asset_repo.get_by_id(asset_id)
        if not asset:
            logger.warning(f"Asset ID {asset_id} not found for risk assessment")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Asset with ID {asset_id} not found."
            )

        # 2. Load relationships
        relationships = self.relationship_service.get_relationships_for_asset(asset_id)
        db_time = time.perf_counter() - db_start
        logger.info(f"Database Execution: Loaded asset and {len(relationships)} connections in {db_time:.3f}s")

        # Format connections context
        rel_lines = []
        for r in relationships:
            rel_lines.append(
                f"- Connection ID: {r.id}, Type: '{r.relationship_type}', "
                f"Source ID: {r.source_asset_id}, Target ID: {r.target_asset_id}"
            )
        rel_context = "\n".join(rel_lines) if rel_lines else "No direct connections found."

        # 3. Setup LangChain Risk Chain
        try:
            chain = get_risk_assessment_chain()
            parser = PydanticOutputParser(pydantic_object=AIRiskAssessmentResult)
            format_instructions = parser.get_format_instructions()
        except Exception as e:
            logger.error(f"Error initializing AI risk chain: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize AI risk chain: {str(e)}"
            )

        # 4. Invoke risk assessment
        logger.info(f"Prompt Execution: Evaluating risk factors for asset '{asset.value}'")
        ai_start = time.perf_counter()
        try:
            result: AIRiskAssessmentResult = chain.invoke({
                "asset_id": str(asset.id),
                "asset_type": asset.type.value,
                "asset_value": asset.value,
                "asset_status": asset.status.value,
                "asset_source": asset.source,
                "asset_metadata": json.dumps(asset.metadata_json),
                "asset_tags": ", ".join([t.name for t in asset.tags]),
                "asset_relationships": rel_context,
                "format_instructions": format_instructions
            })
        except Exception as e:
            logger.error(f"OpenAI service error in risk evaluation: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"OpenAI service error: {str(e)}"
            )
        ai_time = time.perf_counter() - ai_start
        logger.info(f"AI Execution Time: Risk assessment evaluated in {ai_time:.3f}s")

        return AIRiskAssessmentResponse(
            asset_id=asset.id,
            risk_level=result.risk_level,
            risk_score=result.risk_score,
            explanation=result.explanation,
            recommended_actions=result.recommended_actions
        )

    def categorize_asset_type(self, asset_id: uuid.UUID) -> AICategorizeResponse:
        """
        Use LLM capabilities to classify/categorize an asset based on metadata and tags.
        Saves enrichment results back to PostgreSQL.
        """
        logger.info(f"API Request: Asset Categorization - Asset ID: {asset_id}")

        # 1. Load asset from DB
        db_start = time.perf_counter()
        asset = self.asset_service.asset_repo.get_by_id(asset_id)
        if not asset:
            logger.warning(f"Asset ID {asset_id} not found for categorization")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Asset with ID {asset_id} not found."
            )
        db_time = time.perf_counter() - db_start
        logger.info(f"Database Execution: Loaded asset in {db_time:.3f}s")

        # 2. Setup Categorization Chain
        try:
            chain = get_categorization_chain()
            parser = PydanticOutputParser(pydantic_object=AICategorizationResult)
            format_instructions = parser.get_format_instructions()
        except Exception as e:
            logger.error(f"Error initializing AI categorization chain: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize AI categorization chain: {str(e)}"
            )

        # 3. Call OpenAI model
        logger.info(f"Prompt Execution: Categorizing asset '{asset.value}'")
        ai_start = time.perf_counter()
        try:
            result: AICategorizationResult = chain.invoke({
                "asset_type": asset.type.value,
                "asset_value": asset.value,
                "asset_tags": ", ".join([t.name for t in asset.tags]),
                "asset_metadata": json.dumps(asset.metadata_json),
                "format_instructions": format_instructions
            })
        except Exception as e:
            logger.error(f"OpenAI service error in categorization: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"OpenAI service error: {str(e)}"
            )
        ai_time = time.perf_counter() - ai_start
        logger.info(f"AI Execution Time: Asset categorized in {ai_time:.3f}s")

        # 4. Save enrichment results back into PostgreSQL
        db_write_start = time.perf_counter()
        try:
            # Update tags to include environment (Production, Staging, Development)
            env_tag = result.environment.strip().lower()
            if env_tag:
                existing_tags = {t.name for t in asset.tags}
                if env_tag not in existing_tags:
                    tag_obj = self.asset_service.asset_repo.get_or_create_tag(env_tag)
                    asset.tags.append(tag_obj)

            # Enrich metadata_json with suggested metadata, inferred criticality & category
            metadata = dict(asset.metadata_json or {})
            metadata["inferred_category"] = result.category
            metadata["inferred_criticality"] = result.criticality
            if result.suggested_metadata:
                metadata.update(result.suggested_metadata)
            
            asset.metadata_json = metadata

            self.db.add(asset)
            self.db.commit()
            self.db.refresh(asset)
        except Exception as e:
            self.db.rollback()
            logger.error(f"Database write error during categorization save: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save enrichment details to database: {str(e)}"
            )
        db_write_time = time.perf_counter() - db_write_start
        logger.info(f"Database Execution: Enrichment results committed in {db_write_time:.3f}s")

        return AICategorizeResponse(
            asset_id=asset.id,
            environment=result.environment,
            category=result.category,
            criticality=result.criticality,
            suggested_metadata=result.suggested_metadata,
            reasoning=result.reasoning
        )

    def generate_executive_report(self, filters: ReportRequest) -> ReportResponse:
        """
        Query and aggregate data from PostgreSQL, then pass to LLM to formulate report.
        """
        logger.info(f"API Request: Report Generation - Filters: type={filters.type}, status={filters.status}, tags={filters.tags}")

        # 1. Fetch matching assets from database
        db_start = time.perf_counter()
        db_filters = AssetFilter(
            is_supported=True,
            reasoning="Executive report compilation",
            type=filters.type,
            status=filters.status,
            tags=filters.tags
        )
        assets = self.asset_service.asset_repo.list_assets(filters=db_filters, limit=1000)

        # 2. Check for empty database or no matches
        if not assets:
            db_time = time.perf_counter() - db_start
            logger.info(f"Database Execution: No matching assets found in {db_time:.3f}s")
            return ReportResponse(
                markdown="## Executive Asset Report\n\nNo matching assets found in the database for the given filters.",
                json_data={
                    "total_assets": 0,
                    "counts_by_type": {},
                    "counts_by_status": {},
                    "total_relationships": 0,
                    "relationships_by_type": {},
                    "expired_certificates": [],
                    "exposed_services": [],
                    "outdated_technologies": [],
                    "high_risk_assets_under_review": []
                }
            )

        # 3. Calculate exact aggregates (Guarantees zero-fabrication/guardrails)
        counts_by_type: Dict[str, int] = {}
        counts_by_status: Dict[str, int] = {}
        expired_certs: List[str] = []
        exposed_services: List[str] = []
        outdated_tech: List[str] = []
        high_risk_assets: List[str] = []

        asset_ids = {a.id for a in assets}

        for a in assets:
            # Type and status counts
            counts_by_type[a.type.value] = counts_by_type.get(a.type.value, 0) + 1
            counts_by_status[a.status.value] = counts_by_status.get(a.status.value, 0) + 1

            # Inferred high risk assets
            criticality = a.metadata_json.get("inferred_criticality")
            if criticality in ("High", "Critical"):
                high_risk_assets.append(a.value)

            # Analyze certificates
            if a.type == AssetType.CERTIFICATE:
                exp_str = a.metadata_json.get("expiration_date") or a.metadata_json.get("expiration")
                if exp_str:
                    try:
                        exp_date = datetime.fromisoformat(exp_str.replace("Z", "+00:00"))
                        # Compare with mock test time
                        if exp_date < datetime.utcnow():
                            expired_certs.append(a.value)
                    except Exception:
                        pass

            # Analyze services
            if a.type == AssetType.SERVICE:
                port = a.metadata_json.get("port")
                exposed_services.append(f"{a.value} (Port {port})" if port else a.value)

            # Analyze outdated tech
            if a.type == AssetType.TECHNOLOGY:
                version = a.metadata_json.get("version")
                outdated_tech.append(f"{a.value} (Version {version})" if version else a.value)

        relationships_all = self.db.query(Relationship).all()
        
        filtered_rels = [
            r for r in relationships_all 
            if r.source_asset_id in asset_ids and r.target_asset_id in asset_ids
        ]
        
        rels_by_type: Dict[str, int] = {}
        for r in filtered_rels:
            rels_by_type[r.relationship_type] = rels_by_type.get(r.relationship_type, 0) + 1

        db_time = time.perf_counter() - db_start
        logger.info(f"Database Execution: Compiled aggregates in {db_time:.3f}s")

        # Compile metrics JSON
        inventory_metrics = {
            "total_assets": len(assets),
            "counts_by_type": counts_by_type,
            "counts_by_status": counts_by_status,
            "total_relationships": len(filtered_rels),
            "relationships_by_type": rels_by_type,
            "expired_certificates": expired_certs,
            "exposed_services": exposed_services,
            "outdated_technologies": outdated_tech,
            "high_risk_assets_under_review": high_risk_assets
        }

        # 4. Setup Reporting Chain
        try:
            chain = get_report_chain()
            parser = PydanticOutputParser(pydantic_object=AIReportResult)
            format_instructions = parser.get_format_instructions()
        except Exception as e:
            logger.error(f"Error initializing AI report chain: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to initialize AI report chain: {str(e)}"
            )

        # 5. Invoke Report Chain
        logger.info("Prompt Execution: Rendering executive summary report Markdown via LLM")
        ai_start = time.perf_counter()
        try:
            result: AIReportResult = chain.invoke({
                "inventory_metrics": json.dumps(inventory_metrics),
                "format_instructions": format_instructions
            })
        except Exception as e:
            logger.error(f"OpenAI service error in report generation: {str(e)}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"OpenAI service error: {str(e)}"
            )
        ai_time = time.perf_counter() - ai_start
        logger.info(f"AI Execution Time: Executive report structured in {ai_time:.3f}s")

        return ReportResponse(
            markdown=result.markdown,
            json_data=inventory_metrics
        )
