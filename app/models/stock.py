"""Stock level (on-hand quantity) and stock movement (audit trail) models."""

from __future__ import annotations

import enum
from typing import Optional

from sqlalchemy import (
    Enum,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin


class MovementType(str, enum.Enum):
    """Kinds of stock movement."""

    IN = "IN"  # receipt / increase
    OUT = "OUT"  # issue / decrease
    ADJUSTMENT = "ADJUSTMENT"  # signed correction (can be + or -)
    TRANSFER = "TRANSFER"  # move between two warehouses


class StockLevel(TimestampMixin, Base):
    """Current on-hand quantity of a product in a warehouse."""

    __tablename__ = "stock_levels"
    __table_args__ = (
        UniqueConstraint("product_id", "warehouse_id", name="uq_product_warehouse"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quantity: Mapped[float] = mapped_column(
        Numeric(14, 3), nullable=False, default=0
    )

    product: Mapped["Product"] = relationship(  # noqa: F821
        "Product", back_populates="stock_levels"
    )
    warehouse: Mapped["Warehouse"] = relationship(  # noqa: F821
        "Warehouse", back_populates="stock_levels"
    )


class StockMovement(TimestampMixin, Base):
    """Immutable audit record of every stock change."""

    __tablename__ = "stock_movements"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Destination warehouse for TRANSFER movements only.
    dest_warehouse_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE")
    )
    type: Mapped[MovementType] = mapped_column(
        Enum(MovementType, native_enum=False, length=20), nullable=False
    )
    # Signed change applied to the source warehouse stock level.
    quantity: Mapped[float] = mapped_column(Numeric(14, 3), nullable=False)
    reference: Mapped[Optional[str]] = mapped_column(String(120))
    note: Mapped[Optional[str]] = mapped_column(String(500))

    product: Mapped["Product"] = relationship("Product")  # noqa: F821
