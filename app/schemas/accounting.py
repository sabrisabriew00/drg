"""Pydantic schemas for accounting, bookkeeping, and financial data."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, field_validator

from app.models.accounting import AccountType, TransactionStatus, TransactionType


# ── Auth ─────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    org_name: str
    country: str = "US"
    currency: str = "USD"
    email: str
    full_name: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    org_id: str
    user_id: str
    role: str


# ── Accounts ──────────────────────────────────────────────────────────────────

class AccountCreate(BaseModel):
    name: str
    account_type: AccountType
    account_number: str | None = None
    currency: str = "USD"
    balance: Decimal = Decimal("0")


class AccountResponse(BaseModel):
    id: str
    name: str
    account_type: AccountType
    account_number: str | None
    currency: str
    balance: float
    is_active: bool

    model_config = {"from_attributes": True}


# ── Categories ────────────────────────────────────────────────────────────────

class CategoryCreate(BaseModel):
    name: str
    transaction_type: TransactionType
    is_tax_deductible: bool = False
    description: str | None = None
    color: str | None = None


class CategoryResponse(BaseModel):
    id: str
    name: str
    transaction_type: TransactionType
    is_tax_deductible: bool

    model_config = {"from_attributes": True}


# ── Transactions ──────────────────────────────────────────────────────────────

class TransactionCreate(BaseModel):
    account_id: str
    category_id: str | None = None
    amount: Decimal
    transaction_type: TransactionType
    date: date
    description: str | None = None
    reference: str | None = None
    is_tax_deductible: bool = False


class TransactionUpdate(BaseModel):
    category_id: str | None = None
    description: str | None = None
    is_tax_deductible: bool | None = None
    status: TransactionStatus | None = None


class TransactionResponse(BaseModel):
    id: str
    amount: float
    transaction_type: TransactionType
    status: TransactionStatus
    date: date
    description: str | None
    is_duplicate: bool
    is_suspicious: bool
    is_tax_deductible: bool
    ai_category_suggestion: str | None
    ai_confidence: float | None
    category_id: str | None

    model_config = {"from_attributes": True}


# ── Invoices ──────────────────────────────────────────────────────────────────

class InvoiceLineItemCreate(BaseModel):
    description: str
    quantity: Decimal = Decimal("1")
    unit_price: Decimal
    tax_rate: Decimal = Decimal("0")
    discount_rate: Decimal = Decimal("0")


class InvoiceCreate(BaseModel):
    contact_id: str | None = None
    invoice_number: str
    issue_date: date
    due_date: date
    line_items: list[InvoiceLineItemCreate]
    currency: str = "USD"
    notes: str | None = None
    terms: str | None = None
    is_recurring: bool = False
    recurrence_interval: str | None = None


class InvoiceLineItemResponse(BaseModel):
    id: str
    description: str
    quantity: float
    unit_price: float
    tax_rate: float
    discount_rate: float
    total: float

    model_config = {"from_attributes": True}


class InvoiceResponse(BaseModel):
    id: str
    invoice_number: str
    status: str
    issue_date: date
    due_date: date
    subtotal: float
    tax_amount: float
    total: float
    amount_paid: float
    currency: str
    is_recurring: bool
    line_items: list[InvoiceLineItemResponse] = []

    model_config = {"from_attributes": True}


class InvoiceStatusUpdate(BaseModel):
    status: str
    amount_paid: Decimal | None = None


# ── Contacts ──────────────────────────────────────────────────────────────────

class ContactCreate(BaseModel):
    name: str
    email: str | None = None
    phone: str | None = None
    address: str | None = None
    tax_id: str | None = None
    contact_type: str = "customer"
    notes: str | None = None


class ContactResponse(BaseModel):
    id: str
    name: str
    email: str | None
    phone: str | None
    contact_type: str

    model_config = {"from_attributes": True}


# ── Reporting ─────────────────────────────────────────────────────────────────

class DateRangeRequest(BaseModel):
    start_date: date
    end_date: date


class CSVImportResponse(BaseModel):
    imported: int
    duplicates_skipped: int
    errors: list[str]


# ── AI Chat ───────────────────────────────────────────────────────────────────

class ChatMessage(BaseModel):
    message: str
    conversation_history: list[dict[str, Any]] | None = None


class ChatResponse(BaseModel):
    response: str
    tool_calls: list[dict[str, Any]]
