import uuid
from datetime import datetime
from enum import Enum
from typing import List, Dict, Any, TYPE_CHECKING

from sqlalchemy import String, DateTime, Table, ForeignKey, Column, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.relationship import Relationship


class AssetType(str, Enum):
    DOMAIN = "domain"
    SUBDOMAIN = "subdomain"
    IP_ADDRESS = "ip_address"
    SERVICE = "service"
    CERTIFICATE = "certificate"
    TECHNOLOGY = "technology"


class AssetStatus(str, Enum):
    ACTIVE = "active"
    STALE = "stale"
    ARCHIVED = "archived"


# Many-to-Many Association Table
asset_tag_association = Table(
    "asset_tag",
    Base.metadata,
    Column(
        "asset_id",
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        primary_key=True
    ),
    Column(
        "tag_id",
        UUID(as_uuid=True),
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True
    )
)


class Tag(Base):
    """
    Tag model for labeling assets (many-to-many relationship).
    """
    __tablename__ = "tags"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    # Relationships
    assets: Mapped[List["Asset"]] = relationship(
        secondary=asset_tag_association,
        back_populates="tags"
    )


class Asset(Base):
    """
    Asset model representing items in the Asset Management System.
    """
    __tablename__ = "assets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    type: Mapped[AssetType] = mapped_column(
        SQLEnum(AssetType, name="asset_type_enum", native_enum=False),
        nullable=False,
        index=True
    )
    value: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
        index=True
    )
    status: Mapped[AssetStatus] = mapped_column(
        SQLEnum(AssetStatus, name="asset_status_enum", native_enum=False),
        nullable=False,
        default=AssetStatus.ACTIVE,
        index=True
    )
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        index=True
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        index=True
    )
    source: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    # Relationships
    tags: Mapped[List[Tag]] = relationship(
        secondary=asset_tag_association,
        back_populates="assets"
    )

    relationships_as_source: Mapped[List["Relationship"]] = relationship(
        "Relationship",
        foreign_keys="[Relationship.source_asset_id]",
        back_populates="source_asset",
        cascade="all, delete-orphan"
    )

    relationships_as_target: Mapped[List["Relationship"]] = relationship(
        "Relationship",
        foreign_keys="[Relationship.target_asset_id]",
        back_populates="target_asset",
        cascade="all, delete-orphan"
    )
