"""Invoice CRUD, status tracking, reminders, recurring generation."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.invoice import Invoice, InvoiceLineItem, InvoiceStatus


def _compute_invoice_totals(line_items: list[dict]) -> tuple[Decimal, Decimal, Decimal]:
    subtotal = Decimal("0")
    tax = Decimal("0")
    for item in line_items:
        qty = Decimal(str(item.get("quantity", 1)))
        price = Decimal(str(item["unit_price"]))
        tax_rate = Decimal(str(item.get("tax_rate", 0))) / 100
        discount_rate = Decimal(str(item.get("discount_rate", 0))) / 100
        line = qty * price * (1 - discount_rate)
        subtotal += line
        tax += line * tax_rate
    return subtotal, tax, subtotal + tax


def create_invoice(
    db: Session,
    org_id: str,
    contact_id: str | None,
    invoice_number: str,
    issue_date: date,
    due_date: date,
    line_items_data: list[dict],
    currency: str = "USD",
    notes: str | None = None,
    terms: str | None = None,
    is_recurring: bool = False,
    recurrence_interval: str | None = None,
) -> Invoice:
    subtotal, tax, total = _compute_invoice_totals(line_items_data)

    invoice = Invoice(
        org_id=org_id,
        contact_id=contact_id,
        invoice_number=invoice_number,
        issue_date=issue_date,
        due_date=due_date,
        subtotal=subtotal,
        tax_amount=tax,
        total=total,
        currency=currency,
        notes=notes,
        terms=terms,
        is_recurring=is_recurring,
        recurrence_interval=recurrence_interval,
        next_recurrence_date=_next_recurrence(issue_date, recurrence_interval) if is_recurring else None,
    )
    db.add(invoice)
    db.flush()

    for i, item_data in enumerate(line_items_data):
        qty = Decimal(str(item_data.get("quantity", 1)))
        price = Decimal(str(item_data["unit_price"]))
        tax_rate = Decimal(str(item_data.get("tax_rate", 0))) / 100
        discount_rate = Decimal(str(item_data.get("discount_rate", 0))) / 100
        line_total = qty * price * (1 - discount_rate)

        item = InvoiceLineItem(
            invoice_id=invoice.id,
            description=item_data["description"],
            quantity=qty,
            unit_price=price,
            tax_rate=tax_rate * 100,
            discount_rate=discount_rate * 100,
            total=line_total,
            sort_order=i,
        )
        db.add(item)

    db.commit()
    db.refresh(invoice)
    return invoice


def _next_recurrence(from_date: date, interval: str | None) -> date | None:
    if not interval:
        return None
    intervals = {
        "weekly": timedelta(weeks=1),
        "biweekly": timedelta(weeks=2),
        "monthly": timedelta(days=30),
        "quarterly": timedelta(days=91),
        "annually": timedelta(days=365),
    }
    delta = intervals.get(interval)
    return from_date + delta if delta else None


def update_invoice_status(db: Session, invoice_id: str, status: InvoiceStatus, amount_paid: Decimal | None = None) -> Invoice:
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Invoice not found")
    invoice.status = status
    if amount_paid is not None:
        invoice.amount_paid = amount_paid
        if amount_paid >= invoice.total:
            invoice.status = InvoiceStatus.paid
        elif amount_paid > 0:
            invoice.status = InvoiceStatus.partial
    db.commit()
    db.refresh(invoice)
    return invoice


def get_overdue_invoices(db: Session, org_id: str) -> list[Invoice]:
    today = date.today()
    invoices = db.query(Invoice).filter(
        Invoice.org_id == org_id,
        Invoice.status.in_([InvoiceStatus.sent, InvoiceStatus.partial]),
        Invoice.due_date < today,
    ).all()
    for inv in invoices:
        inv.status = InvoiceStatus.overdue
    db.commit()
    return invoices


def generate_recurring_invoices(db: Session, org_id: str) -> list[Invoice]:
    """Create due recurring invoices (call from a scheduled job)."""
    today = date.today()
    templates = db.query(Invoice).filter(
        Invoice.org_id == org_id,
        Invoice.is_recurring == True,  # noqa: E712
        Invoice.next_recurrence_date <= today,
    ).all()

    new_invoices: list[Invoice] = []
    for tmpl in templates:
        items = [
            {
                "description": li.description,
                "quantity": float(li.quantity),
                "unit_price": float(li.unit_price),
                "tax_rate": float(li.tax_rate),
                "discount_rate": float(li.discount_rate),
            }
            for li in tmpl.line_items
        ]
        new_inv = create_invoice(
            db=db,
            org_id=org_id,
            contact_id=tmpl.contact_id,
            invoice_number=f"{tmpl.invoice_number}-R{today.strftime('%Y%m%d')}",
            issue_date=today,
            due_date=today + (tmpl.due_date - tmpl.issue_date),
            line_items_data=items,
            currency=tmpl.currency,
            notes=tmpl.notes,
            terms=tmpl.terms,
            is_recurring=False,
        )
        tmpl.next_recurrence_date = _next_recurrence(today, tmpl.recurrence_interval)
        new_invoices.append(new_inv)

    db.commit()
    return new_invoices
