"""Core accounting models: Accounts, Transactions, Categories."""

import enum
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean, Date, DateTime, Enum, ForeignKey, Index,
    Numeric, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class AccountType(str, enum.Enum):
    asset = "asset"
    liability = "liability"
    equity = "equity"
    revenue = "revenue"
    expense = "expense"


class TransactionType(str, enum.Enum):
    income = "income"
    expense = "expense"
    transfer = "transfer"
    refund = "refund"


class TransactionStatus(str, enum.Enum):
    pending = "pending"
    cleared = "cleared"
    reconciled = "reconciled"
    flagged = "flagged"
    duplicate = "duplicate"


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_type: Mapped[AccountType] = mapped_column(Enum(AccountType), nullable=False)
    account_number: Mapped[str | None] = mapped_column(String(100))
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    balance: Mapped[Decimal] = mapped_column(Numeric(20, 4), default=Decimal("0"))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))

    organization: Mapped["Organization"] = relationship("Organization", back_populates="accounts")
    transactions: Mapped[list["Transaction"]] = relationship("Transaction", back_populates="account")

    __table_args__ = (Index("ix_accounts_org_id", "org_id"),)


class Category(Base):
    __tablename__ = "accounting_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("organizations.id"))
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    parent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("accounting_categories.id"))
    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False)
    is_tax_deductible: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[str | None] = mapped_column(Text)
    color: Mapped[str | None] = mapped_column(String(20))
    icon: Mapped[str | None] = mapped_column(String(50))

    transactions: Mapped[list["Transaction"]] = relationship("Transaction", back_populates="category")
    children: Mapped[list["Category"]] = relationship("Category")


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id"), nullable=False)
    account_id: Mapped[str] = mapped_column(String(36), ForeignKey("accounts.id"), nullable=False)
    category_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("categories.id"))
    contact_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("contacts.id"))
    invoice_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("invoices.id"))

    amount: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False)
    status: Mapped[TransactionStatus] = mapped_column(Enum(TransactionStatus), default=TransactionStatus.pending)

    date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    reference: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)

    # AI fields
    ai_category_suggestion: Mapped[str | None] = mapped_column(String(255))
    ai_confidence: Mapped[float | None] = mapped_column(Numeric(5, 4))
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("transactions.id"))
    is_suspicious: Mapped[bool] = mapped_column(Boolean, default=False)
    suspicion_reason: Mapped[str | None] = mapped_column(Text)
    is_tax_deductible: Mapped[bool] = mapped_column(Boolean, default=False)

    # Import tracking
    import_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    source: Mapped[str | None] = mapped_column(String(100))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    organization: Mapped["Organization"] = relationship("Organization", back_populates="transactions")
    account: Mapped["Account"] = relationship("Account", back_populates="transactions")
    category: Mapped["Category | None"] = relationship("Category", back_populates="transactions")
    contact: Mapped["Contact | None"] = relationship("Contact", back_populates="transactions")
    invoice: Mapped["Invoice | None"] = relationship("Invoice", back_populates="transactions")

    __table_args__ = (
        Index("ix_transactions_org_date", "org_id", "date"),
        Index("ix_transactions_org_type", "org_id", "transaction_type"),
    )


# Deferred imports for relationships
from app.models.invoice import Invoice  # noqa: E402, F401
from app.models.contact import Contact  # noqa: E402, F401
from app.models.user import Organization  # noqa: E402, F401
