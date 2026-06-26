import uuid
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.relationship import Relationship
from app.repositories.relationship_repository import RelationshipRepository
from app.repositories.asset_repository import AssetRepository
from app.schemas.relationship import RelationshipCreate


class RelationshipService:
    """
    Business service layer managing Relationship-related business rules.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.relationship_repo = RelationshipRepository(db)
        self.asset_repo = AssetRepository(db)

    def get_relationship(self, relationship_id: uuid.UUID) -> Optional[Relationship]:
        """
        Get a relationship by ID.
        """
        return self.relationship_repo.get_by_id(relationship_id)

    def list_relationships(self, skip: int = 0, limit: int = 100) -> List[Relationship]:
        """
        List all relationships.
        """
        return self.relationship_repo.list_relationships(skip=skip, limit=limit)

    def create_relationship(self, relationship_in: RelationshipCreate) -> Relationship:
        """
        Create a relationship between two assets.
        Validates that both assets exist, prevents circularity, and avoids duplicate links.
        """
        if relationship_in.source_asset_id == relationship_in.target_asset_id:
            raise ValueError("Cannot link an asset to itself (circular reference).")

        source_asset = self.asset_repo.get_by_id(relationship_in.source_asset_id)
        if not source_asset:
            raise ValueError(f"Source asset with ID {relationship_in.source_asset_id} does not exist.")

        target_asset = self.asset_repo.get_by_id(relationship_in.target_asset_id)
        if not target_asset:
            raise ValueError(f"Target asset with ID {relationship_in.target_asset_id} does not exist.")

        if self.relationship_repo.exists(
            relationship_in.source_asset_id,
            relationship_in.target_asset_id,
            relationship_in.relationship_type
        ):
            raise ValueError("This relationship already exists between the specified assets.")

        return self.relationship_repo.create(relationship_in)

    def delete_relationship(self, relationship_id: uuid.UUID) -> bool:
        """
        Delete a relationship.
        """
        return self.relationship_repo.delete(relationship_id)

    def get_relationships_for_asset(self, asset_id: uuid.UUID) -> List[Relationship]:
        """
        Get all connections related to an asset.
        """
        return self.relationship_repo.get_by_asset_id(asset_id)
