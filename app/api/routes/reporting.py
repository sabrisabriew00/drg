"""Financial reporting routes."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services import reporting_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/profit-loss")
def profit_loss(start_date: date, end_date: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reporting_service.profit_and_loss(db, current_user.org_id, start_date, end_date)


@router.get("/balance-sheet")
def balance_sheet(as_of: date | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reporting_service.balance_sheet(db, current_user.org_id, as_of or date.today())


@router.get("/cash-flow")
def cash_flow(start_date: date, end_date: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reporting_service.cash_flow_statement(db, current_user.org_id, start_date, end_date)


@router.get("/revenue")
def revenue(start_date: date, end_date: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reporting_service.revenue_report(db, current_user.org_id, start_date, end_date)


@router.get("/expenses")
def expenses(start_date: date, end_date: date, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reporting_service.expense_report(db, current_user.org_id, start_date, end_date)
