"""Financial report generation: P&L, Balance Sheet, Cash Flow."""

from datetime import date
from decimal import Decimal

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.models.accounting import Account, AccountType, Category, Transaction, TransactionType


def _sum_transactions(
    db: Session,
    org_id: str,
    txn_type: TransactionType,
    start: date,
    end: date,
) -> Decimal:
    result = db.query(func.sum(Transaction.amount)).filter(
        and_(
            Transaction.org_id == org_id,
            Transaction.transaction_type == txn_type,
            Transaction.date >= start,
            Transaction.date <= end,
            Transaction.is_duplicate == False,  # noqa: E712
        )
    ).scalar()
    return result or Decimal("0")


def _sum_by_category(
    db: Session,
    org_id: str,
    txn_type: TransactionType,
    start: date,
    end: date,
) -> list[dict]:
    rows = (
        db.query(Category.name, func.sum(Transaction.amount).label("total"))
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(
            Transaction.org_id == org_id,
            Transaction.transaction_type == txn_type,
            Transaction.date >= start,
            Transaction.date <= end,
            Transaction.is_duplicate == False,  # noqa: E712
        )
        .group_by(Category.name)
        .order_by(func.sum(Transaction.amount).desc())
        .all()
    )
    return [{"category": r.name, "amount": float(r.total)} for r in rows]


def profit_and_loss(db: Session, org_id: str, start: date, end: date) -> dict:
    total_revenue = _sum_transactions(db, org_id, TransactionType.income, start, end)
    total_expenses = _sum_transactions(db, org_id, TransactionType.expense, start, end)
    net_income = total_revenue - total_expenses

    revenue_by_cat = _sum_by_category(db, org_id, TransactionType.income, start, end)
    expense_by_cat = _sum_by_category(db, org_id, TransactionType.expense, start, end)

    return {
        "report_type": "profit_and_loss",
        "period": {"start": str(start), "end": str(end)},
        "revenue": {
            "total": float(total_revenue),
            "breakdown": revenue_by_cat,
        },
        "expenses": {
            "total": float(total_expenses),
            "breakdown": expense_by_cat,
        },
        "gross_profit": float(total_revenue - total_expenses),
        "net_income": float(net_income),
        "profit_margin": float(net_income / total_revenue * 100) if total_revenue else 0,
    }


def balance_sheet(db: Session, org_id: str, as_of: date) -> dict:
    accounts = db.query(Account).filter(Account.org_id == org_id, Account.is_active == True).all()  # noqa: E712

    assets = [a for a in accounts if a.account_type == AccountType.asset]
    liabilities = [a for a in accounts if a.account_type == AccountType.liability]
    equity = [a for a in accounts if a.account_type == AccountType.equity]

    total_assets = sum(a.balance for a in assets)
    total_liabilities = sum(a.balance for a in liabilities)
    total_equity = sum(a.balance for a in equity)

    return {
        "report_type": "balance_sheet",
        "as_of": str(as_of),
        "assets": {
            "total": float(total_assets),
            "items": [{"name": a.name, "balance": float(a.balance)} for a in assets],
        },
        "liabilities": {
            "total": float(total_liabilities),
            "items": [{"name": a.name, "balance": float(a.balance)} for a in liabilities],
        },
        "equity": {
            "total": float(total_equity),
            "items": [{"name": a.name, "balance": float(a.balance)} for a in equity],
        },
        "balanced": abs(total_assets - (total_liabilities + total_equity)) < Decimal("0.01"),
    }


def cash_flow_statement(db: Session, org_id: str, start: date, end: date) -> dict:
    """Simplified direct-method cash flow statement."""
    operating_income = _sum_transactions(db, org_id, TransactionType.income, start, end)
    operating_expense = _sum_transactions(db, org_id, TransactionType.expense, start, end)
    net_operating = operating_income - operating_expense

    monthly_data = _monthly_cash_flow(db, org_id, start, end)

    return {
        "report_type": "cash_flow",
        "period": {"start": str(start), "end": str(end)},
        "operating_activities": {
            "cash_in": float(operating_income),
            "cash_out": float(operating_expense),
            "net": float(net_operating),
        },
        "investing_activities": {"net": 0.0},
        "financing_activities": {"net": 0.0},
        "net_cash_change": float(net_operating),
        "monthly_breakdown": monthly_data,
    }


def _monthly_cash_flow(db: Session, org_id: str, start: date, end: date) -> list[dict]:
    from sqlalchemy import extract
    rows = (
        db.query(
            extract("year", Transaction.date).label("year"),
            extract("month", Transaction.date).label("month"),
            Transaction.transaction_type,
            func.sum(Transaction.amount).label("total"),
        )
        .filter(
            Transaction.org_id == org_id,
            Transaction.date >= start,
            Transaction.date <= end,
            Transaction.is_duplicate == False,  # noqa: E712
        )
        .group_by("year", "month", Transaction.transaction_type)
        .order_by("year", "month")
        .all()
    )

    monthly: dict[str, dict] = {}
    for r in rows:
        key = f"{int(r.year)}-{int(r.month):02d}"
        if key not in monthly:
            monthly[key] = {"month": key, "income": 0.0, "expense": 0.0, "net": 0.0}
        if r.transaction_type == TransactionType.income:
            monthly[key]["income"] = float(r.total)
        else:
            monthly[key]["expense"] = float(r.total)

    for m in monthly.values():
        m["net"] = m["income"] - m["expense"]

    return list(monthly.values())


def revenue_report(db: Session, org_id: str, start: date, end: date) -> dict:
    by_category = _sum_by_category(db, org_id, TransactionType.income, start, end)
    total = _sum_transactions(db, org_id, TransactionType.income, start, end)
    monthly = _monthly_cash_flow(db, org_id, start, end)
    return {
        "report_type": "revenue",
        "period": {"start": str(start), "end": str(end)},
        "total_revenue": float(total),
        "by_category": by_category,
        "monthly": [{"month": m["month"], "revenue": m["income"]} for m in monthly],
    }


def expense_report(db: Session, org_id: str, start: date, end: date) -> dict:
    by_category = _sum_by_category(db, org_id, TransactionType.expense, start, end)
    total = _sum_transactions(db, org_id, TransactionType.expense, start, end)
    monthly = _monthly_cash_flow(db, org_id, start, end)
    return {
        "report_type": "expense",
        "period": {"start": str(start), "end": str(end)},
        "total_expenses": float(total),
        "by_category": by_category,
        "monthly": [{"month": m["month"], "expenses": m["expense"]} for m in monthly],
    }
