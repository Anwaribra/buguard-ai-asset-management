import uuid
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.asset import Asset, AssetType, AssetStatus
from app.repositories.asset_repository import AssetRepository
from app.schemas.asset import AssetCreate, AssetUpdate


class AssetService:
    """
    Business service layer managing Asset-related business rules and validation.
    """

    def __init__(self, db: Session) -> None:
        self.db = db
        self.asset_repo = AssetRepository(db)

    def get_asset(self, asset_id: uuid.UUID) -> Optional[Asset]:
        """
        Get an asset by its ID.
        """
        return self.asset_repo.get_by_id(asset_id)

    def list_assets(
        self,
        type: Optional[AssetType] = None,
        status: Optional[AssetStatus] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[Asset]:
        """
        List assets with pagination.
        """
        return self.asset_repo.list_assets(type=type, status=status, skip=skip, limit=limit)

    def create_asset(self, asset_in: AssetCreate) -> Asset:
        """
        Create a new asset. Enforces business uniqueness rules (type + value).
        """
        existing = self.asset_repo.get_by_type_and_value(asset_in.type, asset_in.value)
        if existing:
            raise ValueError(f"Asset with type '{asset_in.type.value}' and value '{asset_in.value}' already exists.")
        
        return self.asset_repo.create(asset_in)

    def update_asset(self, asset_id: uuid.UUID, asset_in: AssetUpdate) -> Optional[Asset]:
        """
        Update an asset's attributes if it exists.
        """
        asset_db = self.asset_repo.get_by_id(asset_id)
        if not asset_db:
            return None

        # Enforce type + value uniqueness if they are changing
        if asset_in.type is not None or asset_in.value is not None:
            new_type = asset_in.type if asset_in.type is not None else asset_db.type
            new_value = asset_in.value if asset_in.value is not None else asset_db.value
            if new_type != asset_db.type or new_value != asset_db.value:
                existing = self.asset_repo.get_by_type_and_value(new_type, new_value)
                if existing:
                    raise ValueError(f"An asset with type '{new_type.value}' and value '{new_value}' already exists.")

        return self.asset_repo.update(asset_db, asset_in)

    def delete_asset(self, asset_id: uuid.UUID) -> bool:
        """
        Delete an asset.
        """
        return self.asset_repo.delete(asset_id)
