"""Bookkeeping: import, categorize, reconcile, dedup, flag transactions."""

import csv
import hashlib
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.models.accounting import Category, Transaction, TransactionStatus, TransactionType
from app.models.user import Organization


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_hash(amount: Decimal, txn_date: date, description: str) -> str:
    raw = f"{amount}|{txn_date}|{description.lower().strip()}"
    return hashlib.sha256(raw.encode()).hexdigest()


KEYWORD_CATEGORY_MAP: dict[str, tuple[str, TransactionType]] = {
    "salary": ("Payroll", TransactionType.expense),
    "payroll": ("Payroll", TransactionType.expense),
    "rent": ("Rent & Utilities", TransactionType.expense),
    "utilities": ("Rent & Utilities", TransactionType.expense),
    "electricity": ("Rent & Utilities", TransactionType.expense),
    "internet": ("Rent & Utilities", TransactionType.expense),
    "aws": ("Cloud & Software", TransactionType.expense),
    "google": ("Cloud & Software", TransactionType.expense),
    "software": ("Cloud & Software", TransactionType.expense),
    "subscription": ("Cloud & Software", TransactionType.expense),
    "insurance": ("Insurance", TransactionType.expense),
    "office": ("Office Supplies", TransactionType.expense),
    "travel": ("Travel", TransactionType.expense),
    "flight": ("Travel", TransactionType.expense),
    "hotel": ("Travel", TransactionType.expense),
    "marketing": ("Marketing", TransactionType.expense),
    "advertising": ("Marketing", TransactionType.expense),
    "consulting": ("Professional Services", TransactionType.expense),
    "legal": ("Professional Services", TransactionType.expense),
    "tax": ("Taxes & Licenses", TransactionType.expense),
    "invoice": ("Sales Revenue", TransactionType.income),
    "payment received": ("Sales Revenue", TransactionType.income),
    "deposit": ("Sales Revenue", TransactionType.income),
    "refund": ("Refunds", TransactionType.refund),
}


def suggest_category(description: str, amount: Decimal) -> tuple[str | None, float]:
    """Rule-based category suggestion. Returns (category_name, confidence)."""
    desc_lower = description.lower()
    for keyword, (cat, _) in KEYWORD_CATEGORY_MAP.items():
        if keyword in desc_lower:
            return cat, 0.75
    return None, 0.0


# ── CSV Import ────────────────────────────────────────────────────────────────

def import_csv(
    db: Session,
    org_id: str,
    account_id: str,
    content: bytes,
    date_col: str = "date",
    amount_col: str = "amount",
    desc_col: str = "description",
) -> dict:
    reader = csv.DictReader(io.StringIO(content.decode("utf-8", errors="replace")))
    imported = 0
    duplicates = 0
    errors: list[str] = []

    for i, row in enumerate(reader, start=2):
        try:
            raw_date = row.get(date_col, "").strip()
            raw_amount = row.get(amount_col, "0").strip().replace(",", "").replace("$", "")
            raw_desc = row.get(desc_col, "").strip()

            txn_date = _parse_date(raw_date)
            amount = Decimal(raw_amount)
            if amount < 0:
                txn_type = TransactionType.expense
                amount = abs(amount)
            else:
                txn_type = TransactionType.income

            h = _make_hash(amount, txn_date, raw_desc)
            if db.query(Transaction).filter(Transaction.import_hash == h).first():
                duplicates += 1
                continue

            cat_name, confidence = suggest_category(raw_desc, amount)
            cat = _get_or_create_category(db, org_id, cat_name, txn_type) if cat_name else None

            txn = Transaction(
                org_id=org_id,
                account_id=account_id,
                category_id=cat.id if cat else None,
                amount=amount,
                transaction_type=txn_type,
                date=txn_date,
                description=raw_desc,
                import_hash=h,
                ai_category_suggestion=cat_name,
                ai_confidence=confidence,
                source="csv_import",
            )
            db.add(txn)
            imported += 1
        except Exception as e:
            errors.append(f"Row {i}: {e}")

    db.commit()
    _detect_duplicates(db, org_id)
    _flag_suspicious(db, org_id)
    return {"imported": imported, "duplicates_skipped": duplicates, "errors": errors}


def _parse_date(raw: str) -> date:
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date: {raw}")


def _get_or_create_category(
    db: Session, org_id: str, name: str, txn_type: TransactionType
) -> Category:
    cat = db.query(Category).filter(
        and_(Category.name == name, Category.org_id == org_id)
    ).first()
    if not cat:
        cat = Category(org_id=org_id, name=name, transaction_type=txn_type)
        db.add(cat)
        db.flush()
    return cat


# ── Duplicate Detection ───────────────────────────────────────────────────────

def _detect_duplicates(db: Session, org_id: str) -> int:
    """Mark transactions with identical (amount, date, description) as duplicates."""
    txns = db.query(Transaction).filter(
        Transaction.org_id == org_id,
        Transaction.is_duplicate == False,  # noqa: E712
    ).order_by(Transaction.date, Transaction.created_at).all()

    seen: dict[str, str] = {}
    marked = 0
    for txn in txns:
        h = _make_hash(txn.amount, txn.date, txn.description or "")
        if h in seen:
            txn.is_duplicate = True
            txn.duplicate_of_id = seen[h]
            txn.status = TransactionStatus.duplicate
            marked += 1
        else:
            seen[h] = txn.id

    db.commit()
    return marked


# ── Suspicious Transaction Detection ─────────────────────────────────────────

SUSPICIOUS_THRESHOLDS = {
    "large_amount": Decimal("10000"),
    "round_number": True,
    "weekend": True,
}

SUSPICIOUS_KEYWORDS = ["casino", "gambling", "crypto", "wire transfer", "western union"]


def _flag_suspicious(db: Session, org_id: str) -> int:
    txns = db.query(Transaction).filter(
        Transaction.org_id == org_id,
        Transaction.is_suspicious == False,  # noqa: E712
        Transaction.is_duplicate == False,  # noqa: E712
    ).all()

    flagged = 0
    for txn in txns:
        reasons: list[str] = []

        if txn.amount >= SUSPICIOUS_THRESHOLDS["large_amount"]:
            reasons.append(f"Large amount: {txn.amount}")

        if txn.amount % 1000 == 0 and txn.amount >= 1000:
            reasons.append("Suspiciously round number")

        desc = (txn.description or "").lower()
        for kw in SUSPICIOUS_KEYWORDS:
            if kw in desc:
                reasons.append(f"Keyword match: {kw}")

        if reasons:
            txn.is_suspicious = True
            txn.suspicion_reason = "; ".join(reasons)
            flagged += 1

    db.commit()
    return flagged


# ── Reconciliation ────────────────────────────────────────────────────────────

def reconcile_account(db: Session, org_id: str, account_id: str, statement_balance: Decimal) -> dict:
    """Compare book balance to statement balance and mark cleared transactions."""
    txns = db.query(Transaction).filter(
        Transaction.org_id == org_id,
        Transaction.account_id == account_id,
        Transaction.status == TransactionStatus.pending,
    ).all()

    cleared_ids: list[str] = []
    for txn in txns:
        txn.status = TransactionStatus.cleared
        cleared_ids.append(txn.id)

    db.commit()

    book_balance = _compute_account_balance(db, account_id)
    discrepancy = statement_balance - book_balance
    return {
        "transactions_cleared": len(cleared_ids),
        "book_balance": float(book_balance),
        "statement_balance": float(statement_balance),
        "discrepancy": float(discrepancy),
        "reconciled": abs(discrepancy) < Decimal("0.01"),
    }


def _compute_account_balance(db: Session, account_id: str) -> Decimal:
    income = db.query(func.sum(Transaction.amount)).filter(
        Transaction.account_id == account_id,
        Transaction.transaction_type == TransactionType.income,
        Transaction.is_duplicate == False,  # noqa: E712
    ).scalar() or Decimal("0")

    expense = db.query(func.sum(Transaction.amount)).filter(
        Transaction.account_id == account_id,
        Transaction.transaction_type == TransactionType.expense,
        Transaction.is_duplicate == False,  # noqa: E712
    ).scalar() or Decimal("0")

    return income - expense
