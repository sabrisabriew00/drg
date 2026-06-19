"""Endpoints for stock movements and stock level queries."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.stock import StockMovement
from app.schemas.stock import (
    StockLevelRead,
    StockMovementCreate,
    StockMovementRead,
)
from app.services import stock_service
from app.services.stock_service import StockError

router = APIRouter(prefix="/stock", tags=["stock"])


@router.post(
    "/movements",
    response_model=StockMovementRead,
    status_code=status.HTTP_201_CREATED,
)
def create_movement(payload: StockMovementCreate, db: Session = Depends(get_db)):
    try:
        return stock_service.apply_movement(db, payload)
    except StockError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/movements", response_model=list[StockMovementRead])
def list_movements(
    product_id: int | None = None,
    warehouse_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(StockMovement)
    if product_id is not None:
        query = query.filter(StockMovement.product_id == product_id)
    if warehouse_id is not None:
        query = query.filter(StockMovement.warehouse_id == warehouse_id)
    return (
        query.order_by(StockMovement.id.desc()).offset(skip).limit(limit).all()
    )


@router.get("/levels", response_model=list[StockLevelRead])
def list_levels(
    product_id: int | None = None,
    warehouse_id: int | None = None,
    db: Session = Depends(get_db),
):
    return stock_service.get_levels(
        db, product_id=product_id, warehouse_id=warehouse_id
    )
