"""Tax routes: summary, deadlines, deductions."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.user import User
from app.services.auth_service import get_current_user
from app.services.tax_service import (
    generate_tax_summary,
    get_deductible_expenses,
    get_upcoming_deadlines,
    seed_us_tax_deadlines,
)

router = APIRouter(prefix="/tax", tags=["tax"])


@router.get("/summary")
def tax_summary(year: int, country: str = "US", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return generate_tax_summary(db, current_user.org_id, year, country)


@router.get("/deductions")
def deductions(year: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_deductible_expenses(db, current_user.org_id, year)


@router.get("/deadlines")
def deadlines(days_ahead: int = 90, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_upcoming_deadlines(db, current_user.org_id, days_ahead)


@router.post("/deadlines/seed")
def seed_deadlines(year: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    seed_us_tax_deadlines(db, current_user.org_id, year)
    return {"message": f"US tax deadlines seeded for {year}"}
