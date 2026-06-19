"""Product (item master) model."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin


class Product(TimestampMixin, Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(1000))
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="pcs")

    cost_price: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, default=0
    )
    sale_price: Mapped[float] = mapped_column(
        Numeric(12, 2), nullable=False, default=0
    )
    reorder_level: Mapped[float] = mapped_column(
        Numeric(12, 3), nullable=False, default=0
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    category_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True
    )

    category: Mapped[Optional["Category"]] = relationship(  # noqa: F821
        "Category", back_populates="products"
    )
    stock_levels: Mapped[list["StockLevel"]] = relationship(  # noqa: F821
        "StockLevel", back_populates="product", cascade="all, delete-orphan"
    )
