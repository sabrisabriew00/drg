"""Dashboard KPI and summary route."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.invoice import Invoice, InvoiceStatus
from app.models.accounting import Transaction, TransactionType
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services import reporting_service, tax_service
from sqlalchemy import func

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    today = date.today()
    start_of_month = today.replace(day=1)
    start_of_year = today.replace(month=1, day=1)

    pl_month = reporting_service.profit_and_loss(db, current_user.org_id, start_of_month, today)
    pl_ytd = reporting_service.profit_and_loss(db, current_user.org_id, start_of_year, today)

    overdue_count = db.query(func.count(Invoice.id)).filter(
        Invoice.org_id == current_user.org_id,
        Invoice.status == InvoiceStatus.overdue,
    ).scalar()

    overdue_amount = db.query(func.sum(Invoice.total - Invoice.amount_paid)).filter(
        Invoice.org_id == current_user.org_id,
        Invoice.status == InvoiceStatus.overdue,
    ).scalar() or 0.0

    deadlines = tax_service.get_upcoming_deadlines(db, current_user.org_id, 30)

    cash_flow_6m_start = today.replace(day=1)
    from dateutil.relativedelta import relativedelta
    cash_flow_6m_start = cash_flow_6m_start - relativedelta(months=5)
    monthly_cash_flow = reporting_service.cash_flow_statement(db, current_user.org_id, cash_flow_6m_start, today)

    return {
        "current_month": {
            "revenue": pl_month["revenue"]["total"],
            "expenses": pl_month["expenses"]["total"],
            "net_income": pl_month["net_income"],
            "profit_margin": pl_month["profit_margin"],
        },
        "year_to_date": {
            "revenue": pl_ytd["revenue"]["total"],
            "expenses": pl_ytd["expenses"]["total"],
            "net_income": pl_ytd["net_income"],
        },
        "invoices": {
            "overdue_count": overdue_count,
            "overdue_amount": float(overdue_amount),
        },
        "tax_deadlines_next_30_days": deadlines,
        "monthly_cash_flow": monthly_cash_flow["monthly_breakdown"],
    }
