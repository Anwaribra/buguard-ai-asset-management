import uuid
from typing import List, Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.relationship import Relationship
from app.schemas.relationship import RelationshipCreate


class RelationshipRepository:
    """
    Handles database operations for asset Relationships.
    Encapsulates raw query logic from the service layer.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, relationship_id: uuid.UUID) -> Optional[Relationship]:
        """
        Retrieve a relationship by its UUID.
        """
        return self.db.query(Relationship).filter(Relationship.id == relationship_id).first()

    def list_relationships(self, skip: int = 0, limit: int = 100) -> List[Relationship]:
        """
        List relationships with pagination.
        """
        return self.db.query(Relationship).offset(skip).limit(limit).all()

    def get_by_asset_id(self, asset_id: uuid.UUID) -> List[Relationship]:
        """
        Get all relationships where the specified asset is either the source or the target.
        """
        return self.db.query(Relationship).filter(
            or_(
                Relationship.source_asset_id == asset_id,
                Relationship.target_asset_id == asset_id
            )
        ).all()

    def create(self, relationship_in: RelationshipCreate) -> Relationship:
        """
        Create a new relationship.
        """
        db_obj = Relationship(
            id=uuid.uuid4(),
            source_asset_id=relationship_in.source_asset_id,
            target_asset_id=relationship_in.target_asset_id,
            relationship_type=relationship_in.relationship_type
        )
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def delete(self, relationship_id: uuid.UUID) -> bool:
        """
        Delete a relationship. Returns True if successful.
        """
        db_obj = self.get_by_id(relationship_id)
        if db_obj:
            self.db.delete(db_obj)
            self.db.commit()
            return True
        return False

    def exists(self, source_id: uuid.UUID, target_id: uuid.UUID, relationship_type: str) -> bool:
        """
        Check if a unique connection between two assets already exists.
        """
        return self.db.query(Relationship).filter(
            Relationship.source_asset_id == source_id,
            Relationship.target_asset_id == target_id,
            Relationship.relationship_type == relationship_type
        ).first() is not None
