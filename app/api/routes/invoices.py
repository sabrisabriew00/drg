"""Invoice CRUD and management routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.invoice import Invoice, InvoiceStatus
from app.models.user import User
from app.schemas.accounting import InvoiceCreate, InvoiceResponse, InvoiceStatusUpdate
from app.services.auth_service import get_current_user
from app.services.invoice_service import (
    create_invoice,
    generate_recurring_invoices,
    get_overdue_invoices,
    update_invoice_status,
)

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.get("", response_model=list[InvoiceResponse])
def list_invoices(status: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(Invoice).filter(Invoice.org_id == current_user.org_id)
    if status:
        try:
            q = q.filter(Invoice.status == InvoiceStatus(status))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
    return q.order_by(Invoice.due_date.desc()).all()


@router.post("", response_model=InvoiceResponse, status_code=201)
def create(payload: InvoiceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return create_invoice(
        db=db,
        org_id=current_user.org_id,
        contact_id=payload.contact_id,
        invoice_number=payload.invoice_number,
        issue_date=payload.issue_date,
        due_date=payload.due_date,
        line_items_data=[item.model_dump() for item in payload.line_items],
        currency=payload.currency,
        notes=payload.notes,
        terms=payload.terms,
        is_recurring=payload.is_recurring,
        recurrence_interval=payload.recurrence_interval,
    )


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(invoice_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id, Invoice.org_id == current_user.org_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return inv


@router.patch("/{invoice_id}/status", response_model=InvoiceResponse)
def update_status(invoice_id: str, payload: InvoiceStatusUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        status = InvoiceStatus(payload.status)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {payload.status}")
    return update_invoice_status(db, invoice_id, status, payload.amount_paid)


@router.get("/overdue/list")
def overdue(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_overdue_invoices(db, current_user.org_id)


@router.post("/recurring/generate")
def generate_recurring(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    new_invoices = generate_recurring_invoices(db, current_user.org_id)
    return {"generated": len(new_invoices)}
