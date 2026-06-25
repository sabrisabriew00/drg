"""ORM models. Importing this package registers all tables on the Base."""

# Inventory models (legacy)
from app.models.category import Category
from app.models.product import Product
from app.models.stock import MovementType, StockLevel, StockMovement
from app.models.warehouse import Warehouse

# Accounting models
from app.models.user import Organization, User, UserRole
from app.models.contact import Contact
from app.models.invoice import Invoice, InvoiceLineItem, InvoiceStatus
from app.models.accounting import (
    Account, AccountType, Category as AccountCategory,
    Transaction, TransactionType, TransactionStatus,
)
from app.models.tax import TaxRule, TaxDeadline, AuditLog

__all__ = [
    # Inventory
    "Category", "Product", "Warehouse", "StockLevel", "StockMovement", "MovementType",
    # Accounting
    "Organization", "User", "UserRole",
    "Contact",
    "Invoice", "InvoiceLineItem", "InvoiceStatus",
    "Account", "AccountType", "AccountCategory",
    "Transaction", "TransactionType", "TransactionStatus",
    "TaxRule", "TaxDeadline", "AuditLog",
]
