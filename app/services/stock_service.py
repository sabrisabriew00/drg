"""Business logic for applying stock movements and querying stock levels.

A stock movement is the single source of truth for inventory changes; the
``StockLevel`` rows are a derived running total that this service keeps in
sync. All changes for one movement happen in a single transaction so the
ledger and the on-hand totals never diverge.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.product import Product
from app.models.stock import MovementType, StockLevel, StockMovement
from app.models.warehouse import Warehouse
from app.schemas.stock import StockMovementCreate


class StockError(Exception):
    """Raised when a stock operation is invalid (e.g. insufficient stock)."""


def _require(db: Session, model, obj_id: int, label: str):
    obj = db.get(model, obj_id)
    if obj is None:
        raise StockError(f"{label} {obj_id} does not exist")
    return obj


def _get_or_create_level(
    db: Session, product_id: int, warehouse_id: int
) -> StockLevel:
    level = db.execute(
        select(StockLevel).where(
            StockLevel.product_id == product_id,
            StockLevel.warehouse_id == warehouse_id,
        )
    ).scalar_one_or_none()
    if level is None:
        level = StockLevel(
            product_id=product_id, warehouse_id=warehouse_id, quantity=Decimal("0")
        )
        db.add(level)
        db.flush()
    return level


def _apply_delta(
    db: Session, product_id: int, warehouse_id: int, delta: Decimal
) -> StockLevel:
    level = _get_or_create_level(db, product_id, warehouse_id)
    new_qty = Decimal(level.quantity) + delta
    if new_qty < 0:
        raise StockError(
            f"Insufficient stock: product {product_id} in warehouse "
            f"{warehouse_id} has {level.quantity}, cannot apply {delta}"
        )
    level.quantity = new_qty
    return level


def apply_movement(db: Session, data: StockMovementCreate) -> StockMovement:
    """Validate and apply a stock movement, updating stock levels.

    Commits the transaction on success. Raises ``StockError`` (and rolls
    back) if the movement is invalid.
    """
    try:
        _require(db, Product, data.product_id, "Product")
        _require(db, Warehouse, data.warehouse_id, "Warehouse")

        quantity = Decimal(data.quantity)

        if data.type is MovementType.IN:
            _apply_delta(db, data.product_id, data.warehouse_id, quantity)
            signed = quantity
        elif data.type is MovementType.OUT:
            _apply_delta(db, data.product_id, data.warehouse_id, -quantity)
            signed = -quantity
        elif data.type is MovementType.ADJUSTMENT:
            # quantity is already signed for adjustments
            _apply_delta(db, data.product_id, data.warehouse_id, quantity)
            signed = quantity
        elif data.type is MovementType.TRANSFER:
            _require(db, Warehouse, data.dest_warehouse_id, "Warehouse")
            _apply_delta(db, data.product_id, data.warehouse_id, -quantity)
            _apply_delta(db, data.product_id, data.dest_warehouse_id, quantity)
            signed = -quantity
        else:  # pragma: no cover - guarded by enum
            raise StockError(f"Unsupported movement type: {data.type}")

        movement = StockMovement(
            product_id=data.product_id,
            warehouse_id=data.warehouse_id,
            dest_warehouse_id=data.dest_warehouse_id,
            type=data.type,
            quantity=signed,
            reference=data.reference,
            note=data.note,
        )
        db.add(movement)
        db.commit()
        db.refresh(movement)
        return movement
    except Exception:
        db.rollback()
        raise


def get_levels(
    db: Session,
    *,
    product_id: int | None = None,
    warehouse_id: int | None = None,
) -> list[StockLevel]:
    stmt = select(StockLevel)
    if product_id is not None:
        stmt = stmt.where(StockLevel.product_id == product_id)
    if warehouse_id is not None:
        stmt = stmt.where(StockLevel.warehouse_id == warehouse_id)
    return list(db.execute(stmt).scalars().all())
