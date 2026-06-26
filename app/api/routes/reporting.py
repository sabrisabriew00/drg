"""Financial reporting routes."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services import reporting_service
from app.services import export_service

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


@router.get("/profit-loss/export")
def export_profit_loss(
    start_date: date,
    end_date: date,
    format: str = "excel",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = reporting_service.profit_and_loss(db, current_user.org_id, start_date, end_date)
    if isinstance(data, dict):
        data_dict = data
    else:
        data_dict = data.model_dump() if hasattr(data, "model_dump") else dict(data)

    if format == "pdf":
        content = export_service.export_to_pdf(data_dict, "profit_loss")
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=profit-loss-{start_date}-{end_date}.pdf"},
        )
    else:
        content = export_service.export_to_excel(data_dict, "profit_loss")
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=profit-loss-{start_date}-{end_date}.xlsx"},
        )


@router.get("/cash-flow/export")
def export_cash_flow(
    start_date: date,
    end_date: date,
    format: str = "excel",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = reporting_service.cash_flow_statement(db, current_user.org_id, start_date, end_date)
    if isinstance(data, dict):
        data_dict = data
    else:
        data_dict = data.model_dump() if hasattr(data, "model_dump") else dict(data)

    if format == "pdf":
        content = export_service.export_to_pdf(data_dict, "cash_flow")
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=cash-flow-{start_date}-{end_date}.pdf"},
        )
    else:
        content = export_service.export_to_excel(data_dict, "cash_flow")
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=cash-flow-{start_date}-{end_date}.xlsx"},
        )
