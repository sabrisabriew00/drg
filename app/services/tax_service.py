"""Tax estimation, deductible tracking, and deadline management."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.models.accounting import Category, Transaction, TransactionType
from app.models.tax import TaxDeadline, TaxRule


# ── Country-specific tax brackets (simplified) ───────────────────────────────

US_INCOME_TAX_BRACKETS_2024 = [
    (11600, Decimal("0.10")),
    (47150, Decimal("0.12")),
    (100525, Decimal("0.22")),
    (191950, Decimal("0.24")),
    (243725, Decimal("0.32")),
    (609350, Decimal("0.35")),
    (float("inf"), Decimal("0.37")),
]

SE_TAX_RATE = Decimal("0.1530")  # Self-employment tax

COUNTRY_STANDARD_DEDUCTION = {
    "US": Decimal("14600"),
    "UK": Decimal("12570"),
    "CA": Decimal("15705"),
    "AU": Decimal("18200"),
}


def estimate_income_tax(net_income: Decimal, country: str = "US") -> dict:
    """Estimate annual income tax based on country rules."""
    if country == "US":
        return _us_income_tax(net_income)
    # Generic flat-rate fallback
    rate = Decimal("0.20")
    return {
        "country": country,
        "net_income": float(net_income),
        "estimated_tax": float(net_income * rate),
        "effective_rate": float(rate),
        "method": "flat_rate_estimate",
    }


def _us_income_tax(net_income: Decimal) -> dict:
    standard_deduction = COUNTRY_STANDARD_DEDUCTION["US"]
    se_tax = max(net_income * SE_TAX_RATE, Decimal("0"))
    deduction_for_se = se_tax / 2
    taxable = max(net_income - deduction_for_se - standard_deduction, Decimal("0"))

    income_tax = Decimal("0")
    prev_threshold = Decimal("0")
    for threshold, rate in US_INCOME_TAX_BRACKETS_2024:
        if taxable <= prev_threshold:
            break
        bracket_income = min(taxable, Decimal(str(threshold))) - prev_threshold
        income_tax += bracket_income * rate
        prev_threshold = Decimal(str(threshold))

    total_tax = income_tax + se_tax
    effective_rate = total_tax / net_income if net_income > 0 else Decimal("0")

    return {
        "country": "US",
        "net_income": float(net_income),
        "self_employment_tax": float(se_tax),
        "taxable_income": float(taxable),
        "income_tax": float(income_tax),
        "total_tax": float(total_tax),
        "effective_rate": float(effective_rate),
        "quarterly_estimated": float(total_tax / 4),
        "method": "bracket_calculation_2024",
    }


def get_deductible_expenses(db: Session, org_id: str, year: int) -> dict:
    start = date(year, 1, 1)
    end = date(year, 12, 31)

    rows = (
        db.query(Category.name, func.sum(Transaction.amount).label("total"))
        .join(Transaction, Transaction.category_id == Category.id)
        .filter(
            Transaction.org_id == org_id,
            Transaction.transaction_type == TransactionType.expense,
            Transaction.is_tax_deductible == True,  # noqa: E712
            Transaction.date >= start,
            Transaction.date <= end,
            Transaction.is_duplicate == False,  # noqa: E712
        )
        .group_by(Category.name)
        .all()
    )

    breakdown = [{"category": r.name, "amount": float(r.total)} for r in rows]
    total = sum(r["amount"] for r in breakdown)

    return {
        "year": year,
        "total_deductible": total,
        "breakdown": breakdown,
    }


def generate_tax_summary(db: Session, org_id: str, year: int, country: str = "US") -> dict:
    start = date(year, 1, 1)
    end = date(year, 12, 31)

    total_income = (
        db.query(func.sum(Transaction.amount))
        .filter(
            Transaction.org_id == org_id,
            Transaction.transaction_type == TransactionType.income,
            Transaction.date >= start,
            Transaction.date <= end,
            Transaction.is_duplicate == False,  # noqa: E712
        )
        .scalar() or Decimal("0")
    )

    deductible = get_deductible_expenses(db, org_id, year)
    net_income = total_income - Decimal(str(deductible["total_deductible"]))
    tax_estimate = estimate_income_tax(net_income, country)

    return {
        "year": year,
        "country": country,
        "gross_income": float(total_income),
        "total_deductions": deductible["total_deductible"],
        "net_taxable_income": float(net_income),
        "deduction_breakdown": deductible["breakdown"],
        "tax_estimate": tax_estimate,
    }


def get_upcoming_deadlines(db: Session, org_id: str, days_ahead: int = 90) -> list[dict]:
    today = date.today()
    cutoff = today + timedelta(days=days_ahead)
    deadlines = db.query(TaxDeadline).filter(
        TaxDeadline.org_id == org_id,
        TaxDeadline.deadline_date >= today,
        TaxDeadline.deadline_date <= cutoff,
        TaxDeadline.is_completed == False,  # noqa: E712
    ).order_by(TaxDeadline.deadline_date).all()

    return [
        {
            "id": d.id,
            "name": d.name,
            "deadline_date": str(d.deadline_date),
            "tax_type": d.tax_type,
            "days_remaining": (d.deadline_date - today).days,
            "description": d.description,
        }
        for d in deadlines
    ]


def seed_us_tax_deadlines(db: Session, org_id: str, year: int) -> None:
    """Insert standard US tax deadlines for a given year."""
    deadlines = [
        ("Q1 Estimated Tax", date(year, 4, 15), "estimated_income", "Q1 estimated tax payment"),
        ("Q2 Estimated Tax", date(year, 6, 15), "estimated_income", "Q2 estimated tax payment"),
        ("Q3 Estimated Tax", date(year, 9, 15), "estimated_income", "Q3 estimated tax payment"),
        ("Q4 Estimated Tax", date(year + 1, 1, 15), "estimated_income", "Q4 estimated tax payment"),
        ("Annual Tax Return", date(year + 1, 4, 15), "income_tax", "Annual federal income tax return"),
        ("W-2 Distribution", date(year + 1, 1, 31), "payroll", "Distribute W-2 forms to employees"),
        ("1099 Filing", date(year + 1, 1, 31), "payroll", "File 1099 forms for contractors"),
    ]
    for name, dl_date, tax_type, desc in deadlines:
        existing = db.query(TaxDeadline).filter(
            TaxDeadline.org_id == org_id,
            TaxDeadline.name == name,
            TaxDeadline.deadline_date == dl_date,
        ).first()
        if not existing:
            db.add(TaxDeadline(
                org_id=org_id,
                name=name,
                deadline_date=dl_date,
                tax_type=tax_type,
                country="US",
                description=desc,
                alert_days_before=30,
            ))
    db.commit()
