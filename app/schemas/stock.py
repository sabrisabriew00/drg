"""Pydantic schemas for stock levels and stock movements."""

from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.stock import MovementType


class StockLevelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    warehouse_id: int
    quantity: Decimal
    updated_at: datetime


class StockMovementCreate(BaseModel):
    product_id: int
    warehouse_id: int
    type: MovementType
    # Always supplied as a positive magnitude; the service applies the sign.
    # For ADJUSTMENT the value may be negative to decrease stock.
    quantity: Decimal = Field(..., description="Movement magnitude")
    dest_warehouse_id: Optional[int] = Field(
        None, description="Destination warehouse (required for TRANSFER)"
    )
    reference: Optional[str] = Field(None, max_length=120)
    note: Optional[str] = Field(None, max_length=500)

    @model_validator(mode="after")
    def _validate(self) -> "StockMovementCreate":
        if self.type is MovementType.TRANSFER:
            if self.dest_warehouse_id is None:
                raise ValueError("dest_warehouse_id is required for TRANSFER")
            if self.dest_warehouse_id == self.warehouse_id:
                raise ValueError("dest_warehouse_id must differ from warehouse_id")
        if self.type is MovementType.ADJUSTMENT:
            if self.quantity == 0:
                raise ValueError("ADJUSTMENT quantity must be non-zero")
        else:
            if self.quantity <= 0:
                raise ValueError("quantity must be positive for this movement type")
        return self


class StockMovementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    warehouse_id: int
    dest_warehouse_id: Optional[int]
    type: MovementType
    quantity: Decimal
    reference: Optional[str]
    note: Optional[str]
    created_at: datetime
