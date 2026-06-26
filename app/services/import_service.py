import uuid
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.orm import Session

from app.models.asset import AssetStatus
from app.schemas.asset import AssetCreate
from app.schemas.relationship import RelationshipCreate
from app.schemas.import_schema import BulkImportResponse
from app.services.asset_service import AssetService
from app.services.relationship_service import RelationshipService


class ImportService:
    """
    Service responsible for importing bulk data, handling idempotency,
    and deduplicating assets/relationships during bulk ingestion.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.asset_service = AssetService(db)
        self.relationship_service = RelationshipService(db)

    def import_bulk_data(self, import_data: Dict[str, Any]) -> BulkImportResponse:
        """
        Ingest a batch of assets and relationships.
        Performs validation, deduplication, and transactional commits per record.
        """
        assets_data = import_data.get("assets", [])
        relationships_data = import_data.get("relationships", [])

        total_records = len(assets_data) + len(relationships_data)
        imported_count = 0
        updated_count = 0
        skipped_count = 0
        validation_errors: List[str] = []

        # --- Process Assets ---
        for asset_dict in assets_data:
            try:
                # 1. Validate record using Pydantic
                asset_create = AssetCreate.model_validate(asset_dict)
            except Exception as e:
                validation_errors.append(f"Asset validation error: {str(e)}")
                skipped_count += 1
                continue

            try:
                # 2. Check if asset already exists (same type + value)
                existing_asset = self.asset_service.asset_repo.get_by_type_and_value(
                    asset_create.type,
                    asset_create.value
                )

                if existing_asset:
                    # Idempotent merge logic
                    # A. Update last_seen
                    existing_asset.last_seen = asset_create.last_seen or datetime.utcnow()

                    # B. Merge metadata
                    merged_metadata = dict(existing_asset.metadata_json or {})
                    if asset_create.metadata_json:
                        merged_metadata.update(asset_create.metadata_json)
                    existing_asset.metadata_json = merged_metadata

                    # C. Merge tags without creating duplicates
                    existing_tags = {tag.name for tag in existing_asset.tags}
                    if asset_create.tags:
                        for tag_name in asset_create.tags:
                            if tag_name not in existing_tags:
                                tag_obj = self.asset_service.asset_repo.get_or_create_tag(tag_name)
                                existing_asset.tags.append(tag_obj)

                    # D. If previously stale, set status back to active
                    if existing_asset.status == AssetStatus.STALE:
                        existing_asset.status = AssetStatus.ACTIVE

                    self.db.add(existing_asset)
                    self.db.commit()
                    self.db.refresh(existing_asset)
                    updated_count += 1
                else:
                    # Create new asset
                    self.asset_service.asset_repo.create(asset_create)
                    imported_count += 1

            except Exception as e:
                self.db.rollback()
                validation_errors.append(f"Database error creating/updating asset '{asset_create.value}': {str(e)}")
                skipped_count += 1

        # --- Process Relationships ---
        for rel_dict in relationships_data:
            try:
                # 1. Validate relationship schema
                rel_create = RelationshipCreate.model_validate(rel_dict)
            except Exception as e:
                validation_errors.append(f"Relationship validation error: {str(e)}")
                skipped_count += 1
                continue

            try:
                # 2. Circular reference validation
                if rel_create.source_asset_id == rel_create.target_asset_id:
                    validation_errors.append(
                        f"Relationship validation error: Asset {rel_create.source_asset_id} cannot link to itself."
                    )
                    skipped_count += 1
                    continue

                # 3. Verify that both source and target assets exist
                source_asset = self.asset_service.asset_repo.get_by_id(rel_create.source_asset_id)
                target_asset = self.asset_service.asset_repo.get_by_id(rel_create.target_asset_id)

                if not source_asset or not target_asset:
                    missing_id = rel_create.source_asset_id if not source_asset else rel_create.target_asset_id
                    validation_errors.append(
                        f"Relationship error: Asset with ID '{missing_id}' does not exist in the database."
                    )
                    skipped_count += 1
                    continue

                # 4. Check if duplicate relationship
                if self.relationship_service.relationship_repo.exists(
                    rel_create.source_asset_id,
                    rel_create.target_asset_id,
                    rel_create.relationship_type
                ):
                    validation_errors.append(
                        f"Relationship skipped: Connection of type '{rel_create.relationship_type}' "
                        f"from {rel_create.source_asset_id} to {rel_create.target_asset_id} already exists."
                    )
                    skipped_count += 1
                    continue

                # 5. Save relationship
                self.relationship_service.relationship_repo.create(rel_create)
                imported_count += 1

            except Exception as e:
                self.db.rollback()
                validation_errors.append(f"Database error writing relationship: {str(e)}")
                skipped_count += 1

        return BulkImportResponse(
            total_records=total_records,
            imported=imported_count,
            updated=updated_count,
            skipped=skipped_count,
            validation_errors=validation_errors
        )
