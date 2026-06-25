"""Bookkeeping routes: accounts, transactions, CSV import, reconcile."""

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.accounting import Account, Category, Transaction, TransactionStatus
from app.models.user import User
from app.schemas.accounting import (
    AccountCreate,
    AccountResponse,
    CategoryCreate,
    CategoryResponse,
    CSVImportResponse,
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
)
from app.services.auth_service import get_current_user
from app.services.bookkeeping_service import import_csv, reconcile_account

router = APIRouter(prefix="/bookkeeping", tags=["bookkeeping"])


# ── Accounts ──────────────────────────────────────────────────────────────────

@router.get("/accounts", response_model=list[AccountResponse])
def list_accounts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Account).filter(Account.org_id == current_user.org_id, Account.is_active == True).all()  # noqa: E712


@router.post("/accounts", response_model=AccountResponse, status_code=201)
def create_account(payload: AccountCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    account = Account(org_id=current_user.org_id, **payload.model_dump())
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


# ── Categories ────────────────────────────────────────────────────────────────

@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Category).filter(Category.org_id == current_user.org_id).all()


@router.post("/categories", response_model=CategoryResponse, status_code=201)
def create_category(payload: CategoryCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    cat = Category(org_id=current_user.org_id, **payload.model_dump())
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


# ── Transactions ──────────────────────────────────────────────────────────────

@router.get("/transactions", response_model=list[TransactionResponse])
def list_transactions(
    start_date: date | None = None,
    end_date: date | None = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Transaction).filter(Transaction.org_id == current_user.org_id)
    if start_date:
        q = q.filter(Transaction.date >= start_date)
    if end_date:
        q = q.filter(Transaction.date <= end_date)
    return q.order_by(Transaction.date.desc()).offset(offset).limit(limit).all()


@router.post("/transactions", response_model=TransactionResponse, status_code=201)
def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    txn = Transaction(org_id=current_user.org_id, source="manual", **payload.model_dump())
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


@router.patch("/transactions/{txn_id}", response_model=TransactionResponse)
def update_transaction(txn_id: str, payload: TransactionUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    txn = db.query(Transaction).filter(Transaction.id == txn_id, Transaction.org_id == current_user.org_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(txn, field, value)
    db.commit()
    db.refresh(txn)
    return txn


# ── CSV Import ────────────────────────────────────────────────────────────────

@router.post("/import/csv", response_model=CSVImportResponse)
async def import_csv_route(
    file: UploadFile = File(...),
    account_id: str = Form(...),
    date_col: str = Form("date"),
    amount_col: str = Form("amount"),
    desc_col: str = Form("description"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    content = await file.read()
    result = import_csv(db, current_user.org_id, account_id, content, date_col, amount_col, desc_col)
    return result


# ── Reconciliation ────────────────────────────────────────────────────────────

@router.post("/accounts/{account_id}/reconcile")
def reconcile(account_id: str, statement_balance: Decimal, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return reconcile_account(db, current_user.org_id, account_id, statement_balance)
